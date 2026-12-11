/**
 * @file test_loc_arbiter.c
 * @brief Which position source wins (src/model/loc_arbiter.c)
 *
 * A fidelity test: the rule is `legacy/source/model/Locator.cpp:111-134`,
 * transcribed in `model/loc_arbiter.h`, and every case here is a line of
 * it. The two that a plain "take the newest" gets wrong have tests of
 * their own, because they are the reason the rule is shaped like that:
 *
 * - a source that is recent but not new gives **nothing**, so that between
 *   two frames of a simulated ride the receiver cannot slip a position in
 *   and make the bike jump;
 * - the phone is refused while the receiver has a fix, however old.
 *
 * The receiver's half comes from `Locator::tasks()` (`Locator.cpp:320-339`):
 * only an epoch with a valid location is a position, so a receiver still
 * searching lets the phone in, and its last epoch stands for the FIX pin
 * for LOC_ARB_RX_FIX_MS. The age that turns the ride screens into the GNSS
 * screen is `Locator::getLastUpdateAge()` (`Locator.cpp:157-163`).
 */

#include "unity.h"

#include "model/loc_arbiter.h"

static struct loc_arbiter a;

void setUp(void)
{
    loc_arbiter_init(&a);
}

void tearDown(void) {}

static void test_with_nothing_arriving_there_is_no_source(void)
{
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, 1000U, false));
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, loc_arbiter_age(&a, LOC_ARB_GPS, 1000U));
}

static void test_the_receiver_alone_is_taken(void)
{
    loc_arbiter_feed(&a, LOC_ARB_GPS, 1000U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_GPS, loc_arbiter_pick(&a, 1000U, true));
}

static void test_a_sample_is_offered_only_once(void)
{
    /* `isUpdated()` of the legacy is a one-shot, not an age test */
    loc_arbiter_feed(&a, LOC_ARB_GPS, 1000U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_GPS, loc_arbiter_pick(&a, 1000U, true));
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, 1100U, true));

    loc_arbiter_feed(&a, LOC_ARB_GPS, 2000U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_GPS, loc_arbiter_pick(&a, 2000U, true));
}

static void test_the_simulated_ride_wins_over_the_receiver(void)
{
    loc_arbiter_feed(&a, LOC_ARB_GPS, 1000U);
    loc_arbiter_feed(&a, LOC_ARB_SIM, 1000U);

    TEST_ASSERT_EQUAL_INT(LOC_ARB_SIM, loc_arbiter_pick(&a, 1000U, true));
}

static void test_between_two_frames_of_a_simulation_nothing_slips_in(void)
{
    /*
     * This is the line `else if (sim_loc.getAge() < 2000) return None;`.
     * A receiver position arriving in the gap must not be used: the bike
     * would jump from the simulated track to where the device really is.
     */
    loc_arbiter_feed(&a, LOC_ARB_SIM, 1000U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_SIM, loc_arbiter_pick(&a, 1000U, true));

    loc_arbiter_feed(&a, LOC_ARB_GPS, 1500U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, 1500U, true));

    /* and the receiver sample was used up, not held over */
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, 1600U, true));
}

static void test_the_receiver_comes_back_when_the_simulation_stops(void)
{
    loc_arbiter_feed(&a, LOC_ARB_SIM, 1000U);
    (void)loc_arbiter_pick(&a, 1000U, true);

    /* one millisecond before the block runs out, still nothing */
    loc_arbiter_feed(&a, LOC_ARB_GPS, 1000U + LOC_ARB_SIM_BLOCK_MS - 1U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE,
                          loc_arbiter_pick(&a, 1000U + LOC_ARB_SIM_BLOCK_MS - 1U, true));

    /* at the threshold the receiver is heard again */
    loc_arbiter_feed(&a, LOC_ARB_GPS, 1000U + LOC_ARB_SIM_BLOCK_MS);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_GPS, loc_arbiter_pick(&a, 1000U + LOC_ARB_SIM_BLOCK_MS, true));
}

static void test_the_phone_is_refused_while_the_receiver_has_a_fix(void)
{
    /* the receiver has not spoken for a long time, but it still has a fix */
    loc_arbiter_feed(&a, LOC_ARB_LNS, 10000U);

    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, 10000U, true));
}

