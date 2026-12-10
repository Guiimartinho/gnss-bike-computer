/**
 * @file test_segment_record.c
 * @brief The rider's effort on a segment, point by point (model/segment_record.h)
 *
 * The pairs are the ones the legacy computes each epoch
 * (`legacy/source/routes/Segment.cpp:418-419`): the reference time at the
 * rider's position and the rider's time since the start. The record gives
 * each point of the reference the rider's time from them.
 */
#include <math.h>

#include "unity.h"
#include "model/segment_record.h"

#define REF_ROOM    16U

static point_t ref_storage[REF_ROOM];
static liste_points_t ref;
static float times[REF_ROOM];
static struct seg_record rec;

/** A straight reference with these reference times, a point every 100 m */
static void reference(const float *rtime, uint16_t n)
{
    liste_init_static(&ref, ref_storage, REF_ROOM);
    for (uint16_t i = 0U; i < n; i++) {
        liste_add_back(&ref, 45.0f + ((float)i * 0.0009f), 5.0f, 300.0f, rtime[i]);
    }
}

static void assert_times(const float *expected, uint16_t n)
{
    for (uint16_t i = 0U; i < n; i++) {
        TEST_ASSERT_FLOAT_WITHIN(0.01f, expected[i], times[i]);
    }
}

void setUp(void)
{
    static const float five[] = {0.0f, 10.0f, 20.0f, 30.0f, 40.0f};

    for (uint16_t i = 0U; i < REF_ROOM; i++) {
        times[i] = -1.0f;
    }
    reference(five, 5U);
    seg_record_start(&rec, times, REF_ROOM);
}

void tearDown(void)
{
}

static void test_at_the_pace_of_the_reference_the_record_is_the_reference(void)
{
    static const float expected[] = {0.0f, 10.0f, 20.0f, 30.0f, 40.0f};

    for (float s = 1.0f; s <= 39.0f; s += 1.0f) {
        seg_record_step(&rec, &ref, s, s);
    }
    TEST_ASSERT_TRUE(seg_record_finish(&rec, &ref, 40.0f));
    assert_times(expected, 5U);
}

static void test_twice_as_fast_halves_every_time(void)
{
    static const float expected[] = {0.0f, 5.0f, 10.0f, 15.0f, 20.0f};

    for (float s = 1.0f; s <= 19.0f; s += 1.0f) {
        seg_record_step(&rec, &ref, 2.0f * s, s);
    }
    TEST_ASSERT_TRUE(seg_record_finish(&rec, &ref, 20.0f));
    assert_times(expected, 5U);
}

static void test_points_between_two_pairs_share_the_time_between_them(void)
{
    static const float dense[] = {0.0f, 1.0f, 2.0f, 3.0f, 4.0f, 5.0f, 6.0f, 7.0f, 8.0f};
    static const float expected[] = {0.0f, 2.0f, 4.0f, 6.0f, 8.0f, 10.0f, 12.0f, 14.0f, 16.0f};

    reference(dense, 9U);
    seg_record_start(&rec, times, REF_ROOM);
    /* one epoch covers the seven points in the middle, as a fast rider does */
    seg_record_step(&rec, &ref, 8.0f, 16.0f);
    TEST_ASSERT_EQUAL_UINT16(8U, rec.next);
    TEST_ASSERT_TRUE(seg_record_finish(&rec, &ref, 16.0f));
    assert_times(expected, 9U);
}

static void test_a_step_back_of_the_gps_is_left_out(void)
{
    seg_record_step(&rec, &ref, 10.0f, 10.0f);
    seg_record_step(&rec, &ref, 8.0f, 11.0f);   /* the reference goes back */
    seg_record_step(&rec, &ref, 25.0f, 9.0f);   /* the rider's clock goes back */
    seg_record_step(&rec, &ref, 30.0f, 20.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 10.0f, times[1]);
    /* 20 s of reference lies halfway between the pairs (10, 10) and (30, 20) */
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 15.0f, times[2]);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 20.0f, times[3]);
}

