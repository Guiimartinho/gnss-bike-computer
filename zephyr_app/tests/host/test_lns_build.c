/**
 * @file test_lns_build.c
 * @brief Where the device says it is, for a phone (src/model/lns_build.c)
 *
 * The bytes are checked twice: against values worked out apart from this
 * code, from the field table of the GATT Specification Supplement, and
 * against the port's own reader of the same characteristic
 * (`model/lns_parse.c`). A width or an order wrong here would have to be
 * wrong the same way there to pass both.
 *
 * The rules that matter besides the bytes: a flag only with its feature
 * bit (LNS 1.0, 3.2.1.1 and 3.3.1.1), one notification of at most 20 bytes,
 * only the receiver's epochs, and a late or missing epoch never reported as
 * a position.
 *
 * No phone has been on a bench here.
 */

#include <stdint.h>
#include <string.h>

#include "unity.h"

#include "model/lns_build.h"
#include "model/lns_parse.h"

static struct app_gnss_fix fix;
static struct lns_location loc;
static struct lns_location back;
static struct lns_quality q;
static uint8_t buf[32];
static uint16_t n;

void setUp(void)
{
    (void)memset(&fix, 0, sizeof(fix));
    fix.uptime_ms = 1000U;
    fix.fix = true;
    fix.nsat = 9U;
    fix.lat_e7 = -235505199;        /* Sao Paulo */
    fix.lon_e7 = -466333094;
    fix.alt_mm = 760123;
    fix.speed_mms = 8333U;
    fix.course_mdeg = 123456U;
    fix.hdop_milli = 1230U;
    (void)memset(&loc, 0, sizeof(loc));
    (void)memset(&back, 0, sizeof(back));
    (void)memset(&q, 0, sizeof(q));
    (void)memset(buf, 0xAA, sizeof(buf));
    n = 0U;
}

void tearDown(void)
{
}

static uint16_t build_fix(void)
{
    lns_location_of_fix(&fix, &loc);

    return lns_build_location(&loc, buf, sizeof(buf));
}

static uint16_t build_quality(uint32_t now_ms)
{
    lns_quality_of_fix(&fix, now_ms, &q);

    return lns_build_quality(&q, buf, sizeof(buf));
}

static uint16_t flags_of(void)
{
    return (uint16_t)((uint16_t)buf[0] | ((uint16_t)buf[1] << 8));
}

void test_the_features_are_the_fields_the_device_sends(void)
{
    /* bits 0, 2, 3, 4, 10, 15 and 20 of the supplement's LN Feature */
    TEST_ASSERT_EQUAL_HEX32(0x0010841DUL, LNS_FEATURES);
    TEST_ASSERT_EQUAL_HEX32(0UL, LNS_FEATURES & (LNS_FEAT_TOTAL_DISTANCE | LNS_FEAT_ROLLING_TIME |
                                                 LNS_FEAT_UTC_TIME | LNS_FEAT_BEACONS_IN_VIEW |
                                                 LNS_FEAT_VDOP));
    /* bits 21 to 31 are reserved */
    TEST_ASSERT_EQUAL_HEX32(0UL, LNS_FEATURES & ~0x001FFFFFUL);
}

void test_a_fix_goes_out_in_seventeen_bytes(void)
{
    static const uint8_t expected[] = {
        0x9D, 0x00,                 /* speed, location, elevation, heading; position ok */
        0x41, 0x03,                 /* 833 cm/s */
        0xD1, 0x79, 0xF6, 0xF1,     /* -23.5505199 degrees */
        0x5A, 0x52, 0x34, 0xE4,     /* -46.6333094 degrees */
        0xEC, 0x28, 0x01,           /* 760.12 m */
        0x3A, 0x30,                 /* 123.46 degrees */
    };

    n = build_fix();

    TEST_ASSERT_EQUAL_UINT16(LNS_LOCATION_MAX, n);
    TEST_ASSERT_EQUAL_HEX8_ARRAY(expected, buf, sizeof(expected));
    TEST_ASSERT_EQUAL_HEX8(0xAA, buf[sizeof(expected)]);   /* not a byte more */
}

void test_one_notification_carries_it_with_the_default_mtu(void)
{
    /* an ATT MTU of 23 leaves 20 bytes to a notification */
    TEST_ASSERT_TRUE(LNS_LOCATION_MAX <= (23U - 3U));
    TEST_ASSERT_EQUAL_UINT16(LNS_LOCATION_MAX, build_fix());
}

