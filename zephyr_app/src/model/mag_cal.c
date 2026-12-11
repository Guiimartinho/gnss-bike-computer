/**
 * @file mag_cal.c
 * @brief The field of the device itself, measured by turning it around (mag_cal.h)
 */

#include <math.h>
#include <string.h>

#include "model/mag_cal.h"

void mag_cal_start(struct mag_cal *c, const float *last_gauss)
{
    (void)memset(c, 0, sizeof(*c));
    c->running = true;
    if (last_gauss != NULL) {
        for (int i = 0; i < 3; i++) {
            if (!isfinite(last_gauss[i])) {
                return;     /* no seed: the first reading of the run is it */
            }
        }
        for (int i = 0; i < 3; i++) {
            c->min[i] = last_gauss[i];
            c->max[i] = last_gauss[i];
        }
        c->seeded = true;
    }
}

int16_t mag_cal_counts(float gauss)
{
    float counts = gauss * MAG_CAL_COUNTS_PER_GAUSS;

    if (isnan(counts)) {
        return 0;
    }
    if (counts >= 32767.0f) {
        return INT16_MAX;
    }
    if (counts <= -32768.0f) {
        return INT16_MIN;
    }

    /* to the nearest count, half away from zero */
    return (int16_t)((counts >= 0.0f) ? (counts + 0.5f) : (counts - 0.5f));
}

enum mag_cal_state mag_cal_step(struct mag_cal *c, const float gauss[3], int16_t offset[3],
                                int16_t span[3])
{
    if (!c->running) {
        return MAG_CAL_IDLE;
    }
    for (int i = 0; i < 3; i++) {
        if (!isfinite(gauss[i])) {
            return MAG_CAL_RUNNING;     /* a reading that is not one counts for nothing */
        }
    }

    for (int i = 0; i < 3; i++) {
        if (!c->seeded || (gauss[i] < c->min[i])) {
            c->min[i] = gauss[i];
        }
        if (!c->seeded || (gauss[i] > c->max[i])) {
            c->max[i] = gauss[i];
        }
    }
    c->seeded = true;
    c->steps++;
    if (c->steps <= MAG_CAL_LIMIT) {
        return MAG_CAL_RUNNING;
    }

    bool passed = true;

    c->running = false;
    for (int i = 0; i < 3; i++) {
        span[i] = mag_cal_counts(c->max[i] - c->min[i]);
        offset[i] = mag_cal_counts((c->max[i] + c->min[i]) * 0.5f);
        if (span[i] <= MAG_CAL_MIN_SPAN) {
            passed = false;
        }
    }

    return passed ? MAG_CAL_PASSED : MAG_CAL_FAILED;
}

void mag_cal_apply(const int16_t offset[3], const float gauss[3], float out[3])
{
    for (int i = 0; i < 3; i++) {
        out[i] = gauss[i] - ((float)offset[i] / MAG_CAL_COUNTS_PER_GAUSS);
    }
}
