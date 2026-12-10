/**
 * @file ble_lns.h
 * @brief The device's own position for a phone, over the Bluetooth
 *        Location and Navigation Service
 *
 * The server side of the service (0x1819): LN Feature, Location and Speed
 * and Position Quality. The fields and the reasons are in
 * `model/lns_build.h`; the other direction, the phone's position for the
 * device, is `rf/ble_lns_client.h`.
 */

#ifndef RF_BLE_LNS_H
#define RF_BLE_LNS_H

#include <stdint.h>
#include <stdbool.h>
#include "app_types.h"

#ifdef __cplusplus
extern "C" {
#endif

struct app_gnss_fix;

/**
 * @brief Check the table of the service once, before the first epoch
 * @return APP_OK on success, error code otherwise
 */
app_err_t ble_lns_init(void);

/**
 * @brief One epoch of the receiver, from the radio thread
 *
 * Kept for Position Quality, and notified as Location and Speed when a
 * client asked and the epoch is still current. Epochs from the phone or
 * from a PC are ignored.
 */
void ble_lns_on_fix(const struct app_gnss_fix *fix);

/**
 * @brief Whether a client asked for Location and Speed
 * @return true if notifications enabled
 */
bool ble_lns_notifications_enabled(void);

#ifdef __cplusplus
}
#endif

#endif /* RF_BLE_LNS_H */