static void test_the_phone_is_taken_when_the_receiver_has_no_fix(void)
{
    loc_arbiter_feed(&a, LOC_ARB_LNS, 10000U);

    TEST_ASSERT_EQUAL_INT(LOC_ARB_LNS, loc_arbiter_pick(&a, 10000U, false));
}

static void test_a_recent_receiver_blocks_the_phone_even_with_no_fix(void)
{
    /* `else if (gps_loc.getAge() < 1500) return None;` */
    loc_arbiter_feed(&a, LOC_ARB_GPS, 1000U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_GPS, loc_arbiter_pick(&a, 1000U, false));

    loc_arbiter_feed(&a, LOC_ARB_LNS, 1400U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, 1400U, false));

    /* past the block, and with no fix, the phone is heard */
    loc_arbiter_feed(&a, LOC_ARB_LNS, 1000U + LOC_ARB_GPS_BLOCK_MS);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_LNS,
                          loc_arbiter_pick(&a, 1000U + LOC_ARB_GPS_BLOCK_MS, false));
}

static void test_the_whole_order_with_all_three_talking(void)
{
    loc_arbiter_feed(&a, LOC_ARB_GPS, 1000U);
    loc_arbiter_feed(&a, LOC_ARB_LNS, 1000U);
    loc_arbiter_feed(&a, LOC_ARB_SIM, 1000U);

    /* the simulation first, and it takes the other two with it */
    TEST_ASSERT_EQUAL_INT(LOC_ARB_SIM, loc_arbiter_pick(&a, 1000U, false));
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, 1000U, false));

    /* with the simulation gone, the receiver; the phone waits its turn */
    loc_arbiter_feed(&a, LOC_ARB_GPS, 5000U);
    loc_arbiter_feed(&a, LOC_ARB_LNS, 5000U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_GPS, loc_arbiter_pick(&a, 5000U, false));

    /* and with neither of the other two, the phone */
    loc_arbiter_feed(&a, LOC_ARB_LNS, 9000U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_LNS, loc_arbiter_pick(&a, 9000U, false));
}

static void test_a_simulated_ride_at_one_hertz_never_lets_go(void)
{
    /* a frame a second, and the block is two: the receiver never wins */
    for (unsigned int t = 0U; t < 30U; t++) {
        uint32_t now = 1000U + (t * 1000U);

        loc_arbiter_feed(&a, LOC_ARB_SIM, now);
        loc_arbiter_feed(&a, LOC_ARB_GPS, now);
        TEST_ASSERT_EQUAL_INT(LOC_ARB_SIM, loc_arbiter_pick(&a, now, true));
    }
}

static void test_the_age_of_each_source(void)
{
    loc_arbiter_feed(&a, LOC_ARB_GPS, 1000U);
    TEST_ASSERT_EQUAL_UINT32(0U, loc_arbiter_age(&a, LOC_ARB_GPS, 1000U));
    TEST_ASSERT_EQUAL_UINT32(2500U, loc_arbiter_age(&a, LOC_ARB_GPS, 3500U));
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, loc_arbiter_age(&a, LOC_ARB_LNS, 3500U));
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, loc_arbiter_age(&a, LOC_ARB_NONE, 3500U));
}

static void test_the_clock_wrapping_does_not_unblock_a_source(void)
{
    /* k_uptime_get_32() wraps after 49 days; unsigned arithmetic carries */
    uint32_t late = 0xFFFFFF00UL;

    loc_arbiter_feed(&a, LOC_ARB_SIM, late);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_SIM, loc_arbiter_pick(&a, late, true));

    uint32_t after = late + 500U;   /* wrapped past zero */

    loc_arbiter_feed(&a, LOC_ARB_GPS, after);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, after, true));
    TEST_ASSERT_EQUAL_UINT32(500U, loc_arbiter_age(&a, LOC_ARB_SIM, after));
}

static void test_an_epoch_without_a_fix_is_not_a_position(void)
{
    /* only a valid location marks gps_loc as new (`Locator.cpp:320-339`) */
    loc_arbiter_receiver(&a, false, 1000U);

    TEST_ASSERT_FALSE(loc_arbiter_rx_fix(&a, 1000U));
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, 1000U, loc_arbiter_rx_fix(&a, 1000U)));
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, loc_arbiter_age(&a, LOC_ARB_GPS, 1000U));
}

