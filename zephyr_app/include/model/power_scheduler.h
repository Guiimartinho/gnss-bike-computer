/**
 * @file power_scheduler.h
 * @brief Automatic power-off after a period without activity
 *
 * Port of legacy/source/scheduling/power_scheduler.cpp: 15 minutes without
 * a ping turn the device off. The system state machine (svc/sys_fsm.h)
 * pings it and runs the shutdown when it expires; the legacy called
 * power_scheduler__shutdown() from here.
 *
 * The legacy pings on each location in CRS or PRC and each trainer update
 * in FEC (`legacy/source/model/BoucleCRS.cpp:197`, `BoucleFEC.cpp:83`), so a
 * device parked with a fix, or beside a trainer that sends pages, never
 * turns off. Since 2026-12-11 only motion pings (the owner's decision 15):
 * a fix at the speed that takes the timer of the ride back, and a trainer
 * whose wheel, cranks or watts move. The keys never pinged, here or there.
 *
 * What runs without motion and must not be cut holds the device on, also
 * since 2026-12-11: the bike alarm armed or ringing and the countdown of a
 * crash, an update or a file coming over Bluetooth, a question about the
 * files (`power_svc_hold()`, `app/app_svc.h`). Before, the alarm died 15
 * minutes after the rider walked away.
 */

#ifndef POWER_SCHEDULER_H
#define POWER_SCHEDULER_H

#include <stdbool.h>
#include <stdint.h>

/** Minutes without a ping before the device turns off (legacy POWER_SCHEDULER_MAX_IDLE_MIN) */
#define POWER_SCHEDULER_MAX_IDLE_MIN    15U

/** Activity that keeps the device on */
typedef enum {
    POWER_PING_CRS = 0,     /**< Location processed in CRS or PRC mode */
    POWER_PING_FEC,         /**< Trainer data processed in FEC mode */
    POWER_PING_HOLD,        /**< Something runs that must not be cut (power_svc_hold()) */
} power_ping_t;

/**
 * @brief Start counting the idle time from now
 */
void power_scheduler_init(void);

/**
 * @brief Report activity: restarts the idle time
 * @param type Source of the activity
 */
void power_scheduler_ping(power_ping_t type);

/**
 * @brief Whether a fix says the bike moves
 *
 * The speed that takes the timer of the ride back, ACTIVITY_RESUME_KMH
 * (`model/activity.h`), worked out as the model does from the fix.
 *
 * @param speed_mms ground speed of the fix
 */
bool power_scheduler_fix_moves(uint32_t speed_mms);

/**
 * @brief Whether the trainer says the rider rides
 *
 * The wheel at the same speed as a fix, or any cadence, or any power: a
 * trainer that only sends pages, with nobody on it, keeps nothing on.
 *
 * @param speed_kmh100 wheel speed, 0.01 km/h
 * @param cadence_rpm cadence of the cranks
 * @param power_w power
 */
bool power_scheduler_trainer_moves(uint16_t speed_kmh100, uint8_t cadence_rpm, uint16_t power_w);

/**
 * @brief Check the idle time
 *
 * Call it periodically. Past the limit it returns true once and counts a
 * whole limit again, so a device still running afterwards (on USB, as the
 * legacy retried on every loop) tries again one limit later.
 *
 * @return true when the device should turn off
 */
bool power_scheduler_run(void);

#endif /* POWER_SCHEDULER_H */
