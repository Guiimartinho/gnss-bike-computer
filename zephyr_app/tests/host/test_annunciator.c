/**
 * @file test_annunciator.c
 * @brief The buzzer and the RGB LED (src/svc/signal/annunciator.c)
 *
 * The LED against the legacy NeoPixel as oracle: the pulse of
 * notifications_tasks() (legacy/source/display/notifications.c:146-228),
 * traced step by step, the weak order of notifications_setNotify() (:106-131)
 * and the pace blink of SegmentManager::conveyLightNotification()
 * (legacy/source/display/SegmentManager.cpp:43-99). The buzzer, the alarm
 * flash and the pairing blink are new on this board: their reference is
 * docs/16 (Sinais).
 */

#include <math.h>
#include <stdint.h>
#include <string.h>

#include "unity.h"

#include "svc/annunciator.h"

static annunciator_t a;
static ann_out_t o;

void setUp(void)
{
    ann_init(&a);
    (void)memset(&o, 0, sizeof(o));
}

void tearDown(void)
{
}

static void tick(uint32_t t)
{
    ann_tick(&a, t, &o);
}

static bool dark(void)
{
    return (o.rgb[0] == 0U) && (o.rgb[1] == 0U) && (o.rgb[2] == 0U);
}

static ann_view_t pace(float advance_s, float cur_s)
{
    ann_view_t v;

    (void)memset(&v, 0, sizeof(v));
    v.pace = true;
    v.advance_s = advance_s;
    v.cur_s = cur_s;
    return v;
}

static ann_view_t alarm(ann_alarm_t al)
{
    ann_view_t v;

    (void)memset(&v, 0, sizeof(v));
    v.alarm = (uint8_t)al;
    return v;
}

static ann_view_t pairing(void)
{
    ann_view_t v;

    (void)memset(&v, 0, sizeof(v));
    v.pairing = true;
    return v;
}

/*
 * The legacy pulse, traced by hand from notifications_tasks(): the ratio
 * climbs 2, 4, 6, 8, holds 8 for the step that turns it and the 5 of
 * on_time, falls 6, 4, 2 and ends at 0; the colour is rgb * ratio^2 / 255.
 */
static const uint8_t legacy_pulse[] = {4, 16, 36, 64, 64, 64, 64, 64, 64, 64, 36, 16, 4, 0};
#define LEGACY_STEPS ((uint32_t)sizeof(legacy_pulse))

/* ==========================================================================
 * The LED: the legacy pulse
 * ========================================================================== */

static void test_starts_silent_and_dark(void)
{
    tick(0U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
    TEST_ASSERT_TRUE(dark());
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 0U));
}

static void test_the_boot_pulse_is_the_legacy_one_in_red(void)
{
    ann_boot(&a, 0U);
    for (uint32_t i = 0U; i < LEGACY_STEPS; i++) {
        tick(i * ANN_TICK_MS);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(legacy_pulse[i], o.rgb[0], "red, step by step");
        TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[1]);
        TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[2]);
    }
    /* about 0.7 s, then the LED sleeps */
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, LEGACY_STEPS * ANN_TICK_MS));
}

static void test_the_pulse_holds_between_steps(void)
{
    ann_boot(&a, 0U);
    tick(0U);
    tick(49U);
    TEST_ASSERT_EQUAL_UINT8(4U, o.rgb[0]);
    TEST_ASSERT_EQUAL_UINT32(1U, ann_wait_ms(&a, 49U));
    tick(50U);
    TEST_ASSERT_EQUAL_UINT8(16U, o.rgb[0]);
}

static void test_a_segment_ahead_pulses_green_and_one_behind_red(void)
{
    /* SET_NEO_EVENT_BLUE of BoucleCRS.cpp:146 sets rgb[1]: green */
    ann_signal(&a, (uint8_t)APP_SIG_SEG_AHEAD, 0U);
    for (uint32_t i = 0U; i < 4U; i++) {
        tick(i * ANN_TICK_MS);
    }
    TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[0]);
    TEST_ASSERT_EQUAL_UINT8(64U, o.rgb[1]);
    TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[2]);

    setUp();
    ann_signal(&a, (uint8_t)APP_SIG_SEG_BEHIND, 0U);
    for (uint32_t i = 0U; i < 4U; i++) {
        tick(i * ANN_TICK_MS);
    }
    TEST_ASSERT_EQUAL_UINT8(64U, o.rgb[0]);
    TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[1]);
}

