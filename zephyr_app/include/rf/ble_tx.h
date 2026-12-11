/**
 * @file ble_tx.h
 * @brief The one way out of the device's notifications to the phone
 *
 * Three things go from the device to the phone connected to it: its
 * position, once an epoch (Location and Speed, `rf/ble_lns.h`), the charge
 * of its battery (the Battery Service of Zephyr) and the answers of the
 * commands over NUS (`rf/ble_nus.h`). Until 2026-12-11 each one was
 * notified from the thread that had it, the radio thread or the usb
 * thread, and in the NCS v3.3.0 a notification outside the system work
 * queue waits for an ATT buffer with K_FOREVER
 * (`subsys/bluetooth/host/att.c:816-827`). With the phone gone out of
 * range, the three buffers of `CONFIG_BT_ATT_TX_COUNT` stay held until the
 * supervision timeout drops the link, up to 20 s on some phones: the
 * radio thread stopped past the 4 s of its watchdog, which resets the
 * device, in the middle of a ride.
 *
 * Everything goes out of the system work queue now, where the stack never
 * waits for a buffer (it asks with K_NO_WAIT there), and one notification
 * of the device is in the air at a time, counted by its sent callback. The
 * stack drops that callback when the link goes (`att.c`,
 * att_on_sent_cb()), so the count starts over at each connection. One
 * notification in the air, plus the rare one of the battery, leaves a
 * buffer for what the device asks as a central, the target power of the
 * trainer among it.
 *
 * - The position is the last one given: an older one still waiting is
 *   replaced, and one that finds the previous still in the air is dropped,
 *   as the data is of its time (LNS 1.0, 3.6).
 * - The battery level is the last one given.
 * - The answers of NUS keep their order in a ring of BLE_TX_NUS_RING
 *   bytes, a whole answer or nothing; the caller waits for room, feeding
 *   its watchdog, up to BLE_TX_NUS_WAIT_MS.
 */

#ifndef RF_BLE_TX_H
#define RF_BLE_TX_H

#include <stdint.h>

#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/gatt.h>

#include "app_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Bytes of NUS answers that may wait for the air: a few lines of `$QRY` */
#define BLE_TX_NUS_RING     1024U

/** Longest wait for room in the ring, for one answer */
#define BLE_TX_NUS_WAIT_MS  3000U

/** Longest value of the position (LNS_LOCATION_MAX of `model/lns_build.h`, with room) */
#define BLE_TX_LOC_MAX      32U

/**
 * @brief The phone connected to the device, or NULL when it leaves
 *
 * Called from the connection callbacks of `rf/ble_manager.c`. The count of
 * what is in the air starts over, and with NULL the answers waiting are
 * dropped and whoever waits for room is told at once.
 */
void ble_tx_set_peer(struct bt_conn *conn);

/**
 * @brief The position for the phone, if it asked for it
 *
 * @param attr The value of Location and Speed
 * @param value Its bytes
 * @param len How many, at most BLE_TX_LOC_MAX
 */
void ble_tx_location(const struct bt_gatt_attr *attr, const uint8_t *value, uint16_t len);

/** @brief The charge of the battery, 0 to 100 */
void ble_tx_battery(uint8_t level);

/**
 * @brief An answer for the phone over NUS, in order with the others
 *
 * @param attr The value of the TX characteristic of NUS
 * @param data The bytes
 * @param len How many, at most BLE_TX_NUS_RING
 * @return APP_OK when it is in the ring; APP_ERR_NOT_INIT without a phone
 *         that asked for NUS; APP_ERR_BUSY when no room came in
 *         BLE_TX_NUS_WAIT_MS; APP_ERR_INVALID_PARAM
 */
app_err_t ble_tx_nus(const struct bt_gatt_attr *attr, const uint8_t *data, uint16_t len);

#ifdef __cplusplus
}
#endif

#endif /* RF_BLE_TX_H */
