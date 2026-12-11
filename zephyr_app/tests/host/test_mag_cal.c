/**
 * @file test_mag_cal.c
 * @brief The field of the device itself, measured by turning it around
 *        (src/model/mag_cal.c)
 *
 * The legacy is the oracle for the rule (`legacy/source/sensors/fxos.cpp:245-341`):
 * the middle of the smallest and the largest reading of each axis, a run
 * that ends at the 61st reading, and a sweep of more than 100 counts of
 * 0.1 uT on every axis. The cases where this port parts from it on purpose
 * (the start at zero, the offsets of a run that fails) have a case each.
 */

#include <math.h>
#include <stdint.h>
#include <string.h>

#include "unity.h"

#include "model/mag_cal.h"

static struct mag_cal c;
static int16_t offset[3];
static int16_t span[3];

void setUp(void)
{
    (void)memset(&c, 0, sizeof(c));
    (void)memset(offset, 0x55, sizeof(offset));
    (void)memset(span, 0x55, sizeof(span));
}

void tearDown(void)
{
}

static enum mag_cal_state feed(float x, float y, float z)
{
    const float m[3] = {x, y, z};

    return mag_cal_step(&c, m, offset, span);
}

/**
 * Six readings at the ends of each axis around a centre, then the centre
 * until the reading before the last; returns the state after @p total
 * readings.
 */
static enum mag_cal_state sweep(float cx, float cy, float cz, float rx, float ry, float rz,
                                unsigned int total)
{
    enum mag_cal_state s = MAG_CAL_IDLE;
    const float ends[6][3] = {
        {cx + rx, cy, cz}, {cx - rx, cy, cz}, {cx, cy + ry, cz},
        {cx, cy - ry, cz}, {cx, cy, cz + rz}, {cx, cy, cz - rz},
    };

    for (unsigned int i = 0U; i < total; i++) {
        if (i < 6U) {
            s = feed(ends[i][0], ends[i][1], ends[i][2]);
        } else {
            s = feed(cx, cy, cz);
        }
    }

    return s;
}

void test_a_full_turn_passes_and_finds_the_middle(void)
{
    mag_cal_start(&c, NULL);

    TEST_ASSERT_EQUAL(MAG_CAL_PASSED, sweep(0.05f, -0.02f, 0.10f, 0.2f, 0.2f, 0.2f, 61U));

    TEST_ASSERT_EQUAL_INT16(50, offset[0]);
    TEST_ASSERT_EQUAL_INT16(-20, offset[1]);
    TEST_ASSERT_EQUAL_INT16(100, offset[2]);
    TEST_ASSERT_EQUAL_INT16(400, span[0]);
    TEST_ASSERT_EQUAL_INT16(400, span[1]);
    TEST_ASSERT_EQUAL_INT16(400, span[2]);
}

void test_the_run_ends_at_the_sixty_first_reading(void)
{
    mag_cal_start(&c, NULL);

    /* the legacy tests `step > 60` after counting the reading (fxos.cpp:277-279) */
    TEST_ASSERT_EQUAL(MAG_CAL_RUNNING, sweep(0.0f, 0.0f, 0.0f, 0.2f, 0.2f, 0.2f, MAG_CAL_LIMIT));
    TEST_ASSERT_EQUAL(MAG_CAL_PASSED, feed(0.0f, 0.0f, 0.0f));
    TEST_ASSERT_EQUAL(MAG_CAL_IDLE, feed(0.0f, 0.0f, 0.0f));   /* over: the next reading is not taken */
}

void test_an_axis_that_did_not_sweep_fails(void)
{
    mag_cal_start(&c, NULL);

    /* turned flat on the table: Z never moves */
    TEST_ASSERT_EQUAL(MAG_CAL_FAILED, sweep(0.0f, 0.0f, 0.4f, 0.25f, 0.25f, 0.0f, 61U));
    TEST_ASSERT_EQUAL_INT16(500, span[0]);
    TEST_ASSERT_EQUAL_INT16(500, span[1]);
    TEST_ASSERT_EQUAL_INT16(0, span[2]);
}

void test_ten_microtesla_is_not_enough_and_a_bit_more_is(void)
{
    /* the legacy wants max > min + 100 counts (fxos.cpp:280): exactly 100 fails */
    mag_cal_start(&c, NULL);
    TEST_ASSERT_EQUAL(MAG_CAL_FAILED, sweep(0.0f, 0.0f, 0.0f, 0.05f, 0.05f, 0.05f, 61U));
    TEST_ASSERT_EQUAL_INT16(100, span[0]);

    mag_cal_start(&c, NULL);
    TEST_ASSERT_EQUAL(MAG_CAL_PASSED, sweep(0.0f, 0.0f, 0.0f, 0.0506f, 0.0506f, 0.0506f, 61U));
    TEST_ASSERT_EQUAL_INT16(101, span[0]);
}

void test_the_last_reading_before_the_request_counts(void)
{
    const float last[3] = {0.6f, 0.0f, 0.0f};

    /* as the legacy seeds the run with the last reading (fxos.cpp:330-336) */
    mag_cal_start(&c, last);
    TEST_ASSERT_EQUAL(MAG_CAL_PASSED, sweep(0.0f, 0.0f, 0.0f, 0.2f, 0.2f, 0.2f, 61U));
    TEST_ASSERT_EQUAL_INT16(800, span[0]);      /* -0.2 to 0.6 */
    TEST_ASSERT_EQUAL_INT16(200, offset[0]);
}

