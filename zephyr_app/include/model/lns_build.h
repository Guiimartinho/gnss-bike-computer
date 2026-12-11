/**
 * @file lns_build.h
 * @brief Where the device says it is, field by field, for a phone
 *
 * The other direction of `model/lns_parse.h`: the device offers the
 * Bluetooth **Location and Navigation Service** (0x1819), and a phone, or
 * any client of the service, follows the device's own receiver through it
 * (`rf/ble/ble_lns.c`). The legacy has no server: it was only a client of
 * the phone's service (`legacy/rf/ble_api5.c:539-600`), so this follows
 * the specification, not the legacy.
 *
 * What the specification asks (LNS 1.0, Table 3.1; the fields and bits
 * come from the GATT Specification Supplement, in the SIG's public
 * repository):
 *
 * | Characteristic | Requirement | Properties | Here |
 * |---|---|---|---|
 * | LN Feature (0x2A6A) | mandatory | read | `LNS_FEATURES`, the same for the life of the device |
 * | Location and Speed (0x2A67) | mandatory | notify | one notification per epoch of the receiver |
 * | Position Quality (0x2A69) | optional | read; notify is excluded | built when it is read |
 * | LN Control Point, Navigation | optional | — | not offered: no feature here needs them |
 *
 * A flag may be set only when its feature bit is (LNS 1.0, 3.2.1.1 and
 * 3.3.1.1), so `LNS_FEATURES` lists exactly what the builders below can put
 * in: speed, location, elevation, heading, the satellites in the solution,
 * the HDOP and the position status.
 *
 * ## One notification is always enough
 *
 * With the default ATT MTU a notification carries 20 bytes, and the
 * specification sends what does not fit in a following notification
 * (3.2.1). Flags, speed, location, elevation and heading make 17 bytes, so
 * one notification always carries all of them; the UTC time (7 bytes more)
 * and the total distance stay out, and their feature bits are 0.
 *
 * ## Which epochs
 *
 * Only the receiver's. A position the phone gave (`phone`) would go back to
 * the phone it came from, and one a PC gave (`$LOC`, `sim`) is not a
 * position the device measured: the server computes from a positioning
 * system (3.2). Without a fix the notification carries the flags alone,
 * with the status at "no position". An epoch older than
 * `LNS_FIX_MAX_AGE_MS` is not sent at all, since a late position is worth
 * nothing and the specification drops this data rather than keep it (3.6),
 * and it makes Position Quality say "no position".
 *
 * Not tested with a phone.
 */

#ifndef MODEL_LNS_BUILD_H
#define MODEL_LNS_BUILD_H

#include <stdbool.h>
#include <stdint.h>

#include "app/app_events.h"
#include "model/lns_parse.h"

#ifdef __cplusplus
extern "C" {
#endif

/** LN Feature bits of the supplement (0 to 20 are defined); the ones named here */
#define LNS_FEAT_SPEED              (1UL << 0)
#define LNS_FEAT_TOTAL_DISTANCE     (1UL << 1)
#define LNS_FEAT_LOCATION           (1UL << 2)
#define LNS_FEAT_ELEVATION          (1UL << 3)
#define LNS_FEAT_HEADING            (1UL << 4)
#define LNS_FEAT_ROLLING_TIME       (1UL << 5)
#define LNS_FEAT_UTC_TIME           (1UL << 6)
#define LNS_FEAT_BEACONS_IN_SOLUTION (1UL << 10)
#define LNS_FEAT_BEACONS_IN_VIEW    (1UL << 11)
#define LNS_FEAT_HDOP               (1UL << 15)
#define LNS_FEAT_VDOP               (1UL << 16)
#define LNS_FEAT_POSITION_STATUS    (1UL << 20)

/** What this device offers: exactly what the builders below put in */
#define LNS_FEATURES    (LNS_FEAT_SPEED | LNS_FEAT_LOCATION | LNS_FEAT_ELEVATION | \
                         LNS_FEAT_HEADING | LNS_FEAT_BEACONS_IN_SOLUTION | \
                         LNS_FEAT_HDOP | LNS_FEAT_POSITION_STATUS)

/** Position Quality flags; bits 7 and 8 are the status, as in Location and Speed */
#define LNS_Q_BEACONS_IN_SOLUTION   0x0001U
#define LNS_Q_BEACONS_IN_VIEW       0x0002U
#define LNS_Q_TIME_TO_FIRST_FIX     0x0004U
#define LNS_Q_EHPE                  0x0008U
#define LNS_Q_EVPE                  0x0010U
#define LNS_Q_HDOP                  0x0020U
#define LNS_Q_VDOP                  0x0040U

/** Flags, speed, location, elevation and heading: under the 20 bytes of one notification */
#define LNS_LOCATION_MAX    17U

/** Flags, satellites in the solution and HDOP */
#define LNS_QUALITY_MAX     4U

/** Two epochs of the receiver missed: the position is no longer current */
#define LNS_FIX_MAX_AGE_MS  2500U

/** What Position Quality carries */
struct lns_quality {
    uint8_t status;             /**< enum lns_pos_status */
    uint8_t beacons;            /**< satellites in the solution */
    uint8_t hdop_code;          /**< HDOP in steps of 0.2 */
    bool have_beacons;
    bool have_hdop;
};

/**
 * @brief Whether an epoch is the device's own receiver
 *
 * False for a position from the phone or from a PC (`$LOC`).
 */
bool lns_fix_is_own(const struct app_gnss_fix *fix);

/**
 * @brief Whether an epoch of the receiver is still current at @p now_ms
 *
 * Its own and at most `LNS_FIX_MAX_AGE_MS` old, counted on the uptime in
 * milliseconds, through its wrap.
 */
bool lns_fix_is_current(const struct app_gnss_fix *fix, uint32_t now_ms);

/**
 * @brief The fields of Location and Speed for one epoch
 *
 * With a fix: speed, location, elevation (from the receiver) and heading
 * (from the movement), status "position ok". Without one: no field, status
 * "no position". Speed, elevation and heading are rounded to the nearest
 * unit of the service and kept in the range of their fields.
 */
void lns_location_of_fix(const struct app_gnss_fix *fix, struct lns_location *out);

/**
 * @brief Write one Location and Speed value, little endian
 *
 * @return the bytes written, at most `LNS_LOCATION_MAX`; 0, and nothing
 * written, when @p size is too small for what @p loc has
 */
uint16_t lns_build_location(const struct lns_location *loc, uint8_t *buf, uint16_t size);

/**
 * @brief The fields of Position Quality at @p now_ms
 *
 * @param fix the last epoch of the receiver, or NULL before the first
 *
 * No epoch, or one that is no longer current: status "no position" and no
 * field. A current one: its satellites, and with a fix the status "position
 * ok" and the HDOP (an HDOP of 0 is one the receiver did not give, and is
 * left out).
 */
void lns_quality_of_fix(const struct app_gnss_fix *fix, uint32_t now_ms,
                        struct lns_quality *out);

/**
 * @brief Write one Position Quality value, little endian
 *
 * @return the bytes written, at most `LNS_QUALITY_MAX`; 0, and nothing
 * written, when @p size is too small for what @p q has
 */
uint16_t lns_build_quality(const struct lns_quality *q, uint8_t *buf, uint16_t size);

#ifdef __cplusplus
}
#endif

#endif /* MODEL_LNS_BUILD_H */
