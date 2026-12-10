/**
 * @file test_backlight.c
 * @brief Light of the display (src/svc/ui/backlight.c)
 *
 * The state machine of docs/16 (Luz do display): Off, Temporary for 10 s
 * after a key, Automatic with little ambient light, with hysteresis between
 * 20 and 50 lux; and, while on, the level of the curve for the filtered
 * ambient light, reached by a ramp with no steps. The legacy V3 has no light:
 * there is no legacy oracle, the reference is docs/16.
 */

#include <math.h>

#include "unity.h"

#include "svc/backlight.h"

static backlight_t b;

/* Feeds the same reading until the filter holds it */
static void settle_lux(float lux)
{
    for (int i = 0; i < 80; i++) {
        backlight_lux(&b, lux);
    }
}

/* Ticks every 50 ms until the level settles; returns the biggest step seen */
static uint16_t ramp_until_settled(uint32_t *t)
{
    uint16_t last = backlight_level_pm(&b);
    uint16_t biggest = 0U;

    for (int i = 0; (i < 1000) && !backlight_settled(&b); i++) {
        *t += 50U;
        backlight_tick(&b, *t);

        uint16_t now = backlight_level_pm(&b);
        uint16_t step = (now > last) ? (uint16_t)(now - last) : (uint16_t)(last - now);

        biggest = (step > biggest) ? step : biggest;
        last = now;
    }
    return biggest;
}

void setUp(void)
{
    backlight_init(&b, true);
}

void tearDown(void)
{
}

static void test_starts_off_with_enough_light_assumed(void)
{
    TEST_ASSERT_FALSE(backlight_is_on(&b));
    TEST_ASSERT_EQUAL(BACKLIGHT_OFF, b.state);
    TEST_ASSERT_FALSE(b.dark);
}

static void test_a_key_lights_it_for_ten_seconds(void)
{
    backlight_key(&b, 1000U);
    TEST_ASSERT_TRUE(backlight_is_on(&b));
    backlight_tick(&b, 1000U + BACKLIGHT_TEMP_MS - 1U);
    TEST_ASSERT_TRUE(backlight_is_on(&b));
    backlight_tick(&b, 1000U + BACKLIGHT_TEMP_MS);
    TEST_ASSERT_FALSE(backlight_is_on(&b));
}

static void test_a_new_key_restarts_the_ten_seconds(void)
{
    backlight_key(&b, 0U);
    backlight_key(&b, 8000U);
    backlight_tick(&b, 12000U);
    TEST_ASSERT_TRUE(backlight_is_on(&b));
    backlight_tick(&b, 18000U);
    TEST_ASSERT_FALSE(backlight_is_on(&b));
}

static void test_little_light_keeps_it_on_until_the_light_comes_back(void)
{
    backlight_lux(&b, 5.0f);
    TEST_ASSERT_EQUAL(BACKLIGHT_AUTO, b.state);
    backlight_tick(&b, 3600000U);
    TEST_ASSERT_TRUE(backlight_is_on(&b));
    backlight_lux(&b, 60.0f);
    TEST_ASSERT_FALSE(backlight_is_on(&b));
}

static void test_between_the_thresholds_nothing_changes(void)
{
    /* from dark: stays on */
    backlight_lux(&b, 19.9f);
    backlight_lux(&b, 20.0f);
    backlight_lux(&b, 50.0f);
    TEST_ASSERT_EQUAL(BACKLIGHT_AUTO, b.state);
    /* from bright: stays off */
    backlight_lux(&b, 50.1f);
    TEST_ASSERT_EQUAL(BACKLIGHT_OFF, b.state);
    backlight_lux(&b, 20.0f);
    TEST_ASSERT_EQUAL(BACKLIGHT_OFF, b.state);
}

static void test_temporary_turns_automatic_when_it_gets_dark(void)
{
    backlight_key(&b, 0U);
    backlight_lux(&b, 1.0f);
    TEST_ASSERT_EQUAL(BACKLIGHT_AUTO, b.state);
    backlight_tick(&b, BACKLIGHT_TEMP_MS * 3U);
    TEST_ASSERT_TRUE(backlight_is_on(&b));
}

static void test_a_key_in_automatic_keeps_it_automatic(void)
{
    backlight_lux(&b, 1.0f);
    backlight_key(&b, 100U);
    TEST_ASSERT_EQUAL(BACKLIGHT_AUTO, b.state);
}

