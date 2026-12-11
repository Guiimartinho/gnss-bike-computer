/**
 * @file segment_record.c
 * @brief The rider's effort on a segment, point by point (segment_record.h)
 */
#include "model/segment_record.h"

#include <math.h>
#include <stddef.h>

/** Points of the reference the record can time */
static uint16_t points_of(const struct seg_record *r, const liste_points_t *ref)
{
    uint16_t n = liste_size(ref);

    return (n < r->cap) ? n : r->cap;
}

/** Share of the way from @p from to @p to that @p at stands at, within [0, 1] */
static float share(float from, float to, float at)
{
    float span = to - from;
    float f = (span > 0.0f) ? ((at - from) / span) : 1.0f;

    if (!(f > 0.0f)) {
        f = 0.0f;   /* also a NaN */
    }
    if (f > 1.0f) {
        f = 1.0f;
    }

    return f;
}

void seg_record_start(struct seg_record *r, float *t, uint16_t cap)
{
    if (r == NULL) {
        return;
    }
    r->t = t;
    r->cap = (t != NULL) ? cap : 0U;
    r->next = 0U;
    r->ref_last = 0.0f;
    r->ride_last = 0.0f;
    if (r->cap > 0U) {
        /* the start is the first point, at 0 on both clocks */
        r->t[0] = 0.0f;
        r->next = 1U;
    }
}

void seg_record_step(struct seg_record *r, const liste_points_t *ref, float ref_now,
                     float ride_now)
{
    if ((r == NULL) || (r->t == NULL) || (ref == NULL)) {
        return;
    }
    /* written so that a NaN fails it too */
    if (!(ref_now > r->ref_last) || !(ride_now >= r->ride_last) || !isfinite(ref_now) ||
        !isfinite(ride_now)) {
        return;
    }

    uint16_t n = points_of(r, ref);

    while ((uint32_t)r->next + 1U < (uint32_t)n) {
        const point_t *p = liste_get_at(ref, (int16_t)r->next);

        if ((p == NULL) || (p->rtime > ref_now)) {
            break;
        }
        r->t[r->next] = r->ride_last +
                        (share(r->ref_last, ref_now, p->rtime) * (ride_now - r->ride_last));
        r->next++;
    }
    r->ref_last = ref_now;
    r->ride_last = ride_now;
}

bool seg_record_finish(struct seg_record *r, const liste_points_t *ref, float ride_end)
{
    if ((r == NULL) || (r->t == NULL) || (ref == NULL) || !isfinite(ride_end) ||
        !(ride_end > 0.0f)) {
        return false;
    }

    uint16_t n = points_of(r, ref);

    if (n < 2U) {
        return false;
    }

    const point_t *last = liste_get_at(ref, (int16_t)(n - 1U));

    if (last == NULL) {
        return false;
    }
    for (uint16_t k = r->next; (uint32_t)k + 1U < (uint32_t)n; k++) {
        const point_t *p = liste_get_at(ref, (int16_t)k);
        float f = (p != NULL) ? share(r->ref_last, last->rtime, p->rtime) : 1.0f;

        r->t[k] = r->ride_last + (f * (ride_end - r->ride_last));
    }
    r->t[n - 1U] = ride_end;
    r->next = n;
    /* never back in time, from the finish down to the start */
    for (uint16_t k = (uint16_t)(n - 1U); k > 0U; k--) {
        if (r->t[k - 1U] > r->t[k]) {
            r->t[k - 1U] = r->t[k];
        }
    }

    return true;
}

bool seg_record_worth_keeping(float ride_end, float ref_total)
{
    if (!isfinite(ride_end) || !isfinite(ref_total) || !(ride_end > 0.0f)) {
        return false;
    }

    return (ride_end < ref_total) && (ride_end >= (ref_total * SEG_RECORD_MIN_RATIO));
}
