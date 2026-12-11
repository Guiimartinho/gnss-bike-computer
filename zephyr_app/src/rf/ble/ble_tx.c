/**
 * @file ble_tx.c
 * @brief The one way out of the device's notifications to the phone
 *
 * Rules and sources in rf/ble_tx.h. Everything that touches the stack runs
 * in the system work queue: the work below, and the sent callback, which
 * the stack calls from there too (`att.c`, att_tx_destroy_work_handler()).
 * The callers only copy what they have and kick the work.
 */

#include <errno.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/gatt.h>
#include <zephyr/bluetooth/services/bas.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/ring_buffer.h>

#include "app/app_svc.h"
#include "rf/ble_tx.h"

LOG_MODULE_REGISTER(ble_tx, CONFIG_LOG_DEFAULT_LEVEL);

/** Notifications of the device in the air at a time, besides the battery's */
#define TX_IN_FLIGHT_MAX    1

/** A notification the stack had no buffer for is tried again after this */
#define TX_RETRY_MS         20

/** A chunk of NUS never passes this, whatever the MTU (`rf/ble_nus.c`) */
#define TX_NUS_CHUNK_MAX    244U

/** Slice of the wait for room, between two feeds of the caller's watchdog */
#define TX_ROOM_SLICE_MS    100

/** The phone, the position and the producers of the ring */
static struct k_spinlock lock;
/** The phone connected to the device, with a reference of its own */
static struct bt_conn *peer;
/** Notifications of the device in the air, by their sent callback */
static atomic_t in_flight;

/* the position: the last one given */
static const struct bt_gatt_attr *loc_attr;
static uint8_t loc_value[BLE_TX_LOC_MAX];
static uint16_t loc_len;
static bool loc_pending;

/** The battery: the last level given, -1 for none waiting */
static atomic_t battery = ATOMIC_INIT(-1);

/* the answers of NUS, in order: the callers put, the work takes */
static const struct bt_gatt_attr *nus_attr;
RING_BUF_DECLARE(nus_ring, BLE_TX_NUS_RING);
static K_SEM_DEFINE(nus_room, 0, 1);

static void tx_work_handler(struct k_work *work);
static K_WORK_DELAYABLE_DEFINE(tx_work, tx_work_handler);

static void kick(void)
{
    (void)k_work_reschedule(&tx_work, K_NO_WAIT);
}

/** One less in the air; never below zero, as a new link starts the count over */
static void count_out(void)
{
    if (atomic_dec(&in_flight) <= 0) {
        atomic_set(&in_flight, 0);
    }
}

static void sent(struct bt_conn *conn, void *user_data)
{
    ARG_UNUSED(conn);
    ARG_UNUSED(user_data);
    count_out();
    kick();
}

/** One notification to the phone, counted while it is in the air */
static int notify(struct bt_conn *conn, const struct bt_gatt_attr *attr, const void *data,
                  uint16_t len)
{
    struct bt_gatt_notify_params p = {
        .attr = attr,
        .data = data,
        .len = len,
        .func = sent,
        .user_data = NULL,
    };

    atomic_inc(&in_flight);

    int err = bt_gatt_notify_cb(conn, &p);

    if (err != 0) {
        count_out();
    }
    return err;
}

/** The position waiting, if the phone asked for it and nothing of ours is in the air */
static void send_location(struct bt_conn *conn)
{
    uint8_t value[BLE_TX_LOC_MAX];
    uint16_t len = 0U;
    const struct bt_gatt_attr *attr = NULL;
    k_spinlock_key_t key = k_spin_lock(&lock);

    if (loc_pending) {
        loc_pending = false;
        attr = loc_attr;
        len = loc_len;
        (void)memcpy(value, loc_value, len);
    }
    k_spin_unlock(&lock, key);

    if ((attr == NULL) || !bt_gatt_is_subscribed(conn, attr, BT_GATT_CCC_NOTIFY)) {
        return;
    }

    int err = notify(conn, attr, value, len);

    if (err != 0) {
        /* dropped, not kept for later: the data is of its time (LNS 1.0, 3.6) */
        LOG_DBG("position not sent (%d)", err);
    }
}

/** The next chunk of the answers; false when it has to wait */
static bool send_answer(struct bt_conn *conn)
{
    uint8_t *data;
    uint16_t mtu = bt_gatt_get_mtu(conn);
    uint32_t want = (mtu > 3U) ? (uint32_t)(mtu - 3U) : 0U;

    if (want > TX_NUS_CHUNK_MAX) {
        want = TX_NUS_CHUNK_MAX;
    }

    uint32_t n = ring_buf_get_claim(&nus_ring, &data, want);

    if (n == 0U) {
        (void)ring_buf_get_finish(&nus_ring, 0U);
        return false;
    }

    int err = -ENOTCONN;

    if ((nus_attr != NULL) && bt_gatt_is_subscribed(conn, nus_attr, BT_GATT_CCC_NOTIFY)) {
        err = notify(conn, nus_attr, data, (uint16_t)n);
    }
    if (err == -ENOMEM) {
        /* no buffer now: the same bytes a little later */
        (void)ring_buf_get_finish(&nus_ring, 0U);
        (void)k_work_schedule(&tx_work, K_MSEC(TX_RETRY_MS));
        return false;
    }
    if (err != 0) {
        LOG_DBG("answer dropped (%d)", err);   /* the phone stopped listening */
    }
    (void)ring_buf_get_finish(&nus_ring, n);
    k_sem_give(&nus_room);

    return true;
}

