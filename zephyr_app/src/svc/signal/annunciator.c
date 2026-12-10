/**
 * @file annunciator.c
 * @brief The buzzer and the RGB LED (annunciator.h, docs/16 Sinais)
 */

#include "svc/annunciator.h"

#include <math.h>
#include <stddef.h>
#include <string.h>

/* Priorities of the tunes: a tune starts over one of lower or equal priority */
#define PRIO_INFO       1U
#define PRIO_RESULT     2U
#define PRIO_WARN       3U
#define PRIO_CALL       4U
#define PRIO_ALARM      5U

/* The pulse of the legacy (notifications.c:12-13 and 41-52, notifications.h:39-58) */
#define PULSE_MAX       10U     /* _params.max; _params.min is 0 */
#define PULSE_STEP      2U      /* _params.max / ON_STEPS_NB */
#define PULSE_HOLD      5       /* on_time of every SET_NEO_EVENT_* macro */
#define PULSE_FULL      0xFFU

/* The blink of the segment pace (SegmentManager.cpp:63-94) */
#define PACE_START_S    7.0f    /* not shown before this time on the segment */
#define PACE_RANGE_PC   10.0f   /* shown only this close to the record, in % */
#define PACE_OFF_FAR    12.5f   /* steps off at the edge of the range */
#define PACE_OFF_NEAR   1.5f    /* steps off on the record */
#define PACE_LEVEL      0x30U

/* The blink of the pairing search: on for two steps in twenty, one second */
#define PAIR_PERIOD     20U
#define PAIR_ON         2U
#define PAIR_LEVEL      0x30U

/* After a late wake: steps and notes taken at once before starting again from now */
#define STEPS_MAX       20U
#define NOTES_MAX       64U

#define TUNE(t) (t), ((uint8_t)(sizeof(t) / sizeof((t)[0])))

static const ann_note_t tune_info[] = {{ANN_HZ_HIGH, 80U}};
static const ann_note_t tune_good[] = {{ANN_HZ_LOW, 70U}, {0U, 30U}, {ANN_HZ_HIGH, 120U}};
static const ann_note_t tune_bad[] = {{ANN_HZ_HIGH, 70U}, {0U, 30U}, {ANN_HZ_LOW, 160U}};
static const ann_note_t tune_warn[] = {
    {ANN_HZ_HIGH, 100U}, {0U, 80U}, {ANN_HZ_HIGH, 100U}, {0U, 80U}, {ANN_HZ_HIGH, 100U},
};
static const ann_note_t tune_call[] = {
    {ANN_HZ_HIGH, 300U}, {0U, 100U}, {ANN_HZ_HIGH, 300U}, {0U, 800U},
    {ANN_HZ_HIGH, 300U}, {0U, 100U}, {ANN_HZ_HIGH, 300U},
};
/* the alarms of the incident loop; the LED flashes red on their high notes */
static const ann_note_t tune_countdown[] = {{ANN_HZ_HIGH, 100U}, {0U, 900U}};
static const ann_note_t tune_siren[] = {{ANN_HZ_HIGH, 250U}, {ANN_HZ_LOW, 250U}};

enum ann_pulse {
    PULSE_NONE = 0,
    PULSE_GREEN,        /* SET_NEO_EVENT_BLUE of the legacy, which lights green */
    PULSE_RED
};

static const struct {
    const ann_note_t *notes;
    uint8_t len;
    uint8_t prio;
    uint8_t pulse;      /* enum ann_pulse, always weak */
} signals[APP_SIG_COUNT] = {
    [APP_SIG_NONE] = {NULL, 0U, 0U, PULSE_NONE},
    [APP_SIG_INFO] = {TUNE(tune_info), PRIO_INFO, PULSE_NONE},
    [APP_SIG_GOOD] = {TUNE(tune_good), PRIO_RESULT, PULSE_NONE},
    [APP_SIG_BAD] = {TUNE(tune_bad), PRIO_RESULT, PULSE_NONE},
    [APP_SIG_WARN] = {TUNE(tune_warn), PRIO_WARN, PULSE_NONE},
    [APP_SIG_CALL] = {TUNE(tune_call), PRIO_CALL, PULSE_NONE},
    [APP_SIG_SEG_START] = {TUNE(tune_info), PRIO_INFO, PULSE_NONE},
    [APP_SIG_SEG_AHEAD] = {TUNE(tune_good), PRIO_RESULT, PULSE_GREEN},
    [APP_SIG_SEG_BEHIND] = {TUNE(tune_bad), PRIO_RESULT, PULSE_RED},
};