static void test_the_end_of_a_segment_waits_for_no_pulse(void)
{
    /* eNeoEventWeakNotify is dropped while a pulse runs */
    ann_boot(&a, 0U);
    tick(0U);
    ann_signal(&a, (uint8_t)APP_SIG_SEG_AHEAD, 10U);
    for (uint32_t i = 1U; i < LEGACY_STEPS; i++) {
        tick(i * ANN_TICK_MS);
        TEST_ASSERT_EQUAL_UINT8(legacy_pulse[i], o.rgb[0]);
        TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[1]);
    }
}

static void test_the_boot_pulse_starts_over_a_running_one(void)
{
    ann_signal(&a, (uint8_t)APP_SIG_SEG_AHEAD, 0U);
    tick(0U);
    tick(50U);
    ann_boot(&a, 100U);
    tick(100U);
    TEST_ASSERT_EQUAL_UINT8(4U, o.rgb[0]);
    TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[1]);

    /* and over one that holds its top */
    setUp();
    ann_signal(&a, (uint8_t)APP_SIG_SEG_AHEAD, 0U);
    for (uint32_t i = 0U; i < 7U; i++) {
        tick(i * ANN_TICK_MS);
    }
    TEST_ASSERT_EQUAL_UINT8(64U, o.rgb[1]);
    ann_boot(&a, 350U);
    for (uint32_t i = 0U; i < LEGACY_STEPS; i++) {
        tick(350U + (i * ANN_TICK_MS));
        TEST_ASSERT_EQUAL_UINT8(legacy_pulse[i], o.rgb[0]);
        TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[1]);
    }
}

static void test_signals_without_a_light_leave_the_led_dark(void)
{
    const uint8_t sigs[] = {APP_SIG_INFO, APP_SIG_GOOD, APP_SIG_BAD, APP_SIG_WARN, APP_SIG_CALL,
                            APP_SIG_SEG_START};

    for (size_t i = 0U; i < sizeof(sigs); i++) {
        setUp();
        ann_signal(&a, sigs[i], 0U);
        tick(0U);
        tick(150U);
        TEST_ASSERT_TRUE(dark());
    }
}

/* ==========================================================================
 * The LED: the legacy pace blink
 * ========================================================================== */

/* Steps lit in a run, and the step of the first and the second */
static uint32_t lit_steps(uint32_t steps, uint8_t colour, uint32_t *first, uint32_t *second)
{
    uint32_t n = 0U;

    *first = UINT32_MAX;
    *second = UINT32_MAX;
    for (uint32_t i = 0U; i < steps; i++) {
        tick(i * ANN_TICK_MS);
        if (o.rgb[colour] != 0U) {
            TEST_ASSERT_EQUAL_UINT8(0x30U, o.rgb[colour]);
            if (n == 0U) {
                *first = i;
            } else if (n == 1U) {
                *second = i;
            }
            n++;
        }
    }
    return n;
}

static void test_behind_the_record_blinks_red_one_step_in_nine(void)
{
    /* -5 %: off = regFen(-5, -10, 0, 12.5, 1.5) = 7, so on 1, off 7 + 1 */
    ann_view_t v = pace(-5.0f, 100.0f);
    uint32_t first;
    uint32_t second;

    ann_view(&a, &v, 0U);
    TEST_ASSERT_EQUAL_UINT32(10U, lit_steps(90U, 0U, &first, &second));
    TEST_ASSERT_EQUAL_UINT32(9U, second - first);
    TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[2]);
}

static void test_ahead_of_the_record_blinks_blue(void)
{
    ann_view_t v = pace(5.0f, 100.0f);
    uint32_t first;
    uint32_t second;

    ann_view(&a, &v, 0U);
    TEST_ASSERT_EQUAL_UINT32(10U, lit_steps(90U, 2U, &first, &second));
    TEST_ASSERT_EQUAL_UINT32(9U, second - first);
    TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[0]);
}

static void test_the_blink_is_faster_near_the_record(void)
{
    uint32_t first;
    uint32_t second;
    ann_view_t near = pace(-0.5f, 100.0f);  /* off 2.05: 2 */
    ann_view_t far = pace(-10.0f, 100.0f);  /* off 12.5: 12 */
    ann_view_t tie = pace(0.0f, 100.0f);    /* off 1.5: 1, and blue */

    ann_view(&a, &near, 0U);
    (void)lit_steps(40U, 0U, &first, &second);
    TEST_ASSERT_EQUAL_UINT32(4U, second - first);

    setUp();
    ann_view(&a, &far, 0U);
    (void)lit_steps(40U, 0U, &first, &second);
    TEST_ASSERT_EQUAL_UINT32(14U, second - first);

    setUp();
    ann_view(&a, &tie, 0U);
    (void)lit_steps(40U, 2U, &first, &second);
    TEST_ASSERT_EQUAL_UINT32(3U, second - first);
}

