/**
 * @file card_gate.h
 * @brief When the storage lets the card go: after the FIT of the ride is whole
 *
 * Plain C, no Zephyr (host test test_card_gate). The card leaves the
 * firmware twice: to the PC in MSC and at the shutdown. Both times the
 * storage has to finish the FIT of the ride before it unmounts, and the
 * session at the end of that file needs the totals of the ride, which only
 * the model has: it sends them in the finished activity when it hears the
 * same system state. Both messages reach the storage inbox from different
 * threads, so their order is not fixed. Until 2026-12-10 the storage
 * unmounted on the state alone: in MSC the card went to the PC still
 * mounted, and at the shutdown the FIT closed only when the model happened
 * to answer first.
 *
 * | Case | Result |
 * |---|---|
 * | the card must go and no FIT is open | let go now |
 * | the card must go with a FIT open | wait for the finished ride |
 * | the finished ride closes the FIT | let go now |
 * | the ride closed before the order | no FIT open: let go now |
 * | no finished ride in CARD_GATE_WAIT_MS | close the FIT with the last totals seen and let go |
 * | the system is back on after MSC | mount again and list again |
 * | back on before the card left | it never left: nothing to do |
 *
 * Letting go is the service's job, in this order: the word to a thread
 * that holds the card and the wait for it (storage_card_take()), the last
 * batch of the text log, the unmount, and telling the others
 * (chan_storage_info) that the card is out; at the shutdown, the answer to
 * the system machine.
 */
#ifndef SVC_CARD_GATE_H_
#define SVC_CARD_GATE_H_

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/**
 * How long the storage waits for the model to close the ride. The model
 * answers within one pass of its inbox; this only covers a model that
 * cannot, and with the rest of the storage's part stays under the wait
 * the shutdown gives every service (SYS_SHUTDOWN_TIMEOUT_MS, checked in
 * `storage_svc.c`).
 */
#define CARD_GATE_WAIT_MS   2000U

/** What the storage does after a call, in this order */
#define CARD_GATE_CLOSE_FIT 0x01U   /**< finish the FIT with the last totals seen */
#define CARD_GATE_RELEASE   0x02U   /**< close the text log, unmount, say so */
#define CARD_GATE_MOUNT     0x04U   /**< mount again and list again */

enum card_gate_state {
    CARD_GATE_IN = 0,           /**< the firmware holds the card */
    CARD_GATE_CLOSING,          /**< waiting for the ride to close its FIT */
    CARD_GATE_OUT               /**< let go: on the PC, or the power is going */
};

struct card_gate {
    enum card_gate_state state;
    uint32_t since_ms;          /**< when CLOSING began */
};

/** The firmware holds the card */
void card_gate_init(struct card_gate *g);

/**
 * @brief The card must go: MSC or the shutdown
 * @param fit_open a FIT file is being written
 * @return the actions; nothing when the card is already going
 */
uint8_t card_gate_leave(struct card_gate *g, bool fit_open, uint32_t now_ms);

/** @brief A finished ride reached the storage, which closed its FIT */
uint8_t card_gate_ride_closed(struct card_gate *g);

/** @brief Time passes: the wait for the model has an end */
uint8_t card_gate_tick(struct card_gate *g, uint32_t now_ms);

/** @brief The system is back on after MSC */
uint8_t card_gate_back(struct card_gate *g);

enum card_gate_state card_gate_state(const struct card_gate *g);

#ifdef __cplusplus
}
#endif

#endif /* SVC_CARD_GATE_H_ */