static bool due(uint32_t now_ms, uint32_t at_ms)
{
    return (int32_t)(now_ms - at_ms) >= 0;
}

static void set3(uint8_t *dst, uint8_t r, uint8_t g, uint8_t b)
{
    dst[0] = r;
    dst[1] = g;
    dst[2] = b;
}

/* ==========================================================================
 * Buzzer
 * ========================================================================== */

static void play(annunciator_t *a, const ann_note_t *notes, uint8_t len, uint8_t prio, bool loop,
                 uint32_t now_ms)
{
    a->notes = notes;
    a->len = len;
    a->idx = 0U;
    a->prio = prio;
    a->loop = loop;
    a->note_ms = now_ms;
}

static void silence(annunciator_t *a)
{
    a->notes = NULL;
    a->len = 0U;
    a->idx = 0U;
    a->prio = 0U;
    a->loop = false;
}

static bool alarm_plays(const annunciator_t *a)
{
    return (a->notes != NULL) && (a->prio == PRIO_ALARM);
}

static void tune_advance(annunciator_t *a, uint32_t now_ms)
{
    uint8_t passed = 0U;

    while ((a->notes != NULL) && due(now_ms, a->note_ms + a->notes[a->idx].ms)) {
        a->note_ms += a->notes[a->idx].ms;
        a->idx++;
        if (a->idx >= a->len) {
            if (!a->loop) {
                silence(a);
                break;
            }
            a->idx = 0U;
        }
        passed++;
        if (passed >= NOTES_MAX) {
            a->note_ms = now_ms;
            break;
        }
    }
}

/* ==========================================================================
 * LED
 * ========================================================================== */

static void led_wake(annunciator_t *a, uint32_t now_ms)
{
    if (!a->stepping) {
        a->stepping = true;
        a->step_ms = now_ms;
    }
}

/* _set_notify() and notifications_setNotify() (notifications.c:94-131) */
static void pulse_start(annunciator_t *a, uint8_t r, uint8_t g, uint8_t b, uint32_t now_ms)
{
    if (a->pulse) {
        return;     /* eNeoEventWeakNotify: dropped while a pulse runs */
    }
    set3(a->rgb, r, g, b);
    a->up = true;
    a->pulse = true;
    a->ratio = 0U;
    a->pause = 0;
    a->hold = (uint8_t)PULSE_HOLD;
    led_wake(a, now_ms);
}

/* The pace blink while no pulse runs (notifications.c:148-186) */
static void pace_step(annunciator_t *a)
{
    if (!a->seg_active) {
        a->on_left = -1;
        a->off_left = 0;
        set3(a->led, 0U, 0U, 0U);
        return;
    }
    if (a->on_left == -1) {
        a->on_left = (int16_t)a->seg_on;
        a->off_left = 0;
    }
    if (a->on_left > 0) {
        a->on_left--;
        set3(a->led, a->seg_rgb[0], a->seg_rgb[1], a->seg_rgb[2]);
    } else if (a->off_left > 0) {
        a->off_left--;
        set3(a->led, 0U, 0U, 0U);
    } else {
        a->on_left = (int16_t)a->seg_on;
        a->off_left = (int16_t)a->seg_off;
        set3(a->led, 0U, 0U, 0U);
    }
}