static void test_turned_off_in_the_menu_nothing_lights_it(void)
{
    backlight_enable(&b, false);
    backlight_key(&b, 0U);
    TEST_ASSERT_FALSE(backlight_is_on(&b));
    backlight_lux(&b, 1.0f);
    TEST_ASSERT_FALSE(backlight_is_on(&b));
    /* the light level is still followed, for when it comes back on */
    TEST_ASSERT_TRUE(b.dark);
}

static void test_turning_off_in_the_menu_puts_it_out_at_once(void)
{
    backlight_key(&b, 0U);
    backlight_enable(&b, false);
    TEST_ASSERT_FALSE(backlight_is_on(&b));
    backlight_lux(&b, 1.0f);
    backlight_enable(&b, true);
    TEST_ASSERT_EQUAL(BACKLIGHT_AUTO, b.state);
    backlight_enable(&b, false);
    TEST_ASSERT_FALSE(backlight_is_on(&b));
}

static void test_turning_on_in_the_light_stays_off_until_a_key(void)
{
    backlight_enable(&b, false);
    backlight_enable(&b, true);
    TEST_ASSERT_FALSE(backlight_is_on(&b));
    backlight_key(&b, 0U);
    TEST_ASSERT_EQUAL(BACKLIGHT_TEMP, b.state);
}

static void test_the_ten_seconds_survive_the_uptime_wrap(void)
{
    uint32_t t = 0xFFFFF000U;

    backlight_key(&b, t);
    backlight_tick(&b, t + 5000U);          /* wraps past zero */
    TEST_ASSERT_TRUE(backlight_is_on(&b));
    backlight_tick(&b, t + BACKLIGHT_TEMP_MS);
    TEST_ASSERT_FALSE(backlight_is_on(&b));
}

static void test_off_drives_no_level(void)
{
    backlight_tick(&b, 0U);
    TEST_ASSERT_EQUAL_UINT16(0U, backlight_level_pm(&b));
    TEST_ASSERT_TRUE(backlight_settled(&b));
}

static void test_a_key_before_any_reading_lights_at_the_old_fixed_level(void)
{
    backlight_key(&b, 0U);
    /* already the level it goes to, before the tick */
    TEST_ASSERT_EQUAL_UINT16(BACKLIGHT_DEFAULT_PM, backlight_level_pm(&b));
    backlight_tick(&b, 0U);
    TEST_ASSERT_EQUAL_UINT16(BACKLIGHT_DEFAULT_PM, backlight_level_pm(&b));
    TEST_ASSERT_TRUE(backlight_settled(&b));
}

static void test_the_curve_points_and_the_lines_between_them(void)
{
    TEST_ASSERT_EQUAL_UINT16(100U, backlight_curve_pm(0.0f));
    TEST_ASSERT_EQUAL_UINT16(150U, backlight_curve_pm(1.0f));
    TEST_ASSERT_EQUAL_UINT16(300U, backlight_curve_pm(5.0f));
    TEST_ASSERT_EQUAL_UINT16(600U, backlight_curve_pm(20.0f));
    TEST_ASSERT_EQUAL_UINT16(900U, backlight_curve_pm(50.0f));
    /* halfway along each line */
    TEST_ASSERT_EQUAL_UINT16(125U, backlight_curve_pm(0.5f));
    TEST_ASSERT_EQUAL_UINT16(225U, backlight_curve_pm(3.0f));
    TEST_ASSERT_EQUAL_UINT16(450U, backlight_curve_pm(12.5f));
    TEST_ASSERT_EQUAL_UINT16(750U, backlight_curve_pm(35.0f));
}

static void test_the_curve_holds_past_its_ends(void)
{
    TEST_ASSERT_EQUAL_UINT16(100U, backlight_curve_pm(-3.0f));
    TEST_ASSERT_EQUAL_UINT16(100U, backlight_curve_pm(NAN));
    TEST_ASSERT_EQUAL_UINT16(900U, backlight_curve_pm(50.1f));
    TEST_ASSERT_EQUAL_UINT16(900U, backlight_curve_pm(80000.0f));
}

static void test_the_curve_never_goes_down_as_the_light_grows(void)
{
    uint16_t last = 0U;

    for (int i = 0; i <= 1000; i++) {
        uint16_t pm = backlight_curve_pm((float)i * 0.1f);

        TEST_ASSERT_TRUE(pm >= last);
        last = pm;
    }
}

static void test_in_the_dark_it_lights_dim(void)
{
    settle_lux(0.0f);
    backlight_tick(&b, 0U);
    TEST_ASSERT_EQUAL(BACKLIGHT_AUTO, b.state);
    TEST_ASSERT_EQUAL_UINT16(100U, backlight_level_pm(&b));
}