void test_without_a_fix_only_the_status_goes(void)
{
    fix.fix = false;

    n = build_fix();

    TEST_ASSERT_EQUAL_UINT16(2U, n);
    TEST_ASSERT_EQUAL_HEX16(0x0000U, flags_of());       /* no field, status "no position" */
    TEST_ASSERT_EQUAL_HEX8(0xAA, buf[2]);
}

void test_before_the_first_epoch_only_the_status_goes(void)
{
    loc.have_location = true;       /* whatever was there before */
    lns_location_of_fix(NULL, &loc);

    TEST_ASSERT_EQUAL_UINT8(LNS_POS_NONE, loc.status);
    TEST_ASSERT_FALSE(loc.have_location || loc.have_speed || loc.have_elevation ||
                      loc.have_heading);
    TEST_ASSERT_EQUAL_UINT16(2U, lns_build_location(&loc, buf, sizeof(buf)));
    TEST_ASSERT_EQUAL_HEX16(0x0000U, flags_of());
}

void test_a_reader_gets_back_what_the_device_sent(void)
{
    n = build_fix();

    TEST_ASSERT_TRUE(lns_parse_location(buf, n, &back));
    TEST_ASSERT_TRUE(lns_position_is_usable(&back));
    TEST_ASSERT_TRUE(back.have_speed && back.have_location && back.have_elevation &&
                     back.have_heading);
    TEST_ASSERT_EQUAL_INT32(fix.lat_e7, back.lat_e7);
    TEST_ASSERT_EQUAL_INT32(fix.lon_e7, back.lon_e7);
    TEST_ASSERT_EQUAL_INT32(76012, back.elevation_cm);
    TEST_ASSERT_EQUAL_UINT16(833U, back.speed_cms);
    TEST_ASSERT_EQUAL_UINT16(12346U, back.heading_cdeg);
}

void test_without_a_fix_a_reader_does_not_take_it(void)
{
    fix.fix = false;

    n = build_fix();

    TEST_ASSERT_TRUE(lns_parse_location(buf, n, &back));
    TEST_ASSERT_EQUAL_UINT8(LNS_POS_NONE, back.status);
    TEST_ASSERT_FALSE(lns_position_is_usable(&back));
}

void test_below_the_sea_north_and_east(void)
{
    static const uint8_t lat[] = {0x70, 0x85, 0xCF, 0x12};
    static const uint8_t lon[] = {0xE0, 0xC7, 0x24, 0x15};
    static const uint8_t elevation[] = {0xD5, 0x57, 0xFF};

    fix.lat_e7 = 315590000;         /* the shore of the Dead Sea */
    fix.lon_e7 = 354732000;
    fix.alt_mm = -430505;           /* -43050.5 cm, rounded away from zero */

    n = build_fix();

    TEST_ASSERT_EQUAL_HEX8_ARRAY(lat, &buf[4], sizeof(lat));
    TEST_ASSERT_EQUAL_HEX8_ARRAY(lon, &buf[8], sizeof(lon));
    TEST_ASSERT_EQUAL_HEX8_ARRAY(elevation, &buf[12], sizeof(elevation));
    TEST_ASSERT_TRUE(lns_parse_location(buf, n, &back));
    TEST_ASSERT_EQUAL_INT32(-43051, back.elevation_cm);
    TEST_ASSERT_EQUAL_INT32(315590000, back.lat_e7);
    TEST_ASSERT_EQUAL_INT32(354732000, back.lon_e7);
}

void test_speed_is_rounded_and_kept_in_its_field(void)
{
    static const struct {
        uint32_t mms;
        uint16_t cms;
    } cases[] = {
        {4U, 0U}, {5U, 1U}, {655354U, 0xFFFFU}, {655355U, 0xFFFFU}, {UINT32_MAX, 0xFFFFU},
    };

    for (size_t i = 0U; i < (sizeof(cases) / sizeof(cases[0])); i++) {
        fix.speed_mms = cases[i].mms;
        lns_location_of_fix(&fix, &loc);
        TEST_ASSERT_EQUAL_UINT16_MESSAGE(cases[i].cms, loc.speed_cms, "speed");
    }
}

