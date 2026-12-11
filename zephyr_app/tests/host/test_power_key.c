/**
 * @file test_power_key.c
 * @brief Host tests for svc/power/power_key.c: the power key held down.
 *
 * The centre key also reaches the SHPHLD of the nPM1300; held 3 s it shuts
 * the device down from any screen (docs/16, Botão de ligar). The legacy has
 * no such key (it turns off by the menu), so the oracle is the rule of
 * power_key.h: the key that turned the device on never counts, a hold of
 * POWER_KEY_OFF_MS is due once, and each press counts from its own start.
 * At the boot after a System OFF with the cable in, only the cable gone
 * with the key up sends the device back to ship mode.
 */

#include "unity.h"

#include "svc/power_key.h"

static power_key_t key;

void setUp(void)
{
    power_key_init(&key, false);
}

void tearDown(void)
{
}

static void test_the_limits_sit_between_the_long_press_and_the_reset(void)
{
    /* above the 1 s long press of the interface, below the 10 s reset of the nPM1300 */
    TEST_ASSERT_GREATER_THAN_UINT32(1000U, POWER_KEY_OFF_MS);
    TEST_ASSERT_LESS_THAN_UINT32(10000U - 5000U, POWER_KEY_OFF_MS);
}

static void test_nothing_counts_at_rest(void)
{
    TEST_ASSERT_FALSE(power_key_due(&key, 100000U));
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, power_key_wait_ms(&key, 100000U));
}

static void test_the_key_that_turned_it_on_never_counts(void)
{
    power_key_init(&key, true);

    TEST_ASSERT_FALSE(power_key_due(&key, 60000U));
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, power_key_wait_ms(&key, 60000U));

    /* a press event of that same hold, read late, does not arm it either */
    power_key_set(&key, true, 2000U);
    TEST_ASSERT_FALSE(power_key_due(&key, 60000U));
}

static void test_after_that_key_comes_up_a_new_press_counts(void)
{
    power_key_init(&key, true);
    power_key_set(&key, false, 4000U);
    power_key_set(&key, true, 5000U);

    TEST_ASSERT_FALSE(power_key_due(&key, 5000U + POWER_KEY_OFF_MS - 1U));
    TEST_ASSERT_TRUE(power_key_due(&key, 5000U + POWER_KEY_OFF_MS));
}

static void test_a_hold_of_exactly_the_limit_is_due(void)
{
    power_key_set(&key, true, 1000U);

    TEST_ASSERT_FALSE(power_key_due(&key, 1000U + POWER_KEY_OFF_MS - 1U));
    TEST_ASSERT_TRUE(power_key_due(&key, 1000U + POWER_KEY_OFF_MS));
}

static void test_it_is_due_once_per_press(void)
{
    power_key_set(&key, true, 1000U);

    TEST_ASSERT_TRUE(power_key_due(&key, 1000U + POWER_KEY_OFF_MS + 500U));
    TEST_ASSERT_FALSE(power_key_due(&key, 1000U + POWER_KEY_OFF_MS + 600U));
    TEST_ASSERT_FALSE(power_key_due(&key, 60000U));
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, power_key_wait_ms(&key, 60000U));
}

static void test_a_release_before_the_limit_does_nothing(void)
{
    power_key_set(&key, true, 1000U);
    power_key_set(&key, false, 1000U + POWER_KEY_OFF_MS - 1U);

    TEST_ASSERT_FALSE(power_key_due(&key, 1000U + POWER_KEY_OFF_MS));
    TEST_ASSERT_FALSE(power_key_due(&key, 60000U));
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, power_key_wait_ms(&key, 60000U));
}

static void test_each_press_counts_from_its_own_start(void)
{
    power_key_set(&key, true, 0U);
    power_key_set(&key, false, 2000U);
    power_key_set(&key, true, 2500U);

    TEST_ASSERT_FALSE(power_key_due(&key, POWER_KEY_OFF_MS));
    TEST_ASSERT_FALSE(power_key_due(&key, 2500U + POWER_KEY_OFF_MS - 1U));
    TEST_ASSERT_TRUE(power_key_due(&key, 2500U + POWER_KEY_OFF_MS));
}

static void test_a_second_press_event_keeps_the_time_of_the_first(void)
{
    power_key_set(&key, true, 1000U);
    power_key_set(&key, true, 3000U);

    TEST_ASSERT_TRUE(power_key_due(&key, 1000U + POWER_KEY_OFF_MS));
}

static void test_a_release_without_a_press_does_nothing(void)
{
    power_key_set(&key, false, 1000U);
    power_key_set(&key, false, 2000U);

    TEST_ASSERT_FALSE(power_key_due(&key, 60000U));
}

