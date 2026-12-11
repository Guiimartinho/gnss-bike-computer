/**
 * @file solar.c
 * @brief Whether the panels charge the cell (solar.h, docs/16 Carga)
 */

#include "svc/solar.h"

void solar_init(solar_t *s)
{
    s->on = false;
    s->streak = 0U;
    s->mw = 0U;
}

/** uA times mV is nW: the power left over for the cell, in mW */
static uint16_t net_mw(int32_t avg_ua, uint16_t mv)
{
    uint64_t mw;

    if (avg_ua <= 0) {
        return 0U;
    }
    mw = ((uint64_t)(uint32_t)avg_ua * mv) / 1000000U;
    return (mw > UINT16_MAX) ? (uint16_t)UINT16_MAX : (uint16_t)mw;
}

bool solar_update(solar_t *s, const solar_reading_t *r)
{
    bool other;

    if (!r->gauge || r->vbus) {
        /* nothing to go by, or the USB charges and the harvester is blocked */
        solar_init(s);
        return false;
    }
    other = s->on ? (r->avg_ua < SOLAR_LEAVE_UA) : (r->avg_ua >= SOLAR_ENTER_UA);
    if (other) {
        s->streak++;
        if (s->streak >= SOLAR_CONFIRM) {
            s->on = !s->on;
            s->streak = 0U;
        }
    } else {
        s->streak = 0U;
    }
    s->mw = s->on ? net_mw(r->avg_ua, r->mv) : 0U;
    return s->on;
}