void test_a_full_turn_of_heading_is_zero(void)
{
    static const struct {
        uint32_t mdeg;
        uint16_t cdeg;
    } cases[] = {
        {0U, 0U}, {359994U, 35999U}, {359995U, 0U}, {360000U, 0U}, {360015U, 2U},
        /* no overflow on a course no receiver gives: 4294967295 is 167.295 degrees past 11930 turns */
        {UINT32_MAX, 16730U},
    };

    for (size_t i = 0U; i < (sizeof(cases) / sizeof(cases[0])); i++) {
        fix.course_mdeg = cases[i].mdeg;
        lns_location_of_fix(&fix, &loc);
        TEST_ASSERT_EQUAL_UINT16_MESSAGE(cases[i].cdeg, loc.heading_cdeg, "heading");
    }
}

void test_elevation_stays_inside_a_sint24(void)
{
    static const struct {
        int32_t mm;
        int32_t cm;
    } cases[] = {
        {83886074, 8388607}, {83886075, 8388607}, {INT32_MAX, 8388607},
        {-83886084, -8388608}, {-83886085, -8388608}, {INT32_MIN, -8388608},
        {-4, 0}, {-5, -1}, {4, 0}, {5, 1},
    };

    for (size_t i = 0U; i < (sizeof(cases) / sizeof(cases[0])); i++) {
        fix.alt_mm = cases[i].mm;
        lns_location_of_fix(&fix, &loc);
        TEST_ASSERT_EQUAL_INT32_MESSAGE(cases[i].cm, loc.elevation_cm, "elevation");
    }
}

void test_the_writer_keeps_an_elevation_out_of_range_at_the_edge(void)
{
    static const uint8_t top[] = {0xFF, 0xFF, 0x7F};
    static const uint8_t bottom[] = {0x00, 0x00, 0x80};

    lns_location_of_fix(&fix, &loc);
    loc.elevation_cm = 9000000;
    TEST_ASSERT_EQUAL_UINT16(LNS_LOCATION_MAX, lns_build_location(&loc, buf, sizeof(buf)));
    TEST_ASSERT_EQUAL_HEX8_ARRAY(top, &buf[12], sizeof(top));

    loc.elevation_cm = -9000000;
    TEST_ASSERT_EQUAL_UINT16(LNS_LOCATION_MAX, lns_build_location(&loc, buf, sizeof(buf)));
    TEST_ASSERT_EQUAL_HEX8_ARRAY(bottom, &buf[12], sizeof(bottom));
}

void test_a_buffer_too_small_gets_nothing(void)
{
    lns_location_of_fix(&fix, &loc);
    lns_quality_of_fix(&fix, 1000U, &q);

    TEST_ASSERT_EQUAL_UINT16(0U, lns_build_location(&loc, buf, LNS_LOCATION_MAX - 1U));
    TEST_ASSERT_EQUAL_UINT16(0U, lns_build_location(&loc, NULL, sizeof(buf)));
    TEST_ASSERT_EQUAL_UINT16(0U, lns_build_quality(&q, buf, LNS_QUALITY_MAX - 1U));
    TEST_ASSERT_EQUAL_UINT16(0U, lns_build_quality(&q, NULL, sizeof(buf)));
    TEST_ASSERT_EACH_EQUAL_HEX8(0xAA, buf, sizeof(buf));

    TEST_ASSERT_EQUAL_UINT16(LNS_LOCATION_MAX, lns_build_location(&loc, buf, LNS_LOCATION_MAX));
    TEST_ASSERT_EQUAL_UINT16(LNS_QUALITY_MAX, lns_build_quality(&q, buf, LNS_QUALITY_MAX));
}

void test_only_the_receivers_epochs_go_to_a_client(void)
{
    TEST_ASSERT_TRUE(lns_fix_is_own(&fix));
    fix.fix = false;
    TEST_ASSERT_TRUE(lns_fix_is_own(&fix));     /* no fix is still the receiver's word */

    fix.phone = true;
    TEST_ASSERT_FALSE(lns_fix_is_own(&fix));    /* back to the phone it came from */
    fix.phone = false;
    fix.sim = true;
    TEST_ASSERT_FALSE(lns_fix_is_own(&fix));    /* a PC's $LOC, not a measure */
    TEST_ASSERT_FALSE(lns_fix_is_own(NULL));
}

