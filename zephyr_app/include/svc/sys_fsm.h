/**
 * @file sys_fsm.h
 * @brief System and energy state machine (docs/16-arquitetura-firmware.md, Sistema e energia)
 *
 * Runs in the energy service on the Zephyr SMF. The hardware stays outside:
 * the service passes the events in and does what the two operations ask
 * (publish the state, cut the power), so the rules run on the host tests.
 *
 *   Partida -> Ligado: the boot finished
 *   Ligado -> Desligando: menu, long centre key, battery at its end, the
 *                         power key held 3 s (these also from Partida and
 *                         MSC), and 15 min without a ping (legacy
 *                         power_scheduler, only in Ligado)
 *   Ligado -> MSC: $DWN,16 or the menu; a reset or a shutdown leaves it
 *   Desligando -> Desligado: every service acknowledged, or 5 s passed
 *
 * The ping of the automatic power-off follows the legacy in its sources:
 * each location in CRS and PRC (BoucleCRS.cpp:197), each location of the PC
 * in ZWIFT, whose loop is the same (BoucleZwift.h:38-40), and each trainer
 * update in FEC (BoucleFEC.cpp:83). The loop drops a position of the PC
 * outside ZWIFT and one of the receiver inside it before the ping
 * (BoucleCRS.cpp:80-98), so neither keeps the device on. Since 2026-12-11
 * the service only passes the ones that move (model/power_scheduler.h),
 * and its tick goes by the clock (sys_fsm_tick_wait_ms()).
 */

#ifndef SYS_FSM_H
#define SYS_FSM_H

#include <stdbool.h>
#include <stdint.h>

#include <zephyr/smf.h>

#include "app/app_events.h"

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Longest wait for the services to finish their part of the shutdown.
 *
 * The slowest is the storage, which lets the card go only once the FIT is
 * whole: up to 2 s for the model to close the ride, the end of the file,
 * up to 2 s for a writer to give the card back and the last sync, about
 * 6 s when the flash has to erase (`storage_svc.c` checks its sum against
 * this at build time). Until 2026-12-11 this was 5 s, and in that worst
 * case the power was cut in the middle of a write of the FAT. The wait
 * ends as soon as every service answers; only one that cannot holds it.
 */
#define SYS_SHUTDOWN_TIMEOUT_MS     8000U

/** Period of SYS_EV_TICK */
#define SYS_FSM_TICK_MS             1000U

/** Events of the machine */
enum sys_ev {
    SYS_EV_TICK = 0,            /**< every SYS_FSM_TICK_MS, by the clock */
    SYS_EV_READY,               /**< the services started */
    SYS_EV_CMD,                 /**< arg: enum app_cmd_id */
    SYS_EV_ACK,                 /**< arg: enum app_svc_id */
    SYS_EV_FIX,                 /**< a location with a fix, the bike moving; arg: 1 from the PC ($LOC) */
    SYS_EV_TRAINER,             /**< trainer data, the rider riding */
    SYS_EV_MODE,                /**< arg: enum app_mode */
    SYS_EV_VBUS,                /**< arg: 1 present, 0 absent */
    SYS_EV_BATT_CRITICAL,       /**< the gauge flags the end of the battery */
    SYS_EV_POWER_KEY,           /**< the power key held POWER_KEY_OFF_MS (power_key.h) */
    SYS_EV_HOLD                 /**< something runs that the power-off must not cut (power_svc_hold()) */
};

/** What the machine asks of the energy service */
struct sys_fsm_ops {
    /** Publish the new state on chan_system_state */
    void (*publish)(enum app_sys_state state, void *user);
    /** Cut the power: ship mode without VBUS, System OFF with it; may return on a DK */
    void (*power_off)(bool vbus, void *user);
    void *user;
};

struct sys_fsm {
    struct smf_ctx ctx;         /**< first member, for SMF_CTX() */
    const struct sys_fsm_ops *ops;
    uint32_t ack_mask;          /**< services that take part in the shutdown */
    uint32_t acks;
    uint32_t since_ms;          /**< entry time of the shutdown */
    enum app_sys_state state;
    uint8_t mode;               /**< enum app_mode */
    bool vbus;
    enum sys_ev ev;             /**< event being run */
    int32_t arg;
};

/**
 * @brief Start the machine in Partida
 * @param ack_mask Bits (1 << enum app_svc_id) of the services that acknowledge
 */
void sys_fsm_init(struct sys_fsm *f, const struct sys_fsm_ops *ops, uint32_t ack_mask);

/** Run one event */
void sys_fsm_event(struct sys_fsm *f, enum sys_ev ev, int32_t arg);

/** State now */
enum app_sys_state sys_fsm_state(const struct sys_fsm *f);

/**
 * @brief Time left to the next SYS_EV_TICK
 *
 * The tick goes by the clock and not by a quiet inbox: a source that
 * writes more often than once a second must not hold it off.
 *
 * @param now_ms uptime now
 * @param last_tick_ms uptime of the last tick
 * @return milliseconds to wait, 0 when it is due
 */
uint32_t sys_fsm_tick_wait_ms(uint32_t now_ms, uint32_t last_tick_ms);

#ifdef __cplusplus
}
#endif

#endif /* SYS_FSM_H */