static void test_the_points_no_pair_reached_lead_to_the_finish(void)
{
    static const float expected[] = {0.0f, 10.0f, 16.667f, 23.333f, 30.0f};

    seg_record_step(&rec, &ref, 10.0f, 10.0f);
    TEST_ASSERT_TRUE(seg_record_finish(&rec, &ref, 30.0f));
    assert_times(expected, 5U);
}

static void test_a_finish_before_the_last_pair_keeps_the_times_in_order(void)
{
    static const float expected[] = {0.0f, 10.0f, 20.0f, 25.0f, 25.0f};

    seg_record_step(&rec, &ref, 10.0f, 10.0f);
    seg_record_step(&rec, &ref, 20.0f, 20.0f);
    seg_record_step(&rec, &ref, 30.0f, 30.0f);
    TEST_ASSERT_TRUE(seg_record_finish(&rec, &ref, 25.0f));
    assert_times(expected, 5U);
}

static void test_the_last_point_waits_for_the_finish(void)
{
    /* the rider stands past the end of the reference before the legacy sees the finish */
    seg_record_step(&rec, &ref, 45.0f, 30.0f);
    TEST_ASSERT_EQUAL_UINT16(4U, rec.next);
    TEST_ASSERT_EQUAL_FLOAT(-1.0f, times[4]);
    TEST_ASSERT_TRUE(seg_record_finish(&rec, &ref, 31.0f));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 31.0f, times[4]);
}

static void test_what_is_not_a_number_changes_nothing(void)
{
    seg_record_step(&rec, &ref, NAN, 5.0f);
    seg_record_step(&rec, &ref, 15.0f, NAN);
    seg_record_step(&rec, &ref, INFINITY, 5.0f);
    seg_record_step(&rec, &ref, 15.0f, INFINITY);
    TEST_ASSERT_EQUAL_UINT16(1U, rec.next);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, rec.ref_last);
    TEST_ASSERT_FALSE(seg_record_finish(&rec, &ref, NAN));
    TEST_ASSERT_FALSE(seg_record_finish(&rec, &ref, INFINITY));
    TEST_ASSERT_FALSE(seg_record_finish(&rec, &ref, 0.0f));
    TEST_ASSERT_FALSE(seg_record_finish(&rec, &ref, -3.0f));
}

static void test_a_record_keeps_to_its_room(void)
{
    float small[4] = {-1.0f, -1.0f, -1.0f, -7.0f};

    seg_record_start(&rec, small, 3U);
    seg_record_step(&rec, &ref, 40.0f, 40.0f);
    TEST_ASSERT_TRUE(seg_record_finish(&rec, &ref, 20.0f));
    /* the reference has five points, the record room for three */
    TEST_ASSERT_EQUAL_FLOAT(-7.0f, small[3]);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 20.0f, small[2]);
}

static void test_without_room_there_is_no_record(void)
{
    /* no record to start, and nothing to break */
    seg_record_start(NULL, times, 5U);
    seg_record_start(&rec, NULL, 5U);
    seg_record_step(&rec, &ref, 10.0f, 10.0f);
    TEST_ASSERT_FALSE(seg_record_finish(&rec, &ref, 30.0f));

    liste_points_t one;
    point_t one_storage[1];

    liste_init_static(&one, one_storage, 1U);
    liste_add_back(&one, 45.0f, 5.0f, 300.0f, 0.0f);
    seg_record_start(&rec, times, REF_ROOM);
    TEST_ASSERT_FALSE(seg_record_finish(&rec, &one, 30.0f));
}

static void test_only_a_faster_ride_is_worth_keeping(void)
{
    TEST_ASSERT_TRUE(seg_record_worth_keeping(99.9f, 100.0f));
    TEST_ASSERT_FALSE(seg_record_worth_keeping(100.0f, 100.0f));
    TEST_ASSERT_FALSE(seg_record_worth_keeping(130.0f, 100.0f));
}

static void test_a_ride_at_less_than_half_the_reference_is_a_jump_of_the_gps(void)
{
    TEST_ASSERT_TRUE(seg_record_worth_keeping(50.0f, 100.0f));
    TEST_ASSERT_FALSE(seg_record_worth_keeping(49.9f, 100.0f));
}