static void test_turning_on_goes_straight_to_the_level(void)
{
    /* 10 lux is dark; the curve gives 300 + 300 * 5 / 15 */
    settle_lux(10.0f);
    backlight_tick(&b, 1000U);
    TEST_ASSERT_EQUAL_UINT16(400U, backlight_level_pm(&b));
    TEST_ASSERT_TRUE(backlight_settled(&b));
}

static void test_the_level_ramps_up_without_steps(void)
{
    uint32_t t = 0U;

    settle_lux(0.0f);
    backlight_tick(&b, t);
    /* 20 lux is between the thresholds: still automatic, now at 600 */
    settle_lux(20.0f);
    TEST_ASSERT_EQUAL(BACKLIGHT_AUTO, b.state);
    t += 50U;
    backlight_tick(&b, t);
    TEST_ASSERT_EQUAL_UINT16(120U, backlight_level_pm(&b));
    TEST_ASSERT_FALSE(backlight_settled(&b));
    /* 500 thousandths at 400 a second: 1.25 s, in steps of 20 */
    TEST_ASSERT_EQUAL_UINT16(20U, ramp_until_settled(&t));
    TEST_ASSERT_EQUAL_UINT32(1250U, t);
    TEST_ASSERT_EQUAL_UINT16(600U, backlight_level_pm(&b));
}

static void test_the_level_ramps_down_without_steps(void)
{
    uint32_t t = 0U;

    settle_lux(19.0f);
    backlight_tick(&b, t);
    TEST_ASSERT_EQUAL_UINT16(580U, backlight_level_pm(&b));
    /* 2 lux: 150 + 150 / 4 = 187.5, rounded to 188 */
    settle_lux(2.0f);
    TEST_ASSERT_EQUAL_UINT16(20U, ramp_until_settled(&t));
    TEST_ASSERT_EQUAL_UINT16(188U, backlight_level_pm(&b));
    /* settled, a tick keeps it there */
    backlight_tick(&b, t + 50U);
    TEST_ASSERT_EQUAL_UINT16(188U, backlight_level_pm(&b));
}

static void test_a_late_tick_goes_on_smoothly_instead_of_jumping(void)
{
    settle_lux(0.0f);
    backlight_tick(&b, 0U);
    settle_lux(19.0f);
    /* a minute late: ramps over 100 ms only, +40 */
    backlight_tick(&b, 60000U);
    TEST_ASSERT_EQUAL_UINT16(140U, backlight_level_pm(&b));
}

static void test_the_ramp_survives_the_uptime_wrap(void)
{
    uint32_t t = 0xFFFFFFC0U;

    settle_lux(0.0f);
    backlight_tick(&b, t);
    settle_lux(19.0f);
    backlight_tick(&b, t + 100U);           /* wraps past zero: 100 ms */
    TEST_ASSERT_EQUAL_UINT16(140U, backlight_level_pm(&b));
}

static void test_turning_off_drops_the_level_at_once(void)
{
    settle_lux(19.0f);
    backlight_tick(&b, 0U);
    TEST_ASSERT_EQUAL_UINT16(580U, backlight_level_pm(&b));
    backlight_enable(&b, false);
    TEST_ASSERT_EQUAL_UINT16(0U, backlight_level_pm(&b));
    backlight_tick(&b, 10U);
    TEST_ASSERT_EQUAL_UINT16(0U, backlight_level_pm(&b));
    /* back on in a darker place: straight to the new level, no ramp from
     * zero nor from the old level */
    settle_lux(0.0f);
    backlight_enable(&b, true);
    TEST_ASSERT_EQUAL_UINT16(100U, backlight_level_pm(&b));
    backlight_tick(&b, 20U);
    TEST_ASSERT_EQUAL_UINT16(100U, backlight_level_pm(&b));
}

static void test_the_ramp_lands_on_the_level_not_past_it(void)
{
    uint32_t t = 0U;

    settle_lux(0.0f);
    backlight_tick(&b, t);
    /* 12.5 lux: 450, 350 above, not a whole number of 20-steps */
    settle_lux(12.5f);
    (void)ramp_until_settled(&t);
    TEST_ASSERT_EQUAL_UINT16(450U, backlight_level_pm(&b));
    TEST_ASSERT_EQUAL_UINT32(900U, t);
}

