/**
 * @file loc_arbiter.h
 * @brief Which of the position sources the model listens to
 *
 * The device can be told where it is by three different things, and they
 * disagree: the GNSS receiver, a PC driving a simulated ride over the
 * serial commands (`$LOC`, the Zwift mode), and a phone over Bluetooth.
 * Picking one per epoch is not "take the newest": the rule of the legacy
 * has a shape worth keeping.
 *
 * `legacy/source/model/Locator.cpp:111-134`, read line by line:
 *
 * ```
 * if   sim just arrived              -> SIM
 * else if sim is younger than 2000   -> none
 * if   gps just arrived              -> GPS
 * else if gps is younger than 1500   -> none
 * if   lns just arrived and no fix   -> LNS
 * else if lns just arrived           -> none, refused
 * -> none
 * ```
 *
 * Two things in there are easy to miss and are the reason this is a module
 * of its own:
 *
 * 1. **A source that is recent but not new gives nothing at all.** It does
 *    not fall through to the next one. That is what the `else if ... <
 *    2000 -> none` lines are for: between two frames of a simulated ride,
 *    the receiver must not slip a position in and make the bike jump.
 * 2. **The phone is refused while the receiver has a fix**, not merely
 *    while the receiver is recent. A stale fix still counts as a fix.
 *
 * What counts as a position of the receiver is the other half of the rule,
 * in `Locator::tasks()` (`legacy/source/model/Locator.cpp:320-339`): only a
 * valid location marks `gps_loc` as new and young. An epoch without a fix
 * gives the receiver's state and nothing else, so a receiver still
 * searching neither blocks the phone nor counts as a source. The state is
 * the FIX pin the legacy reads (`legacy/source/sensors/GPSMGMT.cpp`,
 * `isFix()`); the project board has no such pin, and the last epoch of the
 * receiver stands for it, see loc_arbiter_receiver().
 *
 * Pure C on the caller's structure, so the host tests read the rule back.
 */

#ifndef MODEL_LOC_ARBITER_H
#define MODEL_LOC_ARBITER_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** A simulated position blocks the others for this long (`Locator.cpp:117`) */
#define LOC_ARB_SIM_BLOCK_MS    2000U

/** And a position from the receiver, for this long (`Locator.cpp:123`) */
#define LOC_ARB_GPS_BLOCK_MS    1500U

/**
 * How long the fix of the receiver's last epoch stands for the FIX pin of
 * the legacy. Six epochs, the window the status bar shows a fix for
 * (POS_MAX_AGE_MS of the model): a receiver that stops talking with a fix
 * refuses the phone that long, and not until the power machine resets it.
 * A choice of this port, which has no pin to read.
 */
#define LOC_ARB_RX_FIX_MS       6000U

/**
 * Phone positions taken in a row, the last of which goes to the receiver
 * as a position to start from: `if (5 == ++m_nb_nrf_pos)` in
 * `legacy/source/model/Locator.cpp:215`.
 */
#define LOC_ARB_AID_RUN         5U

/**
 * Silence of the receiver after which its return starts the run of phone
 * positions over. The legacy sends its one aid to a receiver that never
 * sleeps (`Locator.cpp:215-234`); this one sleeps in the indoor modes, a
 * standby clears its RAM, and an aid that finds it asleep or not yet
 * configured is dropped (`gnss_svc.c`, aid_receiver()). Ten epochs of
 * silence: a receiver that answers, fix or not, never gets near it.
 */
#define LOC_ARB_RX_BACK_MS      10000U

/** Where a position came from */
enum loc_arb_src {
    LOC_ARB_NONE = 0,
    LOC_ARB_GPS,
    LOC_ARB_LNS,    /**< the phone, over the Bluetooth navigation service */
    LOC_ARB_SIM     /**< a PC driving a ride over the serial commands */
};

/** What the rule needs to remember */
struct loc_arbiter {
    uint32_t seen_ms[4];    /**< uptime of the last sample of each source */
    bool fresh[4];          /**< arrived and not yet taken */
    bool started[4];        /**< a first sample ever arrived */
    uint32_t rx_ms;         /**< uptime of the receiver's last epoch, fix or not */
    bool rx_fix;            /**< whether that epoch had a fix */
    uint16_t lns_run;       /**< phone positions taken since the receiver's last */
    bool aid;               /**< the last pick took the LOC_ARB_AID_RUN-th of them */
};

/** Start with nothing from anywhere */
void loc_arbiter_init(struct loc_arbiter *a);

/**
 * A source produced a position.
 *
 * @param src which one; LOC_ARB_NONE is ignored
 * @param now_ms uptime
 */
void loc_arbiter_feed(struct loc_arbiter *a, enum loc_arb_src src, uint32_t now_ms);

/**
 * Pick the source for this epoch, and take it.
 *
 * Taking is the point: a sample is offered once. Calling twice without a
 * new sample in between gives LOC_ARB_NONE the second time, which is what
 * `isUpdated()` does in the legacy.
 *
 * @param gps_has_fix whether the receiver has a fix right now; the phone
 * is refused while it does, however old the fix is
 */
enum loc_arb_src loc_arbiter_pick(struct loc_arbiter *a, uint32_t now_ms, bool gps_has_fix);

/** Age of a source in milliseconds, or UINT32_MAX if it never spoke */
uint32_t loc_arbiter_age(const struct loc_arbiter *a, enum loc_arb_src src, uint32_t now_ms);

/**
 * An epoch of the receiver, with or without a fix.
 *
 * Only an epoch with a fix is a position, fed as LOC_ARB_GPS
 * (`Locator.cpp:320-339`); every epoch gives the receiver's state, which
 * loc_arbiter_rx_fix() reads.
 *
 * @param fix whether the receiver has a fix in this epoch
 * @param now_ms uptime
 */
void loc_arbiter_receiver(struct loc_arbiter *a, bool fix, uint32_t now_ms);

/**
 * Whether the receiver has a fix, the FIX pin of the legacy: its last
 * epoch had one, no older than LOC_ARB_RX_FIX_MS. The model passes it to
 * loc_arbiter_pick().
 */
bool loc_arbiter_rx_fix(const struct loc_arbiter *a, uint32_t now_ms);

/**
 * Age of the youngest position of any source, refused ones included, or
 * UINT32_MAX if none ever came: `Locator::getLastUpdateAge()`
 * (`Locator.cpp:157-163`), with which the legacy gives the ride screens
 * way to the GNSS screen (`legacy/source/vue/VueCRS.cpp:28`).
 */
uint32_t loc_arbiter_last_age(const struct loc_arbiter *a, uint32_t now_ms);

/**
 * Whether the last loc_arbiter_pick() took the LOC_ARB_AID_RUN-th phone
 * position in a row, the one the legacy sends to its receiver
 * (`legacy/source/model/Locator.cpp:215-217`).
 *
 * A position of the receiver starts the run again (`Locator.cpp:234`); one
 * of the PC, or a pick of nothing, leaves it as it is. The run stops
 * counting at UINT16_MAX: the uint16_t of the legacy wraps, and would send
 * the phone's position again after 65 536 more.
 */
bool loc_arbiter_aid_due(const struct loc_arbiter *a);

#ifdef __cplusplus
}
#endif

#endif /* MODEL_LOC_ARBITER_H */