static void test_a_new_press_after_a_due_one_counts_again(void)
{
    power_key_set(&key, true, 0U);
    TEST_ASSERT_TRUE(power_key_due(&key, POWER_KEY_OFF_MS));
    power_key_set(&key, false, 4000U);
    power_key_set(&key, true, 9000U);

    TEST_ASSERT_FALSE(power_key_due(&key, 9000U + POWER_KEY_OFF_MS - 1U));
    TEST_ASSERT_TRUE(power_key_due(&key, 9000U + POWER_KEY_OFF_MS));
}

static void test_a_key_still_down_after_a_due_press_stays_quiet(void)
{
    /* the shutdown runs while the key is held: no second request */
    power_key_set(&key, true, 0U);
    TEST_ASSERT_TRUE(power_key_due(&key, POWER_KEY_OFF_MS));
    power_key_set(&key, true, POWER_KEY_OFF_MS + 100U);

    TEST_ASSERT_FALSE(power_key_due(&key, 3U * POWER_KEY_OFF_MS));
}

static void test_the_wait_shrinks_to_the_due_moment(void)
{
    power_key_set(&key, true, 1000U);

    TEST_ASSERT_EQUAL_UINT32(POWER_KEY_OFF_MS, power_key_wait_ms(&key, 1000U));
    TEST_ASSERT_EQUAL_UINT32(POWER_KEY_OFF_MS - 1500U, power_key_wait_ms(&key, 2500U));
    TEST_ASSERT_EQUAL_UINT32(1U, power_key_wait_ms(&key, 1000U + POWER_KEY_OFF_MS - 1U));
    TEST_ASSERT_EQUAL_UINT32(0U, power_key_wait_ms(&key, 1000U + POWER_KEY_OFF_MS));
    TEST_ASSERT_EQUAL_UINT32(0U, power_key_wait_ms(&key, 1000U + POWER_KEY_OFF_MS + 700U));
}

static void test_the_uptime_wrap_does_not_break_the_count(void)
{
    const uint32_t start = UINT32_MAX - 1000U;

    power_key_set(&key, true, start);

    /* before the counter turns over, while the due moment already has */
    TEST_ASSERT_FALSE(power_key_due(&key, start + 500U));
    TEST_ASSERT_EQUAL_UINT32(POWER_KEY_OFF_MS - 500U, power_key_wait_ms(&key, start + 500U));
    TEST_ASSERT_EQUAL_UINT32(POWER_KEY_OFF_MS - 2001U, power_key_wait_ms(&key, 1000U));
    TEST_ASSERT_FALSE(power_key_due(&key, start + POWER_KEY_OFF_MS - 1U));
    TEST_ASSERT_TRUE(power_key_due(&key, start + POWER_KEY_OFF_MS));
}

static void test_the_cable_gone_while_charging_off_sends_it_back_to_ship_mode(void)
{
    TEST_ASSERT_TRUE(power_key_stays_off(true, false, false));
}

static void test_the_key_or_the_cable_turn_on_a_device_charging_off(void)
{
    /* the key woke it, or is still down while the cable went */
    TEST_ASSERT_FALSE(power_key_stays_off(true, true, false));
    TEST_ASSERT_FALSE(power_key_stays_off(true, false, true));
    TEST_ASSERT_FALSE(power_key_stays_off(true, true, true));
}

static void test_any_other_boot_turns_it_on(void)
{
    /* ship mode left by the key or the cable, a reset, a power-cycle */
    TEST_ASSERT_FALSE(power_key_stays_off(false, false, false));
    TEST_ASSERT_FALSE(power_key_stays_off(false, true, false));
    TEST_ASSERT_FALSE(power_key_stays_off(false, false, true));
    TEST_ASSERT_FALSE(power_key_stays_off(false, true, true));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_the_limits_sit_between_the_long_press_and_the_reset);
    RUN_TEST(test_nothing_counts_at_rest);
    RUN_TEST(test_the_key_that_turned_it_on_never_counts);
    RUN_TEST(test_after_that_key_comes_up_a_new_press_counts);
    RUN_TEST(test_a_hold_of_exactly_the_limit_is_due);
    RUN_TEST(test_it_is_due_once_per_press);
    RUN_TEST(test_a_release_before_the_limit_does_nothing);
    RUN_TEST(test_each_press_counts_from_its_own_start);
    RUN_TEST(test_a_second_press_event_keeps_the_time_of_the_first);
    RUN_TEST(test_a_release_without_a_press_does_nothing);
    RUN_TEST(test_a_new_press_after_a_due_one_counts_again);
    RUN_TEST(test_a_key_still_down_after_a_due_press_stays_quiet);
    RUN_TEST(test_the_wait_shrinks_to_the_due_moment);
    RUN_TEST(test_the_uptime_wrap_does_not_break_the_count);
    RUN_TEST(test_the_cable_gone_while_charging_off_sends_it_back_to_ship_mode);
    RUN_TEST(test_the_key_or_the_cable_turn_on_a_device_charging_off);
    RUN_TEST(test_any_other_boot_turns_it_on);
    return UNITY_END();
}