void test_a_late_epoch_is_not_current(void)
{
    TEST_ASSERT_TRUE(lns_fix_is_current(&fix, 1000U));
    TEST_ASSERT_TRUE(lns_fix_is_current(&fix, 1000U + LNS_FIX_MAX_AGE_MS));
    TEST_ASSERT_FALSE(lns_fix_is_current(&fix, 1001U + LNS_FIX_MAX_AGE_MS));

    /* through the wrap of the uptime, after 49 days */
    fix.uptime_ms = 0xFFFFFF00UL;
    TEST_ASSERT_TRUE(lns_fix_is_current(&fix, 0x00000100UL));

    /* an epoch stamped after now cannot be trusted either */
    fix.uptime_ms = 2000U;
    TEST_ASSERT_FALSE(lns_fix_is_current(&fix, 1000U));

    fix.uptime_ms = 1000U;
    fix.phone = true;
    TEST_ASSERT_FALSE(lns_fix_is_current(&fix, 1000U));
    TEST_ASSERT_FALSE(lns_fix_is_current(NULL, 1000U));
}

void test_position_quality_with_a_fix(void)
{
    /* satellites and HDOP, position ok; 9 satellites; HDOP 1.23 in steps of 0.2 is 6 */
    static const uint8_t expected[] = {0xA1, 0x00, 0x09, 0x06};

    n = build_quality(1500U);

    TEST_ASSERT_EQUAL_UINT16(LNS_QUALITY_MAX, n);
    TEST_ASSERT_EQUAL_HEX8_ARRAY(expected, buf, sizeof(expected));
    TEST_ASSERT_EQUAL_HEX8(0xAA, buf[sizeof(expected)]);
}

void test_position_quality_without_a_fix_has_no_hdop(void)
{
    static const uint8_t expected[] = {0x01, 0x00, 0x02};

    fix.fix = false;
    fix.nsat = 2U;

    n = build_quality(1500U);

    TEST_ASSERT_EQUAL_UINT16(sizeof(expected), n);
    TEST_ASSERT_EQUAL_HEX8_ARRAY(expected, buf, sizeof(expected));
}

void test_position_quality_when_the_receiver_went_quiet(void)
{
    static const uint8_t nothing[] = {0x00, 0x00};

    n = build_quality(1001U + LNS_FIX_MAX_AGE_MS);
    TEST_ASSERT_EQUAL_UINT16(2U, n);
    TEST_ASSERT_EQUAL_HEX8_ARRAY(nothing, buf, sizeof(nothing));

    /* before the first epoch */
    lns_quality_of_fix(NULL, 0U, &q);
    TEST_ASSERT_EQUAL_UINT16(2U, lns_build_quality(&q, buf, sizeof(buf)));
    TEST_ASSERT_EQUAL_HEX8_ARRAY(nothing, buf, sizeof(nothing));

    /* a position from the phone vouches for nothing here */
    fix.phone = true;
    TEST_ASSERT_EQUAL_UINT16(2U, build_quality(1000U));
    TEST_ASSERT_EQUAL_HEX8_ARRAY(nothing, buf, sizeof(nothing));
}

void test_hdop_in_steps_of_two_tenths(void)
{
    static const struct {
        uint32_t milli;
        uint8_t code;
    } cases[] = {
        {100U, 1U}, {299U, 1U}, {300U, 2U}, {1000U, 5U}, {51099U, 255U}, {51100U, 255U},
        {99990U, 255U},
    };

    for (size_t i = 0U; i < (sizeof(cases) / sizeof(cases[0])); i++) {
        fix.hdop_milli = cases[i].milli;
        lns_quality_of_fix(&fix, 1000U, &q);
        TEST_ASSERT_TRUE_MESSAGE(q.have_hdop, "hdop present");
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(cases[i].code, q.hdop_code, "hdop");
    }
}

void test_an_hdop_the_receiver_did_not_give_is_left_out(void)
{
    static const uint8_t expected[] = {0x81, 0x00, 0x09};

    fix.hdop_milli = 0U;

    n = build_quality(1000U);

    TEST_ASSERT_EQUAL_UINT16(sizeof(expected), n);
    TEST_ASSERT_EQUAL_HEX8_ARRAY(expected, buf, sizeof(expected));
}

/** Every flag a value carries has its feature bit in LN Feature */
static void check_flags(uint16_t flags, const uint16_t *flag, const uint32_t *feature, size_t count)
{
    for (size_t i = 0U; i < count; i++) {
        if ((flags & flag[i]) != 0U) {
            TEST_ASSERT_NOT_EQUAL_MESSAGE(0UL, LNS_FEATURES & feature[i], "flag without feature");
        }
    }
    /*
     * Bits 9 to 15 stay 0: in Location and Speed that is a speed in two
     * dimensions, the elevation of the positioning system and the heading
     * of the movement, all true of the receiver; in Position Quality they
     * are reserved.
     */
    TEST_ASSERT_EQUAL_HEX16(0x0000U, flags & 0xFE00U);
}