static void test_an_epoch_with_a_fix_is_a_position(void)
{
    loc_arbiter_receiver(&a, true, 1000U);

    TEST_ASSERT_TRUE(loc_arbiter_rx_fix(&a, 1000U));
    TEST_ASSERT_EQUAL_INT(LOC_ARB_GPS, loc_arbiter_pick(&a, 1000U, loc_arbiter_rx_fix(&a, 1000U)));
    TEST_ASSERT_EQUAL_UINT32(0U, loc_arbiter_age(&a, LOC_ARB_GPS, 1000U));
}

static void test_a_receiver_searching_lets_the_phone_in_every_second(void)
{
    /*
     * The receiver awake without a fix, an epoch a second, and the phone
     * between two of them: the legacy takes the phone every time, since
     * the receiver never renews gps_loc.
     */
    for (uint32_t t = 1000U; t < 11000U; t += 1000U) {
        loc_arbiter_receiver(&a, false, t);
        TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, t, loc_arbiter_rx_fix(&a, t)));

        uint32_t p = t + 500U;

        loc_arbiter_feed(&a, LOC_ARB_LNS, p);
        TEST_ASSERT_EQUAL_INT(LOC_ARB_LNS, loc_arbiter_pick(&a, p, loc_arbiter_rx_fix(&a, p)));
    }
}

static void test_a_silent_receiver_with_a_fix_refuses_the_phone_for_six_seconds(void)
{
    loc_arbiter_receiver(&a, true, 1000U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_GPS, loc_arbiter_pick(&a, 1000U, loc_arbiter_rx_fix(&a, 1000U)));

    /* past the block of the position, the fix alone refuses the phone */
    loc_arbiter_feed(&a, LOC_ARB_LNS, 3000U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, 3000U, loc_arbiter_rx_fix(&a, 3000U)));

    uint32_t edge = 1000U + 6000U;     /* six epochs, written out: not the constant */

    loc_arbiter_feed(&a, LOC_ARB_LNS, edge);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, edge, loc_arbiter_rx_fix(&a, edge)));

    /* a moment later the word of the receiver has run out */
    loc_arbiter_feed(&a, LOC_ARB_LNS, edge + 1U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_LNS, loc_arbiter_pick(&a, edge + 1U, loc_arbiter_rx_fix(&a, edge + 1U)));
}

static void test_losing_the_fix_lets_the_phone_in_after_the_block(void)
{
    loc_arbiter_receiver(&a, true, 1000U);
    (void)loc_arbiter_pick(&a, 1000U, loc_arbiter_rx_fix(&a, 1000U));

    /* the fix goes: the pin drops at once, the last position blocks 1.5 s */
    loc_arbiter_receiver(&a, false, 2000U);
    loc_arbiter_feed(&a, LOC_ARB_LNS, 2100U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, 2100U, loc_arbiter_rx_fix(&a, 2100U)));

    uint32_t open = 1000U + LOC_ARB_GPS_BLOCK_MS;

    loc_arbiter_feed(&a, LOC_ARB_LNS, open);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_LNS, loc_arbiter_pick(&a, open, loc_arbiter_rx_fix(&a, open)));
}

static void test_the_last_update_age_is_the_youngest_source(void)
{
    /* `Locator::getLastUpdateAge()`: the minimum over the three sources */
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, loc_arbiter_last_age(&a, 1000U));

    loc_arbiter_receiver(&a, true, 1000U);
    TEST_ASSERT_EQUAL_UINT32(4000U, loc_arbiter_last_age(&a, 5000U));

    /* an epoch without a fix gives no position, and no younger age */
    loc_arbiter_receiver(&a, false, 4000U);
    TEST_ASSERT_EQUAL_UINT32(4000U, loc_arbiter_last_age(&a, 5000U));

    /* the phone counts when it arrives, taken or not */
    loc_arbiter_feed(&a, LOC_ARB_LNS, 4500U);
    TEST_ASSERT_EQUAL_UINT32(500U, loc_arbiter_last_age(&a, 5000U));

    loc_arbiter_feed(&a, LOC_ARB_SIM, 4900U);
    TEST_ASSERT_EQUAL_UINT32(100U, loc_arbiter_last_age(&a, 5000U));
}

/** One phone position at @p t, fed and picked with the receiver searching */
static bool phone_taken(uint32_t t)
{
    loc_arbiter_feed(&a, LOC_ARB_LNS, t);

    return loc_arbiter_pick(&a, t, false) == LOC_ARB_LNS;
}

