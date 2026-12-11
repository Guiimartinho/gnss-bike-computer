/**
 * @file ble_lns.c
 * @brief The device's own position for a phone, over the Location and
 *        Navigation Service
 *
 * The server side of the service; `model/lns_build.h` has the fields, the
 * bits and the reasons. LN Feature is read; Location and Speed is notified
 * once per epoch of the receiver, from the radio thread
 * (`ble_lns_on_fix()`); Position Quality is built when it is read, in the
 * Bluetooth receive thread, from the last epoch kept under a spinlock.
 *
 * Until 2026-12-10 the service had no LN Feature, which the specification
 * makes mandatory; Position Quality was notifiable, which it excludes, had
 * no read function, and flagged the satellites in view and the time to
 * first fix where it sent the HDOP and the VDOP; and nothing called the
 * function that sent the position.
 *
 * Not tested with a phone.
 */

#include <errno.h>
#include <zephyr/kernel.h>
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/uuid.h>
#include <zephyr/bluetooth/gatt.h>
#include <zephyr/logging/log.h>

#include "model/lns_build.h"
#include "rf/ble_lns.h"

LOG_MODULE_REGISTER(ble_lns, CONFIG_LOG_DEFAULT_LEVEL);

/** LN Feature, little endian, the same for the life of the device (LNS 1.0, 3.1.1) */
static const uint8_t feature_le[4] = {
    (uint8_t)(LNS_FEATURES & 0xFFUL),
    (uint8_t)((LNS_FEATURES >> 8) & 0xFFUL),
    (uint8_t)((LNS_FEATURES >> 16) & 0xFFUL),
    (uint8_t)((LNS_FEATURES >> 24) & 0xFFUL),
};

/** A client asked for Location and Speed (written by the receive thread) */
static volatile bool loc_notify;

/** The last epoch of the receiver, for Position Quality */
static struct k_spinlock last_lock;
static struct app_gnss_fix last_fix;
static bool have_last;

static bool is_initialized;

static ssize_t read_feature(struct bt_conn *conn, const struct bt_gatt_attr *attr,
                            void *buf, uint16_t len, uint16_t offset)
{
    return bt_gatt_attr_read(conn, attr, buf, len, offset, feature_le, sizeof(feature_le));
}

static ssize_t read_quality(struct bt_conn *conn, const struct bt_gatt_attr *attr,
                            void *buf, uint16_t len, uint16_t offset)
{
    struct app_gnss_fix fix;
    bool have;
    k_spinlock_key_t key = k_spin_lock(&last_lock);

    fix = last_fix;
    have = have_last;
    k_spin_unlock(&last_lock, key);

    struct lns_quality q;
    uint8_t value[LNS_QUALITY_MAX];

    lns_quality_of_fix(have ? &fix : NULL, k_uptime_get_32(), &q);
    uint16_t n = lns_build_quality(&q, value, sizeof(value));

    return bt_gatt_attr_read(conn, attr, buf, len, offset, value, n);
}

static void loc_ccc_changed(const struct bt_gatt_attr *attr, uint16_t value)
{
    ARG_UNUSED(attr);
    loc_notify = (value == BT_GATT_CCC_NOTIFY);
    LOG_INF("position for a client %s", loc_notify ? "on" : "off");
}

BT_GATT_SERVICE_DEFINE(lns_svc,
    BT_GATT_PRIMARY_SERVICE(BT_UUID_LNS),
    BT_GATT_CHARACTERISTIC(BT_UUID_GATT_LNF, BT_GATT_CHRC_READ, BT_GATT_PERM_READ,
                           read_feature, NULL, NULL),
    BT_GATT_CHARACTERISTIC(BT_UUID_GATT_LOC_SPD, BT_GATT_CHRC_NOTIFY, BT_GATT_PERM_NONE,
                           NULL, NULL, NULL),
    BT_GATT_CCC(loc_ccc_changed, BT_GATT_PERM_READ | BT_GATT_PERM_WRITE),
    BT_GATT_CHARACTERISTIC(BT_UUID_GATT_PQ, BT_GATT_CHRC_READ, BT_GATT_PERM_READ,
                           read_quality, NULL, NULL),
);

/** The value of Location and Speed in the table above, checked at the start */
#define LNS_ATTR_LOC_SPEED  4U

app_err_t ble_lns_init(void)
{
    if (is_initialized) {
        return APP_ERR_ALREADY_INIT;
    }
    if (bt_uuid_cmp(lns_svc.attrs[LNS_ATTR_LOC_SPEED].uuid, BT_UUID_GATT_LOC_SPD) != 0) {
        LOG_ERR("the table of the service moved: no position for a client");
        return APP_ERR_INVALID_PARAM;
    }

    loc_notify = false;
    is_initialized = true;
    LOG_INF("LNS initialized, features 0x%08lx", (unsigned long)LNS_FEATURES);

    return APP_OK;
}

void ble_lns_on_fix(const struct app_gnss_fix *fix)
{
    if (!is_initialized || !lns_fix_is_own(fix)) {
        return;
    }

    k_spinlock_key_t key = k_spin_lock(&last_lock);

    last_fix = *fix;
    have_last = true;
    k_spin_unlock(&last_lock, key);

    if (!loc_notify || !lns_fix_is_current(fix, k_uptime_get_32())) {
        return;     /* nobody asked, or the epoch waited too long for this thread */
    }

    struct lns_location loc;
    uint8_t value[LNS_LOCATION_MAX];

    lns_location_of_fix(fix, &loc);
    uint16_t n = lns_build_location(&loc, value, sizeof(value));
    int err = bt_gatt_notify(NULL, &lns_svc.attrs[LNS_ATTR_LOC_SPEED], value, n);

    if ((err != 0) && (err != -ENOTCONN)) {
        /* dropped, not kept for later: the data is time-sensitive (LNS 1.0, 3.6) */
        LOG_DBG("position not sent (%d)", err);
    }
}

bool ble_lns_notifications_enabled(void)
{
    return loc_notify;
}