void test_no_flag_without_its_feature(void)
{
    static const uint16_t loc_flag[] = {
        LNS_F_SPEED, LNS_F_DISTANCE, LNS_F_LOCATION, LNS_F_ELEVATION, LNS_F_HEADING,
        LNS_F_ROLLING_TIME, LNS_F_UTC_TIME, LNS_F_POS_STATUS_MASK,
    };
    static const uint32_t loc_feature[] = {
        LNS_FEAT_SPEED, LNS_FEAT_TOTAL_DISTANCE, LNS_FEAT_LOCATION, LNS_FEAT_ELEVATION,
        LNS_FEAT_HEADING, LNS_FEAT_ROLLING_TIME, LNS_FEAT_UTC_TIME, LNS_FEAT_POSITION_STATUS,
    };
    static const uint16_t q_flag[] = {
        LNS_Q_BEACONS_IN_SOLUTION, LNS_Q_BEACONS_IN_VIEW, LNS_Q_TIME_TO_FIRST_FIX, LNS_Q_EHPE,
        LNS_Q_EVPE, LNS_Q_HDOP, LNS_Q_VDOP, LNS_F_POS_STATUS_MASK,
    };
    static const uint32_t q_feature[] = {
        LNS_FEAT_BEACONS_IN_SOLUTION, LNS_FEAT_BEACONS_IN_VIEW, 1UL << 12, 1UL << 13,
        1UL << 14, LNS_FEAT_HDOP, LNS_FEAT_VDOP, LNS_FEAT_POSITION_STATUS,
    };

    for (int with_fix = 0; with_fix < 2; with_fix++) {
        fix.fix = (with_fix != 0);
        (void)build_fix();
        check_flags(flags_of(), loc_flag, loc_feature, sizeof(loc_flag) / sizeof(loc_flag[0]));
        (void)build_quality(1000U);
        check_flags(flags_of(), q_flag, q_feature, sizeof(q_flag) / sizeof(q_flag[0]));
    }
    (void)build_quality(1001U + LNS_FIX_MAX_AGE_MS);
    check_flags(flags_of(), q_flag, q_feature, sizeof(q_flag) / sizeof(q_flag[0]));
}

void test_the_status_takes_its_two_bits_and_no_more(void)
{
    loc.status = 0xFFU;
    TEST_ASSERT_EQUAL_UINT16(2U, lns_build_location(&loc, buf, sizeof(buf)));
    TEST_ASSERT_EQUAL_HEX16(0x0180U, flags_of());

    q.status = 0xFFU;
    TEST_ASSERT_EQUAL_UINT16(2U, lns_build_quality(&q, buf, sizeof(buf)));
    TEST_ASSERT_EQUAL_HEX16(0x0180U, flags_of());
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_the_features_are_the_fields_the_device_sends);
    RUN_TEST(test_a_fix_goes_out_in_seventeen_bytes);
    RUN_TEST(test_one_notification_carries_it_with_the_default_mtu);
    RUN_TEST(test_without_a_fix_only_the_status_goes);
    RUN_TEST(test_before_the_first_epoch_only_the_status_goes);
    RUN_TEST(test_a_reader_gets_back_what_the_device_sent);
    RUN_TEST(test_without_a_fix_a_reader_does_not_take_it);
    RUN_TEST(test_below_the_sea_north_and_east);
    RUN_TEST(test_speed_is_rounded_and_kept_in_its_field);
    RUN_TEST(test_a_full_turn_of_heading_is_zero);
    RUN_TEST(test_elevation_stays_inside_a_sint24);
    RUN_TEST(test_the_writer_keeps_an_elevation_out_of_range_at_the_edge);
    RUN_TEST(test_a_buffer_too_small_gets_nothing);
    RUN_TEST(test_only_the_receivers_epochs_go_to_a_client);
    RUN_TEST(test_a_late_epoch_is_not_current);
    RUN_TEST(test_position_quality_with_a_fix);
    RUN_TEST(test_position_quality_without_a_fix_has_no_hdop);
    RUN_TEST(test_position_quality_when_the_receiver_went_quiet);
    RUN_TEST(test_hdop_in_steps_of_two_tenths);
    RUN_TEST(test_an_hdop_the_receiver_did_not_give_is_left_out);
    RUN_TEST(test_no_flag_without_its_feature);
    RUN_TEST(test_the_status_takes_its_two_bits_and_no_more);
    return UNITY_END();
}