static void test_the_blink_waits_seven_seconds_into_the_segment(void)
{
    ann_view_t early = pace(-0.1f, 6.9f);
    ann_view_t in_time = pace(-0.1f, 7.0f);

    ann_view(&a, &early, 0U);
    tick(0U);
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 0U));
    TEST_ASSERT_TRUE(dark());

    ann_view(&a, &in_time, 0U);
    TEST_ASSERT_EQUAL_UINT32(0U, ann_wait_ms(&a, 0U));
}

static void test_the_blink_shows_only_within_ten_percent(void)
{
    ann_view_t out = pace(-10.1f, 100.0f);
    ann_view_t edge = pace(10.0f, 100.0f);

    ann_view(&a, &out, 0U);
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 0U));

    ann_view(&a, &edge, 0U);
    TEST_ASSERT_EQUAL_UINT32(0U, ann_wait_ms(&a, 0U));
}

static void test_a_reading_that_is_not_a_number_shows_nothing(void)
{
    ann_view_t v = pace(NAN, 100.0f);

    ann_view(&a, &v, 0U);
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 0U));
}

static void test_a_pulse_hides_the_blink_and_the_blink_comes_back(void)
{
    ann_view_t v = pace(-5.0f, 100.0f);

    ann_view(&a, &v, 0U);
    ann_signal(&a, (uint8_t)APP_SIG_SEG_AHEAD, 0U);
    for (uint32_t i = 0U; i < LEGACY_STEPS; i++) {
        tick(i * ANN_TICK_MS);
        TEST_ASSERT_EQUAL_UINT8(legacy_pulse[i], o.rgb[1]);
        TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[0]);
    }
    /* the blink goes on where it was */
    for (uint32_t i = LEGACY_STEPS; i < (LEGACY_STEPS + 20U); i++) {
        tick(i * ANN_TICK_MS);
        if (o.rgb[0] != 0U) {
            break;
        }
    }
    TEST_ASSERT_EQUAL_UINT8(0x30U, o.rgb[0]);
}

static void test_the_blink_stops_when_the_segment_leaves(void)
{
    ann_view_t on = pace(-5.0f, 100.0f);
    ann_view_t gone;

    (void)memset(&gone, 0, sizeof(gone));
    ann_view(&a, &on, 0U);
    tick(0U);
    tick(50U);
    TEST_ASSERT_EQUAL_UINT8(0x30U, o.rgb[0]);
    ann_view(&a, &gone, 60U);
    tick(100U);
    TEST_ASSERT_TRUE(dark());
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 100U));
}

static void test_a_blink_that_comes_back_lights_at_once(void)
{
    /* on_time == -1 after a pass without orders: the next pass lights */
    ann_view_t on = pace(-5.0f, 100.0f);
    ann_view_t gone;

    (void)memset(&gone, 0, sizeof(gone));
    ann_view(&a, &on, 0U);
    tick(0U);
    ann_view(&a, &gone, 10U);
    tick(50U);
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 50U));
    ann_view(&a, &on, 500U);
    tick(500U);
    TEST_ASSERT_EQUAL_UINT8(0x30U, o.rgb[0]);
}

static void test_a_new_reading_keeps_the_blink_going(void)
{
    /* the legacy counters run on across new orders */
    ann_view_t v = pace(-5.0f, 100.0f);
    uint32_t lit = 0U;

    ann_view(&a, &v, 0U);
    for (uint32_t i = 0U; i < 90U; i++) {
        if ((i % 20U) == 10U) {
            ann_view(&a, &v, i * ANN_TICK_MS);
        }
        tick(i * ANN_TICK_MS);
        lit += (o.rgb[0] != 0U) ? 1U : 0U;
    }
    TEST_ASSERT_EQUAL_UINT32(10U, lit);
}

/* ==========================================================================
 * The buzzer
 * ========================================================================== */

/* Frequency at each instant, against the expected tune from t0 */
static void expect_tune(const ann_note_t *notes, size_t n, uint32_t t0)
{
    uint32_t t = t0;

    for (size_t i = 0U; i < n; i++) {
        tick(t);
        TEST_ASSERT_EQUAL_UINT16_MESSAGE(notes[i].hz, o.hz, "note start");
        tick(t + notes[i].ms - 1U);
        TEST_ASSERT_EQUAL_UINT16_MESSAGE(notes[i].hz, o.hz, "note end");
        t += notes[i].ms;
    }
    tick(t);
    TEST_ASSERT_EQUAL_UINT16_MESSAGE(0U, o.hz, "silent after the tune");
}