/** Without a phone, the answers waiting go */
static void drop_answers(void)
{
    uint8_t *data;
    uint32_t n;

    /* a claim gives the bytes up to the end of the storage: two at most */
    while ((n = ring_buf_get_claim(&nus_ring, &data, BLE_TX_NUS_RING)) > 0U) {
        (void)ring_buf_get_finish(&nus_ring, n);
    }
    (void)ring_buf_get_finish(&nus_ring, 0U);
    k_sem_give(&nus_room);
}

static void tx_work_handler(struct k_work *work)
{
    ARG_UNUSED(work);

    /* the battery first: the stack keeps it for a read, and its notification is rare */
    atomic_val_t level = atomic_set(&battery, -1);

    if (level >= 0) {
        int err = bt_bas_set_battery_level((uint8_t)level);

        if (err != 0) {
            LOG_DBG("battery not told (%d)", err);
        }
    }

    k_spinlock_key_t key = k_spin_lock(&lock);
    struct bt_conn *conn = (peer != NULL) ? bt_conn_ref(peer) : NULL;

    k_spin_unlock(&lock, key);

    if (conn == NULL) {
        drop_answers();
        return;
    }

    /* the position before the answers: it is of its time */
    if (atomic_get(&in_flight) < TX_IN_FLIGHT_MAX) {
        send_location(conn);
    }
    while ((atomic_get(&in_flight) < TX_IN_FLIGHT_MAX) && send_answer(conn)) {
        /* the sent callback kicks the next one */
    }

    bt_conn_unref(conn);
}

void ble_tx_set_peer(struct bt_conn *conn)
{
    k_spinlock_key_t key = k_spin_lock(&lock);
    struct bt_conn *old = peer;

    peer = (conn != NULL) ? bt_conn_ref(conn) : NULL;
    loc_pending = false;
    k_spin_unlock(&lock, key);

    /* the stack drops the sent callbacks of a link that went (att.c) */
    atomic_set(&in_flight, 0);
    if (old != NULL) {
        bt_conn_unref(old);
    }
    k_sem_give(&nus_room);      /* whoever waits for room hears it at once */
    kick();
}

void ble_tx_location(const struct bt_gatt_attr *attr, const uint8_t *value, uint16_t len)
{
    if ((attr == NULL) || (value == NULL) || (len == 0U) || (len > BLE_TX_LOC_MAX)) {
        return;
    }

    k_spinlock_key_t key = k_spin_lock(&lock);

    loc_attr = attr;
    (void)memcpy(loc_value, value, len);
    loc_len = len;
    loc_pending = true;
    k_spin_unlock(&lock, key);
    kick();
}

void ble_tx_battery(uint8_t level)
{
    atomic_set(&battery, (atomic_val_t)level);
    kick();
}

app_err_t ble_tx_nus(const struct bt_gatt_attr *attr, const uint8_t *data, uint16_t len)
{
    uint32_t start = k_uptime_get_32();

    if ((attr == NULL) || (data == NULL) || (len == 0U) || (len > BLE_TX_NUS_RING)) {
        return APP_ERR_INVALID_PARAM;
    }

    for (;;) {
        k_spinlock_key_t key = k_spin_lock(&lock);
        struct bt_conn *conn = (peer != NULL) ? bt_conn_ref(peer) : NULL;

        k_spin_unlock(&lock, key);
        if (conn == NULL) {
            return APP_ERR_NOT_INIT;
        }

        bool listening = bt_gatt_is_subscribed(conn, attr, BT_GATT_CCC_NOTIFY);

        bt_conn_unref(conn);
        if (!listening) {
            return APP_ERR_NOT_INIT;
        }

        bool put = false;

        key = k_spin_lock(&lock);
        if (ring_buf_space_get(&nus_ring) >= len) {
            nus_attr = attr;
            (void)ring_buf_put(&nus_ring, data, len);
            put = true;
        }
        k_spin_unlock(&lock, key);
        if (put) {
            kick();
            return APP_OK;
        }

        if ((k_uptime_get_32() - start) >= BLE_TX_NUS_WAIT_MS) {
            LOG_WRN("NUS: no room for %u bytes, the phone does not take them", len);
            return APP_ERR_BUSY;
        }
        /* the wait is the phone's pace: the caller's watchdog keeps going */
        app_wdt_feed_self();
        (void)k_sem_take(&nus_room, K_MSEC(TX_ROOM_SLICE_MS));
    }
}
