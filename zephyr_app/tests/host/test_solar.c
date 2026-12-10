/**
 * @file test_solar.c
 * @brief The panels charging the cell, seen by the gauge (src/svc/power/solar.c)
 *
 * New in the port: the legacy has no solar charge, and the ADP5091 of the
 * project board has no line to the MCU (hardware_gnssbike/03), so the
 * reference is docs/16 (Carga): without VBUS, 1 mA into the cell in two
 * readings in a row turns the sun on, below 0.5 mA in two readings in a row
 * turns it off, and VBUS or a gauge that does not answer turn it off at once.
 */

#include <stdint.h>

#include "unity.h"

#include "svc/solar.h"

static solar_t s;

void setUp(void)
{
    solar_init(&s);
}

void tearDown(void)
{
}

/** A reading without the USB, at 3.8 V */
static bool feed(int32_t avg_ua)
{
    solar_reading_t r = {.gauge = true, .vbus = false, .avg_ua = avg_ua, .mv = 3800U};

    return solar_update(&s, &r);
}

static bool feed_at(int32_t avg_ua, uint16_t mv)
{
    solar_reading_t r = {.gauge = true, .vbus = false, .avg_ua = avg_ua, .mv = mv};

    return solar_update(&s, &r);
}

static bool plug(int32_t avg_ua)
{
    solar_reading_t r = {.gauge = true, .vbus = true, .avg_ua = avg_ua, .mv = 3800U};

    return solar_update(&s, &r);
}

static bool no_gauge(int32_t avg_ua)
{
    solar_reading_t r = {.gauge = false, .vbus = false, .avg_ua = avg_ua, .mv = 3800U};

    return solar_update(&s, &r);
}

static void turn_on(void)
{
    (void)feed(5000);
    TEST_ASSERT_TRUE(feed(5000));
}

static void test_it_starts_dark(void)
{
    TEST_ASSERT_FALSE(s.on);
    TEST_ASSERT_EQUAL_UINT8(0U, s.streak);
    TEST_ASSERT_EQUAL_UINT16(0U, s.mw);
}

static void test_one_reading_of_sun_is_not_enough(void)
{
    TEST_ASSERT_FALSE(feed(5000));
    TEST_ASSERT_EQUAL_UINT16(0U, s.mw);
}

static void test_two_readings_in_a_row_turn_it_on(void)
{
    TEST_ASSERT_FALSE(feed(5000));
    TEST_ASSERT_TRUE(feed(5000));
    TEST_ASSERT_EQUAL_UINT16(19U, s.mw);
}

static void test_it_turns_on_from_1_mA(void)
{
    TEST_ASSERT_FALSE(feed(999));
    TEST_ASSERT_FALSE(feed(999));
    TEST_ASSERT_FALSE(feed(999));
    TEST_ASSERT_FALSE(feed(1000));
    TEST_ASSERT_TRUE(feed(1000));
}

static void test_a_shadow_between_two_readings_starts_over(void)
{
    TEST_ASSERT_FALSE(feed(5000));
    TEST_ASSERT_FALSE(feed(900));
    TEST_ASSERT_FALSE(feed(5000));
    TEST_ASSERT_TRUE(feed(5000));
}

static void test_discharging_never_turns_it_on(void)
{
    for (int i = 0; i < 10; i++) {
        TEST_ASSERT_FALSE(feed(-20000));
    }
    TEST_ASSERT_EQUAL_UINT16(0U, s.mw);
}

static void test_one_dip_keeps_it_on(void)
{
    turn_on();
    TEST_ASSERT_TRUE(feed(-3000));
    /* on, but the cell gives this time: nothing is left over */
    TEST_ASSERT_EQUAL_UINT16(0U, s.mw);
    TEST_ASSERT_TRUE(feed(5000));
    TEST_ASSERT_TRUE(feed(0));
    TEST_ASSERT_EQUAL_UINT16(0U, s.mw);
}

static void test_a_dip_between_two_suns_starts_over(void)
{
    turn_on();
    TEST_ASSERT_TRUE(feed(0));
    TEST_ASSERT_TRUE(feed(5000));
    TEST_ASSERT_TRUE(feed(0));
    TEST_ASSERT_TRUE(feed(5000));
}

static void test_two_dips_in_a_row_turn_it_off(void)
{
    turn_on();
    TEST_ASSERT_TRUE(feed(400));
    TEST_ASSERT_FALSE(feed(400));
    TEST_ASSERT_EQUAL_UINT16(0U, s.mw);
}

static void test_it_turns_off_below_half_a_milliamp(void)
{
    turn_on();
    TEST_ASSERT_TRUE(feed(500));
    TEST_ASSERT_TRUE(feed(500));
    TEST_ASSERT_TRUE(feed(500));
    TEST_ASSERT_TRUE(feed(499));
    TEST_ASSERT_FALSE(feed(499));
}