/* One pass of notifications_tasks() (notifications.c:146-228) */
static void led_step(annunciator_t *a)
{
    if (!a->pulse) {
        pace_step(a);
        return;
    }
    if (a->pause <= 0) {
        if (a->up) {
            if (a->ratio >= (PULSE_MAX - PULSE_STEP)) {
                a->up = false;
                a->pause = (int8_t)a->hold;
            } else {
                a->ratio += PULSE_STEP;
            }
        } else if (a->ratio <= PULSE_STEP) {
            a->pulse = false;
            a->ratio = 0U;
        } else {
            a->ratio -= PULSE_STEP;
        }
    } else {
        a->pause--;
    }
    for (uint8_t i = 0U; i < 3U; i++) {
        a->led[i] = (uint8_t)(((uint32_t)a->rgb[i] * a->ratio * a->ratio) / 255U);
    }
}

static void led_advance(annunciator_t *a, uint32_t now_ms)
{
    uint8_t steps = 0U;

    while (a->stepping && due(now_ms, a->step_ms)) {
        a->pair_step = (uint8_t)((a->pair_step + 1U) % PAIR_PERIOD);
        led_step(a);
        a->step_ms += ANN_TICK_MS;
        /* without a pulse or a pace the step has just darkened the LED */
        if (!a->pulse && !a->seg_active && !a->view.pairing) {
            a->stepping = false;
        }
        steps++;
        if (steps >= STEPS_MAX) {
            a->step_ms = now_ms + ANN_TICK_MS;
            break;
        }
    }
}

/* The alarm over everything, the legacy in the middle, the pairing under it */
static void led_compose(const annunciator_t *a, uint8_t *rgb)
{
    if (alarm_plays(a)) {
        set3(rgb, (a->notes[a->idx].hz == ANN_HZ_HIGH) ? ANN_LED_FULL : 0U, 0U, 0U);
    } else if (!a->pulse && !a->seg_active && a->view.pairing) {
        set3(rgb, 0U, 0U, (a->pair_step < PAIR_ON) ? PAIR_LEVEL : 0U);
    } else {
        set3(rgb, a->led[0], a->led[1], a->led[2]);
    }
}

/* regFen() of libraries/utils/utils.c:46-57, unclamped, with B1 never empty here */
static float reg_fen(float val, float b1_i, float b1_f, float b2_i, float b2_f)
{
    return (((val - b1_i) / (b1_f - b1_i)) * (b2_f - b2_i)) + b2_i;
}

/* SegmentManager::conveyLightNotification() (SegmentManager.cpp:43-99) */
static void pace_orders(annunciator_t *a, const ann_view_t *v)
{
    float pc;
    float off;

    a->seg_active = false;
    /* before 7 s the legacy works out a share it never shows */
    if (!v->pace || (v->cur_s < PACE_START_S)) {
        return;
    }
    pc = (100.0f * v->advance_s) / v->cur_s;
    if (pc < 0.0f) {
        off = reg_fen(pc, -PACE_RANGE_PC, 0.0f, PACE_OFF_FAR, PACE_OFF_NEAR);
        set3(a->seg_rgb, PACE_LEVEL, 0U, 0U);
    } else {
        off = reg_fen(pc, 0.0f, PACE_RANGE_PC, PACE_OFF_NEAR, PACE_OFF_FAR);
        set3(a->seg_rgb, 0U, 0U, PACE_LEVEL);
    }
    a->seg_on = 1U;
    if (fabsf(pc) <= PACE_RANGE_PC) {
        a->seg_active = true;
        a->seg_off = (uint8_t)((int32_t)off & 0xFF);
    }
}

/* ==========================================================================
 * API
 * ========================================================================== */

void ann_init(annunciator_t *a)
{
    (void)memset(a, 0, sizeof(*a));
    silence(a);
}

void ann_boot(annunciator_t *a, uint32_t now_ms)
{
    if (a->off) {
        return;
    }
    /* eNeoEventNotify: a strong order, as nothing else runs at boot */
    a->pulse = false;
    pulse_start(a, PULSE_FULL, 0U, 0U, now_ms);
}

void ann_sound(annunciator_t *a, bool on)
{
    a->muted = !on;
    if (a->muted && (a->notes != NULL) && !alarm_plays(a)) {
        silence(a);
    }
}

