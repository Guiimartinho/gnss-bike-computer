/**
 * @file loc_arbiter.c
 * @brief Which of the position sources the model listens to
 *
 * The rule, line by line from the legacy, in model/loc_arbiter.h.
 */

#include <string.h>

#include "model/loc_arbiter.h"

void loc_arbiter_init(struct loc_arbiter *a)
{
    if (a != NULL) {
        (void)memset(a, 0, sizeof(*a));
    }
}

void loc_arbiter_feed(struct loc_arbiter *a, enum loc_arb_src src, uint32_t now_ms)
{
    if ((a == NULL) || (src == LOC_ARB_NONE) || (src > LOC_ARB_SIM)) {
        return;
    }

    a->seen_ms[src] = now_ms;
    a->fresh[src] = true;
    a->started[src] = true;
}

uint32_t loc_arbiter_age(const struct loc_arbiter *a, enum loc_arb_src src, uint32_t now_ms)
{
    if ((a == NULL) || (src == LOC_ARB_NONE) || (src > LOC_ARB_SIM) || !a->started[src]) {
        return UINT32_MAX;
    }

    return now_ms - a->seen_ms[src];
}

void loc_arbiter_receiver(struct loc_arbiter *a, bool fix, uint32_t now_ms)
{
    if (a == NULL) {
        return;
    }

    /*
     * Back after a silence, or speaking for the first time: whatever aid
     * went before found it asleep or not configured. The run starts over,
     * and the LOC_ARB_AID_RUN-th phone position from here aids a receiver
     * that answers. Until 2026-12-11 the aid went once per run: a ride on
     * the trainer with the phone sending, then out on the road, left the
     * receiver to search alone.
     */
    if ((a->rx_ms == 0U) || ((now_ms - a->rx_ms) > LOC_ARB_RX_BACK_MS)) {
        a->lns_run = 0U;
    }
    a->rx_ms = now_ms;
    a->rx_fix = fix;
    if (fix) {
        loc_arbiter_feed(a, LOC_ARB_GPS, now_ms);
    }
}

bool loc_arbiter_rx_fix(const struct loc_arbiter *a, uint32_t now_ms)
{
    return (a != NULL) && a->rx_fix && ((now_ms - a->rx_ms) <= LOC_ARB_RX_FIX_MS);
}

uint32_t loc_arbiter_last_age(const struct loc_arbiter *a, uint32_t now_ms)
{
    uint32_t age = UINT32_MAX;

    for (uint32_t s = (uint32_t)LOC_ARB_GPS; s <= (uint32_t)LOC_ARB_SIM; s++) {
        uint32_t one = loc_arbiter_age(a, (enum loc_arb_src)s, now_ms);

        if (one < age) {
            age = one;
        }
    }

    return age;
}

/** Take the "arrived and not yet used" mark of one source */
static bool take(struct loc_arbiter *a, enum loc_arb_src src)
{
    bool was = a->fresh[src];

    a->fresh[src] = false;

    return was;
}

/** The rule of the legacy; loc_arbiter_pick() counts the phone's run around it */
static enum loc_arb_src choose(struct loc_arbiter *a, uint32_t now_ms, bool gps_has_fix)
{
    /* the simulated ride wins, and holds the floor between its frames */
    if (take(a, LOC_ARB_SIM)) {
        return LOC_ARB_SIM;
    }
    if (loc_arbiter_age(a, LOC_ARB_SIM, now_ms) < LOC_ARB_SIM_BLOCK_MS) {
        /*
         * Recent but not new: nothing at all this epoch. Falling through
         * to the receiver here would make the bike jump between the
         * simulated track and where it really is.
         */
        (void)take(a, LOC_ARB_GPS);
        (void)take(a, LOC_ARB_LNS);

        return LOC_ARB_NONE;
    }

    if (take(a, LOC_ARB_GPS)) {
        return LOC_ARB_GPS;
    }
    if (loc_arbiter_age(a, LOC_ARB_GPS, now_ms) < LOC_ARB_GPS_BLOCK_MS) {
        (void)take(a, LOC_ARB_LNS);

        return LOC_ARB_NONE;
    }

    /* the phone, and only while the receiver has no fix of its own */
    if (take(a, LOC_ARB_LNS)) {
        return gps_has_fix ? LOC_ARB_NONE : LOC_ARB_LNS;
    }

    return LOC_ARB_NONE;
}

enum loc_arb_src loc_arbiter_pick(struct loc_arbiter *a, uint32_t now_ms, bool gps_has_fix)
{
    if (a == NULL) {
        return LOC_ARB_NONE;
    }

    enum loc_arb_src src = choose(a, now_ms, gps_has_fix);

    /* the run of `m_nb_nrf_pos` (legacy/source/model/Locator.cpp:215 and 234) */
    a->aid = false;
    if (src == LOC_ARB_LNS) {
        if (a->lns_run < UINT16_MAX) {
            a->lns_run++;
        }
        a->aid = (a->lns_run == LOC_ARB_AID_RUN);
    } else if (src == LOC_ARB_GPS) {
        a->lns_run = 0U;
    } else {
        /* the PC, or nothing: the run stays as it is */
    }

    return src;
}

bool loc_arbiter_aid_due(const struct loc_arbiter *a)
{
    return (a != NULL) && a->aid;
}
