/**
 * @file backlight.h
 * @brief Light of the display: the state machine of docs/16 (Luz do display)
 *
 * Plain C, no Zephyr (host test test_backlight). The V3 has no light; the new
 * board lights the panel (the Azumo front light of the Sharp, or the light of
 * the JDI) by PWM:
 *
 *  - Off: the start, and the only state when the menu turns the light off;
 *  - Temporary: a key lights it for BACKLIGHT_TEMP_MS, a new key restarts it;
 *  - Automatic: little ambient light (OPT3001) keeps it on until the light
 *    comes back.
 *
 * The light level has hysteresis (dark below BACKLIGHT_DARK_LUX, back above
 * BACKLIGHT_BRIGHT_LUX) so that it does not blink.
 *
 * While it is on, the level follows the ambient light: a curve gives the
 * level for the filtered ambient light (dim in the dark, so it does not dazzle
 * at night; stronger at dusk, when the panel still competes with the sky),
 * and the level ramps towards it at BACKLIGHT_RAMP_PM_S, with no steps.
 * Turning on goes straight to the level; turning off is at once. Levels are in
 * thousandths of the PWM period. Thresholds, time, curve and ramp are starting
 * points, to be set on the bench with the real window and panel.
 */

#ifndef SVC_BACKLIGHT_H
#define SVC_BACKLIGHT_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Light after a key, as docs/16 (bench) */
#define BACKLIGHT_TEMP_MS       10000U
/** Below this, little ambient light (bench) */
#define BACKLIGHT_DARK_LUX      20.0f
/** Above this, the ambient light is back (bench) */
#define BACKLIGHT_BRIGHT_LUX    50.0f

/** Level before the first ambient reading, in thousandths: the 50 % of before (bench) */
#define BACKLIGHT_DEFAULT_PM    500U
/** Fastest change of the level while it is on, in thousandths per second (bench) */
#define BACKLIGHT_RAMP_PM_S     400U
/** Longest time one tick ramps over: a late tick goes on smoothly, it does not jump */
#define BACKLIGHT_RAMP_MAX_DT_MS 100U
/** Weight of a new reading in the filtered ambient light (readings at 1 Hz) */
#define BACKLIGHT_LUX_ALPHA     0.25f
/** Readings above this are clipped: the OPT3001 ends at 83 865 lux */
#define BACKLIGHT_LUX_MAX       100000.0f

typedef enum {
    BACKLIGHT_OFF = 0,
    BACKLIGHT_TEMP,
    BACKLIGHT_AUTO
} backlight_state_t;

typedef struct {
    backlight_state_t state;
    bool enabled;           /**< menu Tela e luz: automatic (true) or off */
    bool dark;              /**< little ambient light, after the hysteresis */
    bool lux_valid;         /**< at least one ambient reading came */
    uint32_t key_ms;        /**< time of the last key */
    uint32_t tick_ms;       /**< time of the last tick: the ramp runs from it */
    float lux;              /**< ambient light, filtered, in lux */
    float level;            /**< level shown, in thousandths; 0 when off */
} backlight_t;

/** Off, light level unknown (taken as enough light) */
void backlight_init(backlight_t *b, bool enabled);

/** Menu Tela e luz: off turns the light off at once; on follows the ambient light */
void backlight_enable(backlight_t *b, bool enabled);

/** A key was pressed */
void backlight_key(backlight_t *b, uint32_t now_ms);

/**
 * New ambient light level, in lux. A negative or not-a-number reading is a
 * glitch and changes nothing.
 */
void backlight_lux(backlight_t *b, float lux);

/** Time goes by: ends the temporary light and ramps the level */
void backlight_tick(backlight_t *b, uint32_t now_ms);

/** Whether the light is on */
bool backlight_is_on(const backlight_t *b);

/** Level to drive, in thousandths of the PWM period: 0 when off */
uint16_t backlight_level_pm(const backlight_t *b);

/** Whether the level is where the ambient light asks: nothing left to ramp */
bool backlight_settled(const backlight_t *b);

/** The curve: level for an ambient light, in thousandths (docs/16) */
uint16_t backlight_curve_pm(float lux);

#ifdef __cplusplus
}
#endif

#endif /* SVC_BACKLIGHT_H */