static void test_info_is_one_short_beep_at_the_resonance(void)
{
    const ann_note_t tune[] = {{ANN_HZ_HIGH, 80U}};

    ann_signal(&a, (uint8_t)APP_SIG_INFO, 0U);
    TEST_ASSERT_EQUAL_UINT32(80U, ann_wait_ms(&a, 0U));
    TEST_ASSERT_EQUAL_UINT32(30U, ann_wait_ms(&a, 50U));
    TEST_ASSERT_EQUAL_UINT32(0U, ann_wait_ms(&a, 100U));   /* late: due at once */
    expect_tune(tune, 1U, 0U);
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 80U));
}

static void test_each_signal_plays_its_tune(void)
{
    const ann_note_t good[] = {{ANN_HZ_LOW, 70U}, {0U, 30U}, {ANN_HZ_HIGH, 120U}};
    const ann_note_t bad[] = {{ANN_HZ_HIGH, 70U}, {0U, 30U}, {ANN_HZ_LOW, 160U}};
    const ann_note_t warn[] = {{ANN_HZ_HIGH, 100U}, {0U, 80U}, {ANN_HZ_HIGH, 100U},
                               {0U, 80U}, {ANN_HZ_HIGH, 100U}};
    const ann_note_t call[] = {{ANN_HZ_HIGH, 300U}, {0U, 100U}, {ANN_HZ_HIGH, 300U},
                               {0U, 800U}, {ANN_HZ_HIGH, 300U}, {0U, 100U},
                               {ANN_HZ_HIGH, 300U}};
    const ann_note_t info[] = {{ANN_HZ_HIGH, 80U}};
    const struct {
        uint8_t sig;
        const ann_note_t *tune;
        size_t n;
    } cases[] = {
        {APP_SIG_GOOD, good, 3U},     {APP_SIG_BAD, bad, 3U},
        {APP_SIG_WARN, warn, 5U},     {APP_SIG_CALL, call, 7U},
        {APP_SIG_SEG_START, info, 1U}, {APP_SIG_SEG_AHEAD, good, 3U},
        {APP_SIG_SEG_BEHIND, bad, 3U},
    };

    for (size_t i = 0U; i < (sizeof(cases) / sizeof(cases[0])); i++) {
        setUp();
        ann_signal(&a, cases[i].sig, 1000U);
        expect_tune(cases[i].tune, cases[i].n, 1000U);
    }
}

static void test_none_and_unknown_signals_do_nothing(void)
{
    ann_signal(&a, (uint8_t)APP_SIG_NONE, 0U);
    ann_signal(&a, (uint8_t)APP_SIG_COUNT, 0U);
    ann_signal(&a, 200U, 0U);
    tick(0U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
    TEST_ASSERT_TRUE(dark());
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 0U));
}

static void test_a_more_important_tune_cuts_a_lesser_one(void)
{
    const ann_note_t warn[] = {{ANN_HZ_HIGH, 100U}, {0U, 80U}, {ANN_HZ_HIGH, 100U},
                               {0U, 80U}, {ANN_HZ_HIGH, 100U}};

    ann_signal(&a, (uint8_t)APP_SIG_GOOD, 0U);
    tick(0U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_LOW, o.hz);
    ann_signal(&a, (uint8_t)APP_SIG_WARN, 40U);
    expect_tune(warn, 5U, 40U);
}

static void test_a_less_important_tune_is_dropped(void)
{
    ann_signal(&a, (uint8_t)APP_SIG_WARN, 0U);
    ann_signal(&a, (uint8_t)APP_SIG_INFO, 120U);
    tick(120U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);     /* the rest of the warning, not a beep */
    tick(180U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_HIGH, o.hz);
}

static void test_an_equally_important_tune_starts_over(void)
{
    const ann_note_t bad[] = {{ANN_HZ_HIGH, 70U}, {0U, 30U}, {ANN_HZ_LOW, 160U}};

    ann_signal(&a, (uint8_t)APP_SIG_GOOD, 0U);
    tick(0U);
    ann_signal(&a, (uint8_t)APP_SIG_BAD, 50U);
    expect_tune(bad, 3U, 50U);
}