static void test_the_fifth_phone_position_in_a_row_aids_the_receiver_once(void)
{
    for (uint32_t n = 1U; n <= 12U; n++) {
        uint32_t t = n * 1000U;

        TEST_ASSERT_TRUE(phone_taken(t));
        /* five written out, not the constant: `5 == ++m_nb_nrf_pos` (Locator.cpp:215) */
        TEST_ASSERT_EQUAL_INT_MESSAGE((n == 5U) ? 1 : 0, loc_arbiter_aid_due(&a) ? 1 : 0,
                                      "phone position of the run");
        /* and said once: the next pick, of nothing, no longer says it */
        TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, t + 500U, false));
        TEST_ASSERT_FALSE(loc_arbiter_aid_due(&a));
    }
}

static void test_a_receiver_position_starts_the_run_again(void)
{
    uint32_t t = 1000U;

    for (int i = 0; i < 3; i++, t += 1000U) {
        TEST_ASSERT_TRUE(phone_taken(t));
    }
    /* a fix: the receiver's position is taken, and the run is over (Locator.cpp:234) */
    loc_arbiter_receiver(&a, true, t);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_GPS, loc_arbiter_pick(&a, t, true));
    TEST_ASSERT_FALSE(loc_arbiter_aid_due(&a));

    /* the fix lost and its block over, the phone needs five again */
    t += 10000U;
    for (uint32_t n = 1U; n <= 5U; n++, t += 1000U) {
        TEST_ASSERT_TRUE(phone_taken(t));
        TEST_ASSERT_EQUAL_INT_MESSAGE((n == 5U) ? 1 : 0, loc_arbiter_aid_due(&a) ? 1 : 0,
                                      "phone position after the fix");
    }
}

static void test_the_pc_or_a_pick_of_nothing_leaves_the_run_as_it_is(void)
{
    uint32_t t = 1000U;

    for (int i = 0; i < 4; i++, t += 1000U) {
        TEST_ASSERT_TRUE(phone_taken(t));
    }
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, t, false));
    TEST_ASSERT_FALSE(loc_arbiter_aid_due(&a));

    /* a frame of the PC, and its two seconds of floor */
    loc_arbiter_feed(&a, LOC_ARB_SIM, t);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_SIM, loc_arbiter_pick(&a, t, false));
    TEST_ASSERT_FALSE(loc_arbiter_aid_due(&a));

    /* the next phone position is still the fifth */
    t += 5000U;
    TEST_ASSERT_TRUE(phone_taken(t));
    TEST_ASSERT_TRUE(loc_arbiter_aid_due(&a));
}

static void test_a_refused_phone_position_does_not_count(void)
{
    uint32_t t = 1000U;

    for (int i = 0; i < 4; i++, t += 1000U) {
        TEST_ASSERT_TRUE(phone_taken(t));
    }
    /* the receiver has its fix: the phone is refused, and not counted */
    loc_arbiter_feed(&a, LOC_ARB_LNS, t);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(&a, t, true));
    TEST_ASSERT_FALSE(loc_arbiter_aid_due(&a));

    t += 1000U;
    TEST_ASSERT_TRUE(phone_taken(t));
    TEST_ASSERT_TRUE(loc_arbiter_aid_due(&a));
}

static void test_a_receiver_back_from_a_silence_is_aided_again(void)
{
    uint32_t aids = 0U;
    uint32_t t = 1000U;

    /* it answered once, then slept: the trainer, with the phone sending */
    loc_arbiter_receiver(&a, false, 500U);
    for (int i = 0; i < 12; i++, t += 1000U) {
        TEST_ASSERT_TRUE(phone_taken(t));
        aids += loc_arbiter_aid_due(&a) ? 1U : 0U;
    }
    TEST_ASSERT_EQUAL_UINT32(1U, aids);     /* that one found it asleep */

    /* out on the road: it wakes, and the fifth phone position aids it again */
    t += LOC_ARB_RX_BACK_MS;
    loc_arbiter_receiver(&a, false, t);
    for (uint32_t n = 1U; n <= 6U; n++) {
        t += 1000U;
        loc_arbiter_receiver(&a, false, t);
        TEST_ASSERT_TRUE(phone_taken(t));
        TEST_ASSERT_EQUAL_INT_MESSAGE((n == 5U) ? 1 : 0, loc_arbiter_aid_due(&a) ? 1 : 0,
                                      "phone position after the receiver came back");
    }
}