static void test_a_time_that_is_not_a_number_is_never_kept(void)
{
    TEST_ASSERT_FALSE(seg_record_worth_keeping(0.0f, 100.0f));
    TEST_ASSERT_FALSE(seg_record_worth_keeping(-10.0f, 100.0f));
    TEST_ASSERT_FALSE(seg_record_worth_keeping(NAN, 100.0f));
    TEST_ASSERT_FALSE(seg_record_worth_keeping(60.0f, NAN));
    TEST_ASSERT_FALSE(seg_record_worth_keeping(60.0f, INFINITY));
}

static void test_a_reference_that_goes_back_at_the_end_sends_the_rest_to_the_finish(void)
{
    /* a file whose last time is below the ones before it */
    static const float odd[] = {0.0f, 10.0f, 20.0f, 30.0f, 5.0f};
    static const float expected[] = {0.0f, 10.0f, 20.0f, 32.0f, 32.0f};

    reference(odd, 5U);
    seg_record_start(&rec, times, REF_ROOM);
    for (float s = 1.0f; s <= 25.0f; s += 1.0f) {
        seg_record_step(&rec, &ref, s, s);
    }
    TEST_ASSERT_TRUE(seg_record_finish(&rec, &ref, 32.0f));
    /* the point no pair reached goes to the finish, not back to the last pair */
    assert_times(expected, 5U);
}

static void test_a_reference_out_of_order_keeps_the_times_between_the_last_pair_and_the_finish(void)
{
    /* a point behind the last pair: at the last pair, and the one before it too */
    static const float behind[] = {0.0f, 10.0f, 20.0f, 30.0f, 15.0f, 40.0f};
    static const float at_pair[] = {0.0f, 10.0f, 20.0f, 25.0f, 25.0f, 40.0f};
    /* a point past the last one: at the finish */
    static const float past[] = {0.0f, 10.0f, 20.0f, 50.0f, 40.0f};
    static const float at_end[] = {0.0f, 10.0f, 20.0f, 40.0f, 40.0f};

    reference(behind, 6U);
    seg_record_start(&rec, times, REF_ROOM);
    for (float s = 1.0f; s <= 25.0f; s += 1.0f) {
        seg_record_step(&rec, &ref, s, s);
    }
    TEST_ASSERT_TRUE(seg_record_finish(&rec, &ref, 40.0f));
    assert_times(at_pair, 6U);

    reference(past, 5U);
    seg_record_start(&rec, times, REF_ROOM);
    for (float s = 1.0f; s <= 25.0f; s += 1.0f) {
        seg_record_step(&rec, &ref, s, s);
    }
    TEST_ASSERT_TRUE(seg_record_finish(&rec, &ref, 40.0f));
    assert_times(at_end, 5U);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_at_the_pace_of_the_reference_the_record_is_the_reference);
    RUN_TEST(test_twice_as_fast_halves_every_time);
    RUN_TEST(test_points_between_two_pairs_share_the_time_between_them);
    RUN_TEST(test_a_step_back_of_the_gps_is_left_out);
    RUN_TEST(test_the_points_no_pair_reached_lead_to_the_finish);
    RUN_TEST(test_a_finish_before_the_last_pair_keeps_the_times_in_order);
    RUN_TEST(test_the_last_point_waits_for_the_finish);
    RUN_TEST(test_what_is_not_a_number_changes_nothing);
    RUN_TEST(test_a_record_keeps_to_its_room);
    RUN_TEST(test_without_room_there_is_no_record);
    RUN_TEST(test_only_a_faster_ride_is_worth_keeping);
    RUN_TEST(test_a_ride_at_less_than_half_the_reference_is_a_jump_of_the_gps);
    RUN_TEST(test_a_time_that_is_not_a_number_is_never_kept);
    RUN_TEST(test_a_reference_that_goes_back_at_the_end_sends_the_rest_to_the_finish);
    RUN_TEST(test_a_reference_out_of_order_keeps_the_times_between_the_last_pair_and_the_finish);

    return UNITY_END();
}