static void test_a_tune_starts_after_the_last_one_ended(void)
{
    const ann_note_t info[] = {{ANN_HZ_HIGH, 80U}};

    ann_signal(&a, (uint8_t)APP_SIG_CALL, 0U);
    tick(0U);
    tick(2200U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
    ann_signal(&a, (uint8_t)APP_SIG_INFO, 3000U);
    expect_tune(info, 1U, 3000U);
}

static void test_without_sound_the_signals_keep_their_light(void)
{
    ann_sound(&a, false);
    ann_signal(&a, (uint8_t)APP_SIG_SEG_AHEAD, 0U);
    for (uint32_t i = 0U; i < 4U; i++) {
        tick(i * ANN_TICK_MS);
        TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
    }
    TEST_ASSERT_EQUAL_UINT8(64U, o.rgb[1]);
}

static void test_turning_the_sound_off_cuts_a_tune_and_on_again_plays(void)
{
    ann_signal(&a, (uint8_t)APP_SIG_CALL, 0U);
    tick(0U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_HIGH, o.hz);
    ann_sound(&a, false);
    tick(10U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 10U));

    ann_sound(&a, true);
    ann_signal(&a, (uint8_t)APP_SIG_INFO, 20U);
    tick(20U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_HIGH, o.hz);
}

static void test_turning_the_sound_off_when_silent_changes_nothing(void)
{
    ann_sound(&a, false);
    tick(0U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 0U));
}

/* ==========================================================================
 * The alarms of the incident
 * ========================================================================== */

static void test_the_countdown_beeps_and_flashes_red_each_second(void)
{
    ann_view_t v = alarm(ANN_ALARM_COUNTDOWN);

    ann_view(&a, &v, 0U);
    for (uint32_t s = 0U; s < 3U; s++) {
        tick(s * 1000U);
        TEST_ASSERT_EQUAL_UINT16(ANN_HZ_HIGH, o.hz);
        TEST_ASSERT_EQUAL_UINT8(ANN_LED_FULL, o.rgb[0]);
        tick((s * 1000U) + 99U);
        TEST_ASSERT_EQUAL_UINT16(ANN_HZ_HIGH, o.hz);
        tick((s * 1000U) + 100U);
        TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
        TEST_ASSERT_TRUE(dark());
        tick((s * 1000U) + 999U);
        TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
    }
}

static void test_the_siren_alternates_and_flashes_on_the_high_note(void)
{
    ann_view_t v = alarm(ANN_ALARM_SIREN);

    ann_view(&a, &v, 0U);
    for (uint32_t k = 0U; k < 4U; k++) {
        tick(k * 500U);
        TEST_ASSERT_EQUAL_UINT16(ANN_HZ_HIGH, o.hz);
        TEST_ASSERT_EQUAL_UINT8(ANN_LED_FULL, o.rgb[0]);
        tick((k * 500U) + 250U);
        TEST_ASSERT_EQUAL_UINT16(ANN_HZ_LOW, o.hz);
        TEST_ASSERT_TRUE(dark());
    }
}

static void test_the_alarms_ring_whatever_the_sound_choice(void)
{
    ann_view_t v = alarm(ANN_ALARM_SIREN);

    ann_sound(&a, false);
    ann_view(&a, &v, 0U);
    tick(0U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_HIGH, o.hz);
    ann_sound(&a, false);
    tick(250U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_LOW, o.hz);
}

static void test_nothing_cuts_an_alarm(void)
{
    ann_view_t v = alarm(ANN_ALARM_SIREN);

    ann_view(&a, &v, 0U);
    tick(0U);
    ann_signal(&a, (uint8_t)APP_SIG_CALL, 100U);
    tick(250U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_LOW, o.hz);
}

static void test_the_alarm_stops_when_the_model_clears_it(void)
{
    ann_view_t on = alarm(ANN_ALARM_SIREN);
    ann_view_t off = alarm(ANN_ALARM_NONE);

    ann_view(&a, &on, 0U);
    tick(0U);
    ann_view(&a, &off, 100U);
    tick(100U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
    TEST_ASSERT_TRUE(dark());
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 100U));
}