static void test_a_receiver_that_answers_without_a_fix_keeps_the_run(void)
{
    uint32_t aids = 0U;

    /* an epoch a second, none with a fix: the run is the legacy's, one aid */
    for (uint32_t n = 1U; n <= 30U; n++) {
        loc_arbiter_receiver(&a, false, n * 1000U);
        TEST_ASSERT_TRUE(phone_taken((n * 1000U) + 100U));
        aids += loc_arbiter_aid_due(&a) ? 1U : 0U;
    }
    TEST_ASSERT_EQUAL_UINT32(1U, aids);
}

static void test_the_run_stops_counting_where_the_legacy_would_wrap(void)
{
    uint32_t aids = 0U;
    uint32_t taken = 0U;

    /* 70 000 phone positions in a row, past the 65 536 of a uint16_t */
    for (uint32_t n = 1U; n <= 70000U; n++) {
        if (phone_taken(n * 1000U)) {
            taken++;
        }
        if (loc_arbiter_aid_due(&a)) {
            aids++;
        }
    }
    TEST_ASSERT_EQUAL_UINT32(70000U, taken);
    TEST_ASSERT_EQUAL_UINT32(1U, aids);
}

static void test_nothing_blows_up_without_an_arbiter(void)
{
    TEST_ASSERT_FALSE(loc_arbiter_aid_due(NULL));
    loc_arbiter_init(NULL);
    loc_arbiter_feed(NULL, LOC_ARB_GPS, 0U);
    loc_arbiter_feed(&a, LOC_ARB_NONE, 0U);
    loc_arbiter_feed(&a, (enum loc_arb_src)99, 0U);
    TEST_ASSERT_EQUAL_INT(LOC_ARB_NONE, loc_arbiter_pick(NULL, 0U, false));
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, loc_arbiter_age(NULL, LOC_ARB_GPS, 0U));
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, loc_arbiter_age(&a, (enum loc_arb_src)99, 0U));
    loc_arbiter_receiver(NULL, true, 0U);
    TEST_ASSERT_FALSE(loc_arbiter_rx_fix(NULL, 0U));
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, loc_arbiter_last_age(NULL, 0U));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_with_nothing_arriving_there_is_no_source);
    RUN_TEST(test_the_receiver_alone_is_taken);
    RUN_TEST(test_a_sample_is_offered_only_once);
    RUN_TEST(test_the_simulated_ride_wins_over_the_receiver);
    RUN_TEST(test_between_two_frames_of_a_simulation_nothing_slips_in);
    RUN_TEST(test_the_receiver_comes_back_when_the_simulation_stops);
    RUN_TEST(test_the_phone_is_refused_while_the_receiver_has_a_fix);
    RUN_TEST(test_the_phone_is_taken_when_the_receiver_has_no_fix);
    RUN_TEST(test_a_recent_receiver_blocks_the_phone_even_with_no_fix);
    RUN_TEST(test_the_whole_order_with_all_three_talking);
    RUN_TEST(test_a_simulated_ride_at_one_hertz_never_lets_go);
    RUN_TEST(test_the_age_of_each_source);
    RUN_TEST(test_the_clock_wrapping_does_not_unblock_a_source);
    RUN_TEST(test_an_epoch_without_a_fix_is_not_a_position);
    RUN_TEST(test_an_epoch_with_a_fix_is_a_position);
    RUN_TEST(test_a_receiver_searching_lets_the_phone_in_every_second);
    RUN_TEST(test_a_silent_receiver_with_a_fix_refuses_the_phone_for_six_seconds);
    RUN_TEST(test_losing_the_fix_lets_the_phone_in_after_the_block);
    RUN_TEST(test_the_last_update_age_is_the_youngest_source);
    RUN_TEST(test_the_fifth_phone_position_in_a_row_aids_the_receiver_once);
    RUN_TEST(test_a_receiver_position_starts_the_run_again);
    RUN_TEST(test_the_pc_or_a_pick_of_nothing_leaves_the_run_as_it_is);
    RUN_TEST(test_a_refused_phone_position_does_not_count);
    RUN_TEST(test_a_receiver_back_from_a_silence_is_aided_again);
    RUN_TEST(test_a_receiver_that_answers_without_a_fix_keeps_the_run);
    RUN_TEST(test_the_run_stops_counting_where_the_legacy_would_wrap);
    RUN_TEST(test_nothing_blows_up_without_an_arbiter);

    return UNITY_END();
}
