/**
 * @file test_card_gate.c
 * @brief When the storage lets the card go (svc/card_gate.h)
 *
 * The card goes to the PC in MSC and away at the shutdown, and both times
 * the FIT of the ride must be whole first; the finished ride and the
 * system state reach the storage in either order.
 */
#include "unity.h"
#include "svc/card_gate.h"

static struct card_gate g;

void setUp(void)
{
    card_gate_init(&g);
}

void tearDown(void)
{
}

static void test_it_starts_holding_the_card(void)
{
    TEST_ASSERT_EQUAL(CARD_GATE_IN, card_gate_state(&g));
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_tick(&g, 100000U));
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_ride_closed(&g));
    TEST_ASSERT_EQUAL(CARD_GATE_IN, card_gate_state(&g));
}

static void test_with_no_fit_the_card_goes_at_once(void)
{
    TEST_ASSERT_EQUAL_UINT8(CARD_GATE_RELEASE, card_gate_leave(&g, false, 1000U));
    TEST_ASSERT_EQUAL(CARD_GATE_OUT, card_gate_state(&g));
}

static void test_with_a_fit_open_it_waits_for_the_ride(void)
{
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_leave(&g, true, 1000U));
    TEST_ASSERT_EQUAL(CARD_GATE_CLOSING, card_gate_state(&g));

    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_tick(&g, 1500U));
    TEST_ASSERT_EQUAL_UINT8(CARD_GATE_RELEASE, card_gate_ride_closed(&g));
    TEST_ASSERT_EQUAL(CARD_GATE_OUT, card_gate_state(&g));
}

static void test_a_ride_closed_before_the_order_lets_it_go_at_once(void)
{
    /* the model answered first: the storage closed the FIT on its own */
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_ride_closed(&g));
    TEST_ASSERT_EQUAL_UINT8(CARD_GATE_RELEASE, card_gate_leave(&g, false, 1000U));
}

static void test_a_silent_model_holds_the_card_two_seconds_at_most(void)
{
    (void)card_gate_leave(&g, true, 1000U);

    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_tick(&g, 1000U + CARD_GATE_WAIT_MS - 1U));
    TEST_ASSERT_EQUAL(CARD_GATE_CLOSING, card_gate_state(&g));

    TEST_ASSERT_EQUAL_UINT8(CARD_GATE_CLOSE_FIT | CARD_GATE_RELEASE,
                            card_gate_tick(&g, 1000U + CARD_GATE_WAIT_MS));
    TEST_ASSERT_EQUAL(CARD_GATE_OUT, card_gate_state(&g));

    /* the ride that closes late finds the card gone */
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_ride_closed(&g));
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_tick(&g, 100000U));
}

static void test_the_wait_survives_the_wrap_of_the_clock(void)
{
    (void)card_gate_leave(&g, true, UINT32_MAX - 500U);

    /* before the clock wraps, the end of the wait already has */
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_tick(&g, UINT32_MAX - 100U));
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_tick(&g, 1000U));
    TEST_ASSERT_EQUAL_UINT8(CARD_GATE_CLOSE_FIT | CARD_GATE_RELEASE,
                            card_gate_tick(&g, CARD_GATE_WAIT_MS - 501U));
}

static void test_a_second_order_changes_nothing(void)
{
    (void)card_gate_leave(&g, true, 1000U);

    /* the shutdown on top of MSC keeps the first wait */
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_leave(&g, true, 1900U));
    TEST_ASSERT_EQUAL_UINT8(CARD_GATE_CLOSE_FIT | CARD_GATE_RELEASE,
                            card_gate_tick(&g, 1000U + CARD_GATE_WAIT_MS));

    /* and once out, it stays out */
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_leave(&g, false, 5000U));
    TEST_ASSERT_EQUAL(CARD_GATE_OUT, card_gate_state(&g));
}

static void test_back_on_after_msc_mounts_again(void)
{
    (void)card_gate_leave(&g, false, 1000U);

    TEST_ASSERT_EQUAL_UINT8(CARD_GATE_MOUNT, card_gate_back(&g));
    TEST_ASSERT_EQUAL(CARD_GATE_IN, card_gate_state(&g));

    /* and the next order goes through the whole way again */
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_leave(&g, true, 9000U));
    TEST_ASSERT_EQUAL_UINT8(CARD_GATE_RELEASE, card_gate_ride_closed(&g));
}

static void test_back_on_before_the_card_left_mounts_nothing(void)
{
    (void)card_gate_leave(&g, true, 1000U);

    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_back(&g));
    TEST_ASSERT_EQUAL(CARD_GATE_IN, card_gate_state(&g));

    /* the ride that closes then is an ordinary end of ride */
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_ride_closed(&g));
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_tick(&g, 1000U + CARD_GATE_WAIT_MS));
}

static void test_back_on_while_holding_the_card_mounts_nothing(void)
{
    TEST_ASSERT_EQUAL_UINT8(0U, card_gate_back(&g));
    TEST_ASSERT_EQUAL(CARD_GATE_IN, card_gate_state(&g));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_it_starts_holding_the_card);
    RUN_TEST(test_with_no_fit_the_card_goes_at_once);
    RUN_TEST(test_with_a_fit_open_it_waits_for_the_ride);
    RUN_TEST(test_a_ride_closed_before_the_order_lets_it_go_at_once);
    RUN_TEST(test_a_silent_model_holds_the_card_two_seconds_at_most);
    RUN_TEST(test_the_wait_survives_the_wrap_of_the_clock);
    RUN_TEST(test_a_second_order_changes_nothing);
    RUN_TEST(test_back_on_after_msc_mounts_again);
    RUN_TEST(test_back_on_before_the_card_left_mounts_nothing);
    RUN_TEST(test_back_on_while_holding_the_card_mounts_nothing);
    return UNITY_END();
}