static void test_a_view_without_alarm_leaves_a_tune_alone(void)
{
    ann_view_t off = alarm(ANN_ALARM_NONE);
    ann_view_t on = alarm(ANN_ALARM_COUNTDOWN);

    ann_signal(&a, (uint8_t)APP_SIG_CALL, 0U);
    ann_view(&a, &off, 10U);
    tick(10U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_HIGH, o.hz);

    /* a cleared alarm stops, and clearing it again changes nothing */
    ann_view(&a, &on, 20U);
    ann_view(&a, &off, 30U);
    ann_view(&a, &off, 40U);
    tick(40U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
}

static void test_the_countdown_turns_into_the_siren(void)
{
    ann_view_t count = alarm(ANN_ALARM_COUNTDOWN);
    ann_view_t siren = alarm(ANN_ALARM_SIREN);

    ann_view(&a, &count, 0U);
    tick(0U);
    tick(500U);
    ann_view(&a, &siren, 500U);
    tick(500U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_HIGH, o.hz);
    tick(750U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_LOW, o.hz);
}

static void test_the_same_alarm_runs_on_without_starting_over(void)
{
    ann_view_t v = alarm(ANN_ALARM_SIREN);

    ann_view(&a, &v, 0U);
    tick(0U);
    ann_view(&a, &v, 200U);
    tick(250U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_LOW, o.hz);
}

static void test_an_unknown_alarm_is_no_alarm(void)
{
    ann_view_t v = alarm(ANN_ALARM_SIREN);
    ann_view_t bad;

    (void)memset(&bad, 0, sizeof(bad));
    bad.alarm = 7U;
    ann_view(&a, &bad, 0U);
    tick(0U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);

    ann_view(&a, &v, 10U);
    ann_view(&a, &bad, 20U);
    tick(20U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);

    /* and leaves a tune alone, as no alarm does */
    setUp();
    ann_signal(&a, (uint8_t)APP_SIG_CALL, 0U);
    ann_view(&a, &bad, 10U);
    tick(10U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_HIGH, o.hz);
}

static void test_the_alarm_flash_hides_a_pulse(void)
{
    ann_view_t v = alarm(ANN_ALARM_SIREN);

    ann_signal(&a, (uint8_t)APP_SIG_SEG_AHEAD, 0U);
    ann_view(&a, &v, 0U);
    tick(150U);
    TEST_ASSERT_EQUAL_UINT8(ANN_LED_FULL, o.rgb[0]);
    TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[1]);
    tick(300U);
    TEST_ASSERT_TRUE(dark());
}

/* ==========================================================================
 * The pairing blink
 * ========================================================================== */

static void test_pairing_blinks_blue_once_a_second(void)
{
    ann_view_t v = pairing();
    uint32_t lit = 0U;

    ann_view(&a, &v, 0U);
    for (uint32_t i = 0U; i < 60U; i++) {
        tick(i * ANN_TICK_MS);
        bool on = (i % 20U) < 2U;

        TEST_ASSERT_EQUAL_UINT8_MESSAGE(on ? 0x30U : 0U, o.rgb[2], "blue on two steps in twenty");
        TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[0]);
        lit += on ? 1U : 0U;
    }
    TEST_ASSERT_EQUAL_UINT32(6U, lit);
}

static void test_pairing_shows_under_a_pulse_and_the_pace(void)
{
    ann_view_t v = pairing();

    ann_view(&a, &v, 0U);
    ann_boot(&a, 0U);
    tick(0U);
    TEST_ASSERT_EQUAL_UINT8(4U, o.rgb[0]);
    TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[2]);

    v.pace = true;
    v.advance_s = -5.0f;
    v.cur_s = 100.0f;
    setUp();
    ann_view(&a, &v, 0U);
    for (uint32_t i = 0U; i < 20U; i++) {
        tick(i * ANN_TICK_MS);
        TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[2]);
    }
}

static void test_a_new_light_keeps_the_rhythm_of_the_steps(void)
{
    ann_view_t v = pairing();

    ann_boot(&a, 0U);
    tick(0U);
    ann_view(&a, &v, 70U);
    tick(70U);
    TEST_ASSERT_EQUAL_UINT8(16U, o.rgb[0]);                 /* the step due at 50 */
    TEST_ASSERT_EQUAL_UINT32(30U, ann_wait_ms(&a, 70U));    /* and the next at 100 */
}

static void test_pairing_that_goes_on_does_not_restart(void)
{
    ann_view_t v = pairing();

    ann_view(&a, &v, 0U);
    tick(0U);
    tick(50U);
    tick(100U);
    TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[2]);
    ann_view(&a, &v, 120U);
    tick(150U);
    TEST_ASSERT_EQUAL_UINT8(0U, o.rgb[2]);
}

static void test_the_end_of_pairing_goes_dark_and_sleeps(void)
{
    ann_view_t on = pairing();
    ann_view_t off;

    (void)memset(&off, 0, sizeof(off));
    ann_view(&a, &on, 0U);
    tick(0U);
    TEST_ASSERT_EQUAL_UINT8(0x30U, o.rgb[2]);
    ann_view(&a, &off, 10U);
    tick(10U);
    TEST_ASSERT_TRUE(dark());
    tick(50U);
    TEST_ASSERT_TRUE(dark());
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 50U));
}

/* ==========================================================================
 * Shutdown, time and the view of the model
 * ========================================================================== */