static void test_a_key_in_bright_light_lights_at_the_top_of_the_curve(void)
{
    settle_lux(1000.0f);
    TEST_ASSERT_EQUAL(BACKLIGHT_OFF, b.state);
    backlight_key(&b, 0U);
    backlight_tick(&b, 0U);
    TEST_ASSERT_EQUAL_UINT16(900U, backlight_level_pm(&b));
}

static void test_the_temporary_light_ends_with_its_level(void)
{
    backlight_key(&b, 0U);
    backlight_tick(&b, 0U);
    backlight_tick(&b, BACKLIGHT_TEMP_MS);
    TEST_ASSERT_EQUAL_UINT16(0U, backlight_level_pm(&b));
    TEST_ASSERT_TRUE(backlight_settled(&b));
}

static void test_the_filter_takes_a_quarter_of_each_change(void)
{
    /* the first reading is taken as it is */
    backlight_lux(&b, 40.0f);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 40.0f, b.lux);
    backlight_lux(&b, 0.0f);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 30.0f, b.lux);
    /* the thresholds look at the reading itself, not the filter */
    TEST_ASSERT_TRUE(b.dark);
}

static void test_a_glitched_reading_changes_nothing(void)
{
    backlight_lux(&b, 5.0f);
    backlight_lux(&b, -1.0f);
    backlight_lux(&b, NAN);
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 5.0f, b.lux);
    TEST_ASSERT_EQUAL(BACKLIGHT_AUTO, b.state);
    /* nor lights it in bright light */
    backlight_init(&b, true);
    backlight_lux(&b, 100.0f);
    backlight_lux(&b, NAN);
    backlight_lux(&b, -0.5f);
    TEST_ASSERT_EQUAL(BACKLIGHT_OFF, b.state);
    TEST_ASSERT_FALSE(b.dark);
}

static void test_a_reading_past_the_sensor_range_is_clipped(void)
{
    backlight_lux(&b, INFINITY);
    TEST_ASSERT_FLOAT_WITHIN(1.0f, BACKLIGHT_LUX_MAX, b.lux);
    /* a second one keeps the filter a number */
    backlight_lux(&b, INFINITY);
    TEST_ASSERT_FLOAT_WITHIN(1.0f, BACKLIGHT_LUX_MAX, b.lux);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_starts_off_with_enough_light_assumed);
    RUN_TEST(test_a_key_lights_it_for_ten_seconds);
    RUN_TEST(test_a_new_key_restarts_the_ten_seconds);
    RUN_TEST(test_little_light_keeps_it_on_until_the_light_comes_back);
    RUN_TEST(test_between_the_thresholds_nothing_changes);
    RUN_TEST(test_temporary_turns_automatic_when_it_gets_dark);
    RUN_TEST(test_a_key_in_automatic_keeps_it_automatic);
    RUN_TEST(test_turned_off_in_the_menu_nothing_lights_it);
    RUN_TEST(test_turning_off_in_the_menu_puts_it_out_at_once);
    RUN_TEST(test_turning_on_in_the_light_stays_off_until_a_key);
    RUN_TEST(test_the_ten_seconds_survive_the_uptime_wrap);
    RUN_TEST(test_off_drives_no_level);
    RUN_TEST(test_a_key_before_any_reading_lights_at_the_old_fixed_level);
    RUN_TEST(test_the_curve_points_and_the_lines_between_them);
    RUN_TEST(test_the_curve_holds_past_its_ends);
    RUN_TEST(test_the_curve_never_goes_down_as_the_light_grows);
    RUN_TEST(test_in_the_dark_it_lights_dim);
    RUN_TEST(test_turning_on_goes_straight_to_the_level);
    RUN_TEST(test_the_level_ramps_up_without_steps);
    RUN_TEST(test_the_level_ramps_down_without_steps);
    RUN_TEST(test_a_late_tick_goes_on_smoothly_instead_of_jumping);
    RUN_TEST(test_the_ramp_survives_the_uptime_wrap);
    RUN_TEST(test_turning_off_drops_the_level_at_once);
    RUN_TEST(test_the_ramp_lands_on_the_level_not_past_it);
    RUN_TEST(test_a_key_in_bright_light_lights_at_the_top_of_the_curve);
    RUN_TEST(test_the_temporary_light_ends_with_its_level);
    RUN_TEST(test_the_filter_takes_a_quarter_of_each_change);
    RUN_TEST(test_a_glitched_reading_changes_nothing);
    RUN_TEST(test_a_reading_past_the_sensor_range_is_clipped);
    return UNITY_END();
}