static void test_between_the_thresholds_it_keeps_its_state(void)
{
    for (int i = 0; i < 5; i++) {
        TEST_ASSERT_FALSE(feed(700));
    }
    turn_on();
    for (int i = 0; i < 5; i++) {
        TEST_ASSERT_TRUE(feed(700));
    }
}

static void test_the_usb_turns_it_off_at_once(void)
{
    turn_on();
    TEST_ASSERT_FALSE(plug(30000));
    TEST_ASSERT_FALSE(s.on);
    TEST_ASSERT_EQUAL_UINT16(0U, s.mw);
}

static void test_after_the_usb_it_takes_two_readings_again(void)
{
    turn_on();
    (void)plug(30000);
    TEST_ASSERT_FALSE(feed(5000));
    TEST_ASSERT_TRUE(feed(5000));
}

static void test_the_usb_clears_a_count_under_way(void)
{
    TEST_ASSERT_FALSE(feed(5000));
    TEST_ASSERT_FALSE(plug(30000));
    TEST_ASSERT_EQUAL_UINT8(0U, s.streak);
    TEST_ASSERT_FALSE(feed(5000));
    TEST_ASSERT_TRUE(feed(5000));
}

static void test_a_silent_gauge_turns_it_off_at_once(void)
{
    turn_on();
    TEST_ASSERT_FALSE(no_gauge(5000));
    TEST_ASSERT_EQUAL_UINT16(0U, s.mw);
}

static void test_a_silent_gauge_is_not_a_sunny_reading(void)
{
    TEST_ASSERT_FALSE(feed(5000));
    TEST_ASSERT_FALSE(no_gauge(5000));
    TEST_ASSERT_FALSE(feed(5000));
    TEST_ASSERT_TRUE(feed(5000));
}

static void test_the_power_is_what_the_cell_takes(void)
{
    turn_on();
    TEST_ASSERT_TRUE(feed_at(10000, 3800U));
    TEST_ASSERT_EQUAL_UINT16(38U, s.mw);
    TEST_ASSERT_TRUE(feed_at(2500, 4000U));
    TEST_ASSERT_EQUAL_UINT16(10U, s.mw);
    /* 3.999 mW: whole milliwatts, down */
    TEST_ASSERT_TRUE(feed_at(1000, 3999U));
    TEST_ASSERT_EQUAL_UINT16(3U, s.mw);
}

static void test_no_power_while_dark(void)
{
    TEST_ASSERT_FALSE(feed(50000));
    TEST_ASSERT_EQUAL_UINT16(0U, s.mw);
}

static void test_a_huge_reading_saturates_the_power(void)
{
    (void)feed_at(INT32_MAX, UINT16_MAX);
    TEST_ASSERT_TRUE(feed_at(INT32_MAX, UINT16_MAX));
    TEST_ASSERT_EQUAL_UINT16(UINT16_MAX, s.mw);
    /* 16 383 750 uA at 4 V is 65 535 mW, the last value that fits */
    TEST_ASSERT_TRUE(feed_at(16383750, 4000U));
    TEST_ASSERT_EQUAL_UINT16(65535U, s.mw);
    TEST_ASSERT_TRUE(feed_at(16383500, 4000U));
    TEST_ASSERT_EQUAL_UINT16(65534U, s.mw);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_it_starts_dark);
    RUN_TEST(test_one_reading_of_sun_is_not_enough);
    RUN_TEST(test_two_readings_in_a_row_turn_it_on);
    RUN_TEST(test_it_turns_on_from_1_mA);
    RUN_TEST(test_a_shadow_between_two_readings_starts_over);
    RUN_TEST(test_discharging_never_turns_it_on);
    RUN_TEST(test_one_dip_keeps_it_on);
    RUN_TEST(test_a_dip_between_two_suns_starts_over);
    RUN_TEST(test_two_dips_in_a_row_turn_it_off);
    RUN_TEST(test_it_turns_off_below_half_a_milliamp);
    RUN_TEST(test_between_the_thresholds_it_keeps_its_state);
    RUN_TEST(test_the_usb_turns_it_off_at_once);
    RUN_TEST(test_after_the_usb_it_takes_two_readings_again);
    RUN_TEST(test_the_usb_clears_a_count_under_way);
    RUN_TEST(test_a_silent_gauge_turns_it_off_at_once);
    RUN_TEST(test_a_silent_gauge_is_not_a_sunny_reading);
    RUN_TEST(test_the_power_is_what_the_cell_takes);
    RUN_TEST(test_no_power_while_dark);
    RUN_TEST(test_a_huge_reading_saturates_the_power);
    return UNITY_END();
}