static void test_off_is_silent_and_dark_for_good(void)
{
    ann_view_t siren = alarm(ANN_ALARM_SIREN);
    ann_view_t pair = pairing();

    ann_view(&a, &siren, 0U);
    ann_boot(&a, 0U);
    tick(0U);
    ann_off(&a);
    tick(10U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
    TEST_ASSERT_TRUE(dark());
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 10U));

    ann_boot(&a, 20U);
    ann_signal(&a, (uint8_t)APP_SIG_WARN, 20U);
    ann_view(&a, &siren, 20U);
    ann_view(&a, &pair, 20U);
    ann_sound(&a, true);
    tick(20U);
    tick(70U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
    TEST_ASSERT_TRUE(dark());
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 70U));
}

static void test_the_wait_is_the_nearest_change(void)
{
    ann_signal(&a, (uint8_t)APP_SIG_INFO, 0U);
    ann_boot(&a, 0U);
    tick(0U);
    TEST_ASSERT_EQUAL_UINT32(50U, ann_wait_ms(&a, 0U));     /* the next step */
    tick(50U);
    TEST_ASSERT_EQUAL_UINT32(30U, ann_wait_ms(&a, 50U));    /* the end of the beep */
    TEST_ASSERT_EQUAL_UINT32(0U, ann_wait_ms(&a, 80U));
    TEST_ASSERT_EQUAL_UINT32(0U, ann_wait_ms(&a, 120U));    /* late: due at once */
}

static void test_a_late_tick_catches_up_and_then_runs_from_now(void)
{
    ann_view_t siren = alarm(ANN_ALARM_SIREN);
    ann_view_t pair = pairing();

    /* a pulse long over */
    ann_boot(&a, 0U);
    tick(0U);
    tick(60000U);
    TEST_ASSERT_TRUE(dark());

    /* a blink keeps its pace from now */
    setUp();
    ann_view(&a, &pair, 0U);
    tick(0U);
    tick(60000U);
    TEST_ASSERT_EQUAL_UINT32(50U, ann_wait_ms(&a, 60000U));

    /* a siren that fell far behind plays on from now */
    setUp();
    ann_view(&a, &siren, 0U);
    tick(0U);
    tick(100000U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_HIGH, o.hz);
    TEST_ASSERT_EQUAL_UINT32(250U, ann_wait_ms(&a, 100000U));
}

static void test_time_runs_across_the_uptime_wrap(void)
{
    const uint32_t t0 = UINT32_MAX - 30U;

    ann_signal(&a, (uint8_t)APP_SIG_INFO, t0);
    ann_boot(&a, t0);
    tick(t0);
    tick(t0 + 79U);
    TEST_ASSERT_EQUAL_UINT16(ANN_HZ_HIGH, o.hz);
    TEST_ASSERT_EQUAL_UINT8(16U, o.rgb[0]);
    tick(t0 + 80U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
    tick(t0 + 150U);
    TEST_ASSERT_EQUAL_UINT8(64U, o.rgb[0]);
}

static void test_the_view_reads_the_incident(void)
{
    static ui_model_t m;
    ann_view_t v;
    const struct {
        uint8_t state;
        uint8_t alarm;
    } cases[] = {
        {UI_INC_OFF, ANN_ALARM_NONE},      {UI_INC_SETTLING, ANN_ALARM_NONE},
        {UI_INC_ARMED, ANN_ALARM_NONE},    {UI_INC_RINGING, ANN_ALARM_SIREN},
        {UI_INC_SHAKEN, ANN_ALARM_NONE},   {UI_INC_COUNTING, ANN_ALARM_COUNTDOWN},
        {UI_INC_CRASHED, ANN_ALARM_SIREN},
    };

    for (size_t i = 0U; i < (sizeof(cases) / sizeof(cases[0])); i++) {
        (void)memset(&m, 0, sizeof(m));
        m.inc.state = cases[i].state;
        ann_view_from_model(&m, &v);
        TEST_ASSERT_EQUAL_UINT8(cases[i].alarm, v.alarm);
    }
}

static void test_the_view_reads_the_first_segment_and_the_pairing(void)
{
    static ui_model_t m;
    ann_view_t v;

    (void)memset(&m, 0, sizeof(m));
    m.nseg = 2U;
    m.seg[0].advance_s = -3.5f;
    m.seg[0].cur_s = 42.0f;
    m.seg[1].advance_s = 9.0f;
    m.seg[1].cur_s = 9.0f;
    m.pair.searching = true;
    ann_view_from_model(&m, &v);
    TEST_ASSERT_TRUE(v.pace);
    TEST_ASSERT_EQUAL_FLOAT(-3.5f, v.advance_s);
    TEST_ASSERT_EQUAL_FLOAT(42.0f, v.cur_s);
    TEST_ASSERT_TRUE(v.pairing);

    m.nseg = 1U;
    ann_view_from_model(&m, &v);
    TEST_ASSERT_TRUE(v.pace);

    m.nseg = 0U;
    m.pair.searching = false;
    ann_view_from_model(&m, &v);
    TEST_ASSERT_FALSE(v.pace);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, v.advance_s);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, v.cur_s);
    TEST_ASSERT_FALSE(v.pairing);
}