void ann_signal(annunciator_t *a, uint8_t sig, uint32_t now_ms)
{
    if (a->off || (sig >= (uint8_t)APP_SIG_COUNT)) {
        return;
    }
    if (signals[sig].pulse == (uint8_t)PULSE_GREEN) {
        pulse_start(a, 0U, PULSE_FULL, 0U, now_ms);
    } else if (signals[sig].pulse == (uint8_t)PULSE_RED) {
        pulse_start(a, PULSE_FULL, 0U, 0U, now_ms);
    } else {
        /* no light for this one */
    }
    if ((signals[sig].notes == NULL) || a->muted) {
        return;
    }
    if ((a->notes != NULL) && (a->prio > signals[sig].prio)) {
        return;
    }
    play(a, signals[sig].notes, signals[sig].len, signals[sig].prio, false, now_ms);
}

void ann_view(annunciator_t *a, const ann_view_t *v, uint32_t now_ms)
{
    if (a->off || (v == NULL)) {
        return;
    }

    bool was_pairing = a->view.pairing;
    uint8_t was_alarm = a->view.alarm;

    a->view = *v;
    if (a->view.alarm > (uint8_t)ANN_ALARM_SIREN) {
        a->view.alarm = (uint8_t)ANN_ALARM_NONE;
    }

    pace_orders(a, v);
    if (a->seg_active) {
        led_wake(a, now_ms);
    }
    if (a->view.pairing && !was_pairing) {
        a->pair_step = PAIR_PERIOD - 1U;    /* the first step brings it to 0: on */
        led_wake(a, now_ms);
    }

    if (a->view.alarm != was_alarm) {
        if (a->view.alarm == (uint8_t)ANN_ALARM_COUNTDOWN) {
            play(a, TUNE(tune_countdown), PRIO_ALARM, true, now_ms);
        } else if (a->view.alarm == (uint8_t)ANN_ALARM_SIREN) {
            play(a, TUNE(tune_siren), PRIO_ALARM, true, now_ms);
        } else {
            /* cleared: the tune of the alarm, which nothing else stops, ends */
            silence(a);
        }
    }
}

void ann_off(annunciator_t *a)
{
    silence(a);
    a->pulse = false;
    a->seg_active = false;
    a->stepping = false;
    a->view.pairing = false;
    set3(a->led, 0U, 0U, 0U);
    a->off = true;
}

void ann_tick(annunciator_t *a, uint32_t now_ms, ann_out_t *out)
{
    /* after ann_off() nothing runs, and nothing starts again */
    tune_advance(a, now_ms);
    led_advance(a, now_ms);
    out->hz = (a->notes != NULL) ? a->notes[a->idx].hz : 0U;
    led_compose(a, out->rgb);
}

uint32_t ann_wait_ms(const annunciator_t *a, uint32_t now_ms)
{
    uint32_t wait = UINT32_MAX;

    if (a->notes != NULL) {
        uint32_t end = a->note_ms + a->notes[a->idx].ms;

        wait = due(now_ms, end) ? 0U : (end - now_ms);
    }
    if (a->stepping) {
        uint32_t step = due(now_ms, a->step_ms) ? 0U : (a->step_ms - now_ms);

        if (step < wait) {
            wait = step;
        }
    }
    return wait;
}

void ann_view_from_model(const ui_model_t *m, ann_view_t *v)
{
    (void)memset(v, 0, sizeof(*v));
    if (m == NULL) {
        return;
    }
    switch (m->inc.state) {
    case UI_INC_RINGING:
    case UI_INC_CRASHED:
        v->alarm = (uint8_t)ANN_ALARM_SIREN;
        break;
    case UI_INC_COUNTING:
        v->alarm = (uint8_t)ANN_ALARM_COUNTDOWN;
        break;
    default:
        v->alarm = (uint8_t)ANN_ALARM_NONE;
        break;
    }
    v->pairing = m->pair.searching;
    if (m->nseg > 0U) {
        v->pace = true;
        v->advance_s = m->seg[0].advance_s;
        v->cur_s = m->seg[0].cur_s;
    }
}
