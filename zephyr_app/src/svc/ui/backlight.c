/**
 * @file backlight.c
 * @brief Light of the display (backlight.h, docs/16 Luz do display)
 */

#include "svc/backlight.h"

#include <stddef.h>

/*
 * Level for the ambient light, interpolated in straight lines between the
 * points and held past the ends. Dim in the dark, where the eye is adapted and
 * a bright panel dazzles; stronger towards BACKLIGHT_BRIGHT_LUX, where the
 * light has to compete with the sky to be seen. Above that the automatic light
 * is off, and only a key lights it, at the last level. Bench values.
 */
static const struct {
    float lux;
    uint16_t pm;
} curve[] = {
    {0.0f, 100U},
    {1.0f, 150U},
    {5.0f, 300U},
    {20.0f, 600U},
    {50.0f, 900U},
};

#define CURVE_POINTS (sizeof(curve) / sizeof(curve[0]))

uint16_t backlight_curve_pm(float lux)
{
    /* below the first point, and a not-a-number, take the first level */
    if (!(lux > curve[0].lux)) {
        return curve[0].pm;
    }
    for (size_t i = 1U; i < CURVE_POINTS; i++) {
        if (lux <= curve[i].lux) {
            float f = (lux - curve[i - 1U].lux) / (curve[i].lux - curve[i - 1U].lux);
            float pm = (float)curve[i - 1U].pm + (f * (float)(curve[i].pm - curve[i - 1U].pm));

            return (uint16_t)(pm + 0.5f);
        }
    }
    return curve[CURVE_POINTS - 1U].pm;
}

/** Level the ambient light asks while the light is on */
static uint16_t target_pm(const backlight_t *b)
{
    return b->lux_valid ? backlight_curve_pm(b->lux) : (uint16_t)BACKLIGHT_DEFAULT_PM;
}

void backlight_init(backlight_t *b, bool enabled)
{
    b->state = BACKLIGHT_OFF;
    b->enabled = enabled;
    b->dark = false;
    b->lux_valid = false;
    b->key_ms = 0U;
    b->tick_ms = 0U;
    b->lux = 0.0f;
    b->level = 0.0f;
}

void backlight_enable(backlight_t *b, bool enabled)
{
    b->enabled = enabled;
    if (!enabled) {
        b->state = BACKLIGHT_OFF;
    } else if (b->dark) {
        b->state = BACKLIGHT_AUTO;
    } else {
        /* stays off until a key or little light */
    }
}

void backlight_key(backlight_t *b, uint32_t now_ms)
{
    if (!b->enabled) {
        return;
    }
    b->key_ms = now_ms;
    if (b->state == BACKLIGHT_OFF) {
        b->state = BACKLIGHT_TEMP;
    }
}

void backlight_lux(backlight_t *b, float lux)
{
    /* also false for a not-a-number */
    if (!(lux >= 0.0f)) {
        return;
    }
    float l = (lux > BACKLIGHT_LUX_MAX) ? BACKLIGHT_LUX_MAX : lux;

    if (l < BACKLIGHT_DARK_LUX) {
        b->dark = true;
    } else if (l > BACKLIGHT_BRIGHT_LUX) {
        b->dark = false;
    } else {
        /* between the two thresholds nothing changes */
    }
    if (b->lux_valid) {
        b->lux += BACKLIGHT_LUX_ALPHA * (l - b->lux);
    } else {
        b->lux = l;
        b->lux_valid = true;
    }
    if (!b->enabled) {
        return;
    }
    if (b->dark) {
        b->state = BACKLIGHT_AUTO;
    } else if (b->state == BACKLIGHT_AUTO) {
        b->state = BACKLIGHT_OFF;
    } else {
        /* off or temporary: the light level does not change them */
    }
}

void backlight_tick(backlight_t *b, uint32_t now_ms)
{
    /* only used with the light already on, after a tick that set tick_ms */
    uint32_t dt = now_ms - b->tick_ms;

    b->tick_ms = now_ms;
    if ((b->state == BACKLIGHT_TEMP) && ((now_ms - b->key_ms) >= BACKLIGHT_TEMP_MS)) {
        b->state = BACKLIGHT_OFF;
    }
    if (b->state == BACKLIGHT_OFF) {
        b->level = 0.0f;
        return;
    }

    float target = (float)target_pm(b);

    if (!(b->level > 0.0f)) {
        /* turning on: straight to the level, no fade from dark */
        b->level = target;
        return;
    }
    if (dt > BACKLIGHT_RAMP_MAX_DT_MS) {
        dt = BACKLIGHT_RAMP_MAX_DT_MS;
    }

    float step = ((float)BACKLIGHT_RAMP_PM_S * (float)dt) / 1000.0f;

    if (b->level < target) {
        b->level = ((b->level + step) < target) ? (b->level + step) : target;
    } else {
        b->level = ((b->level - step) > target) ? (b->level - step) : target;
    }
}

bool backlight_is_on(const backlight_t *b)
{
    return b->state != BACKLIGHT_OFF;
}

uint16_t backlight_level_pm(const backlight_t *b)
{
    if (b->state == BACKLIGHT_OFF) {
        return 0U;
    }
    if (!(b->level > 0.0f)) {
        /* on since the last tick: the level it will go straight to */
        return target_pm(b);
    }
    return (uint16_t)(b->level + 0.5f);
}

bool backlight_settled(const backlight_t *b)
{
    return (b->state == BACKLIGHT_OFF) || (backlight_level_pm(b) == target_pm(b));
}