static void test_no_model_and_no_view_mean_nothing(void)
{
    ann_view_t v;

    (void)memset(&v, 0xA5, sizeof(v));
    ann_view_from_model(NULL, &v);
    TEST_ASSERT_EQUAL_UINT8(ANN_ALARM_NONE, v.alarm);
    TEST_ASSERT_FALSE(v.pace);
    TEST_ASSERT_FALSE(v.pairing);

    ann_view(&a, NULL, 0U);
    tick(0U);
    TEST_ASSERT_EQUAL_UINT16(0U, o.hz);
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, ann_wait_ms(&a, 0U));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_starts_silent_and_dark);
    RUN_TEST(test_the_boot_pulse_is_the_legacy_one_in_red);
    RUN_TEST(test_the_pulse_holds_between_steps);
    RUN_TEST(test_a_segment_ahead_pulses_green_and_one_behind_red);
    RUN_TEST(test_the_end_of_a_segment_waits_for_no_pulse);
    RUN_TEST(test_the_boot_pulse_starts_over_a_running_one);
    RUN_TEST(test_signals_without_a_light_leave_the_led_dark);
    RUN_TEST(test_behind_the_record_blinks_red_one_step_in_nine);
    RUN_TEST(test_ahead_of_the_record_blinks_blue);
    RUN_TEST(test_the_blink_is_faster_near_the_record);
    RUN_TEST(test_the_blink_waits_seven_seconds_into_the_segment);
    RUN_TEST(test_the_blink_shows_only_within_ten_percent);
    RUN_TEST(test_a_reading_that_is_not_a_number_shows_nothing);
    RUN_TEST(test_a_pulse_hides_the_blink_and_the_blink_comes_back);
    RUN_TEST(test_the_blink_stops_when_the_segment_leaves);
    RUN_TEST(test_a_blink_that_comes_back_lights_at_once);
    RUN_TEST(test_a_new_reading_keeps_the_blink_going);
    RUN_TEST(test_info_is_one_short_beep_at_the_resonance);
    RUN_TEST(test_each_signal_plays_its_tune);
    RUN_TEST(test_none_and_unknown_signals_do_nothing);
    RUN_TEST(test_a_more_important_tune_cuts_a_lesser_one);
    RUN_TEST(test_a_less_important_tune_is_dropped);
    RUN_TEST(test_an_equally_important_tune_starts_over);
    RUN_TEST(test_a_tune_starts_after_the_last_one_ended);
    RUN_TEST(test_without_sound_the_signals_keep_their_light);
    RUN_TEST(test_turning_the_sound_off_cuts_a_tune_and_on_again_plays);
    RUN_TEST(test_turning_the_sound_off_when_silent_changes_nothing);
    RUN_TEST(test_the_countdown_beeps_and_flashes_red_each_second);
    RUN_TEST(test_the_siren_alternates_and_flashes_on_the_high_note);
    RUN_TEST(test_the_alarms_ring_whatever_the_sound_choice);
    RUN_TEST(test_nothing_cuts_an_alarm);
    RUN_TEST(test_the_alarm_stops_when_the_model_clears_it);
    RUN_TEST(test_a_view_without_alarm_leaves_a_tune_alone);
    RUN_TEST(test_the_countdown_turns_into_the_siren);
    RUN_TEST(test_the_same_alarm_runs_on_without_starting_over);
    RUN_TEST(test_an_unknown_alarm_is_no_alarm);
    RUN_TEST(test_the_alarm_flash_hides_a_pulse);
    RUN_TEST(test_pairing_blinks_blue_once_a_second);
    RUN_TEST(test_pairing_shows_under_a_pulse_and_the_pace);
    RUN_TEST(test_a_new_light_keeps_the_rhythm_of_the_steps);
    RUN_TEST(test_pairing_that_goes_on_does_not_restart);
    RUN_TEST(test_the_end_of_pairing_goes_dark_and_sleeps);
    RUN_TEST(test_off_is_silent_and_dark_for_good);
    RUN_TEST(test_the_wait_is_the_nearest_change);
    RUN_TEST(test_a_late_tick_catches_up_and_then_runs_from_now);
    RUN_TEST(test_time_runs_across_the_uptime_wrap);
    RUN_TEST(test_the_view_reads_the_incident);
    RUN_TEST(test_the_view_reads_the_first_segment_and_the_pairing);
    RUN_TEST(test_no_model_and_no_view_mean_nothing);
    return UNITY_END();
}