void test_the_legacy_start_at_zero_is_not_kept(void)
{
    /*
     * X stays between 0.3 and 0.5 gauss, Z between -0.5 and -0.3. Started
     * at zero, as the legacy is at boot, X would get an offset of 0.25 and
     * a sweep of 0.5, and Z -0.25 and 0.5; their middles are 0.4 and -0.4,
     * and their sweeps 0.2.
     */
    mag_cal_start(&c, NULL);
    TEST_ASSERT_EQUAL(MAG_CAL_PASSED, sweep(0.4f, 0.0f, -0.4f, 0.1f, 0.2f, 0.1f, 61U));
    TEST_ASSERT_EQUAL_INT16(400, offset[0]);
    TEST_ASSERT_EQUAL_INT16(200, span[0]);
    TEST_ASSERT_EQUAL_INT16(-400, offset[2]);
    TEST_ASSERT_EQUAL_INT16(200, span[2]);
}

void test_a_reading_that_is_not_a_number_counts_for_nothing(void)
{
    mag_cal_start(&c, NULL);
    (void)sweep(0.0f, 0.0f, 0.0f, 0.2f, 0.2f, 0.2f, MAG_CAL_LIMIT);

    TEST_ASSERT_EQUAL(MAG_CAL_RUNNING, feed(NAN, 0.0f, 0.0f));
    TEST_ASSERT_EQUAL(MAG_CAL_RUNNING, feed(0.0f, INFINITY, 0.0f));
    TEST_ASSERT_EQUAL(MAG_CAL_PASSED, feed(0.0f, 0.0f, 0.0f));
    TEST_ASSERT_EQUAL_INT16(400, span[1]);      /* the infinity left no trace */
}

void test_a_bad_seed_waits_for_the_first_reading(void)
{
    const float last[3] = {0.0f, NAN, 0.0f};

    mag_cal_start(&c, last);
    TEST_ASSERT_FALSE(c.seeded);
    TEST_ASSERT_EQUAL(MAG_CAL_PASSED, sweep(0.1f, 0.1f, 0.1f, 0.2f, 0.2f, 0.2f, 61U));
    TEST_ASSERT_EQUAL_INT16(100, offset[1]);
}

void test_without_a_run_nothing_is_taken(void)
{
    TEST_ASSERT_EQUAL(MAG_CAL_IDLE, feed(0.3f, 0.3f, 0.3f));
    TEST_ASSERT_EQUAL_INT16(0x5555, offset[0]);     /* untouched */
    TEST_ASSERT_EQUAL_INT16(0x5555, span[0]);
}

void test_starting_again_forgets_the_last_run(void)
{
    mag_cal_start(&c, NULL);
    (void)feed(0.9f, 0.9f, 0.9f);
    (void)feed(-0.9f, -0.9f, -0.9f);

    mag_cal_start(&c, NULL);
    TEST_ASSERT_EQUAL(MAG_CAL_FAILED, sweep(0.0f, 0.0f, 0.0f, 0.02f, 0.02f, 0.02f, 61U));
    TEST_ASSERT_EQUAL_INT16(40, span[0]);
}

void test_counts_round_to_the_nearest_and_stay_in_an_int16(void)
{
    TEST_ASSERT_EQUAL_INT16(0, mag_cal_counts(0.0004f));
    TEST_ASSERT_EQUAL_INT16(1, mag_cal_counts(0.0005f));
    TEST_ASSERT_EQUAL_INT16(-1, mag_cal_counts(-0.0005f));
    TEST_ASSERT_EQUAL_INT16(0, mag_cal_counts(-0.0004f));
    TEST_ASSERT_EQUAL_INT16(1234, mag_cal_counts(1.234f));
    TEST_ASSERT_EQUAL_INT16(INT16_MAX, mag_cal_counts(40.0f));
    TEST_ASSERT_EQUAL_INT16(INT16_MIN, mag_cal_counts(-40.0f));
    TEST_ASSERT_EQUAL_INT16(INT16_MAX, mag_cal_counts(INFINITY));
    TEST_ASSERT_EQUAL_INT16(INT16_MIN, mag_cal_counts(-INFINITY));
    TEST_ASSERT_EQUAL_INT16(0, mag_cal_counts(NAN));
}

void test_the_offsets_come_off_every_axis(void)
{
    const int16_t off[3] = {50, -20, 100};
    const float in[3] = {0.25f, 0.0f, -0.1f};
    float out[3];

    mag_cal_apply(off, in, out);

    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.20f, out[0]);
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.02f, out[1]);
    /* Z too: the legacy left it (fxos.cpp:778), the tilt-compensated heading uses it */
    TEST_ASSERT_FLOAT_WITHIN(1e-6f, -0.20f, out[2]);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_a_full_turn_passes_and_finds_the_middle);
    RUN_TEST(test_the_run_ends_at_the_sixty_first_reading);
    RUN_TEST(test_an_axis_that_did_not_sweep_fails);
    RUN_TEST(test_ten_microtesla_is_not_enough_and_a_bit_more_is);
    RUN_TEST(test_the_last_reading_before_the_request_counts);
    RUN_TEST(test_the_legacy_start_at_zero_is_not_kept);
    RUN_TEST(test_a_reading_that_is_not_a_number_counts_for_nothing);
    RUN_TEST(test_a_bad_seed_waits_for_the_first_reading);
    RUN_TEST(test_without_a_run_nothing_is_taken);
    RUN_TEST(test_starting_again_forgets_the_last_run);
    RUN_TEST(test_counts_round_to_the_nearest_and_stay_in_an_int16);
    RUN_TEST(test_the_offsets_come_off_every_axis);
    return UNITY_END();
}
