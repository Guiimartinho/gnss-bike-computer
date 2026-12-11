/**
 * @file test_fit_repair.c
 * @brief The FIT file a power cut left open, closed at the next boot
 *
 * The files here come from the real session (`model/fit_session.c`) and a
 * buffer for a card. A power cut is a prefix of that buffer: the file as the
 * directory saw it at the last sync. The repair (`model/fit_repair.c`) reads
 * the prefix in pieces of an odd size, as the storage service reads the
 * card, decides what to do, and the test applies the decision: cut, add the
 * end, write the header. A closed file must then read as one the session
 * would have written: the size in the header, the header CRC, the file CRC,
 * and every message whole.
 */

#include <limits.h>
#include <string.h>

#include "unity.h"

#include "fit_walk.h"
#include "model/fit_encode.h"
#include "model/fit_repair.h"
#include "model/fit_session.h"

#define FILE_MAX    (96U * 1024U)
#define SYNCS_MAX   64U
#define PIECE       37U
#define POINTS_MAX  1024U

/* offsets in the data of a session, after its header byte (fit_encode.c) */
#define SES_END         2U
#define SES_START       6U
#define SES_ELAPSED     10U
#define SES_TIMER       14U
#define SES_DIST        18U
#define SES_KCAL        22U
#define SES_AVG_SPEED   24U
#define SES_MAX_SPEED   26U
#define SES_AVG_HR      28U
#define SES_MAX_HR      29U
#define SES_AVG_CAD     30U
#define SES_AVG_POWER   31U
#define SES_MAX_POWER   33U
#define SES_ASCENT      35U
#define SES_DESCENT     37U
#define SES_LAPS        41U

static uint32_t t0;
static uint8_t file[FILE_MAX];
static size_t len;
static size_t sync_len[SYNCS_MAX];
static unsigned int syncs;
static bool head_fails;
static struct fit_session s;
static struct fit_repair rep;
static uint8_t fixed[FILE_MAX];
static size_t fixed_len;
static size_t point_end[POINTS_MAX];    /**< where each point ended on the card */
static unsigned int points_n;

static bool ram_append(void *ctx, const uint8_t *buf, size_t n)
{
    (void)ctx;
    TEST_ASSERT_TRUE_MESSAGE((len + n) <= FILE_MAX, "the test file is too small");
    (void)memcpy(&file[len], buf, n);
    len += n;

    return true;
}

static bool ram_overwrite_head(void *ctx, const uint8_t *buf, size_t n)
{
    (void)ctx;
    if (head_fails) {
        /* the power went before the header: it still says zero */
        return false;
    }
    (void)memcpy(file, buf, n);

    return true;
}

/** Where the directory would have the file end after each sync */
static bool ram_sync(void *ctx)
{
    (void)ctx;
    TEST_ASSERT_TRUE(syncs < SYNCS_MAX);
    sync_len[syncs] = len;
    syncs++;

    return true;
}

static const struct fit_sink sink = {
    .append = ram_append,
    .overwrite_head = ram_overwrite_head,
    .sync = ram_sync,
};

void setUp(void)
{
    t0 = fit_time_from_date(210926U, 32400U);
    (void)memset(file, 0, sizeof(file));
    len = 0U;
    syncs = 0U;
    head_fails = false;
    fixed_len = 0U;
    points_n = 0U;
    fit_session_init(&s, &sink, NULL);
}

void tearDown(void) {}

/** One point at t0 + t */
static void point(uint32_t t, float dist, float alt, float kmh, uint8_t hr, uint8_t cad, int16_t pw)
{
    struct fit_record r = {
        .time = t0 + t,
        .lat_semi = FIT_INVALID_S32,
        .lon_semi = FIT_INVALID_S32,
        .alt_m = alt,
        .dist_m = dist,
        .speed_kmh = kmh,
        .power_w = pw,
        .hr_bpm = hr,
        .cadence_rpm = cad,
        .temp_c = INT8_MIN,
    };

    TEST_ASSERT_TRUE(fit_session_point(&s, &r));
    TEST_ASSERT_TRUE(points_n < POINTS_MAX);
    point_end[points_n] = len;
    points_n++;
}

/** The ride as the model sends it; the totals only matter to the normal end */
static void update(uint16_t laps, bool running, uint32_t t)
{
    struct fit_session_ride r;

    (void)memset(&r, 0, sizeof(r));
    r.ride.start_time = t0;
    r.ride.end_time = t0 + t;
    r.ride.timer_ms = t * 1000U;
    r.ride.elapsed_ms = t * 1000U;
    r.lap = r.ride;
    r.laps = laps;
    r.running = running;
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
}

static void end(uint16_t laps, uint32_t t)
{
    struct fit_session_ride r;

    (void)memset(&r, 0, sizeof(r));
    r.ride.start_time = t0;
    r.ride.end_time = t0 + t;
    r.ride.timer_ms = t * 1000U;
    r.ride.elapsed_ms = t * 1000U;
    r.lap = r.ride;
    r.laps = laps;
    r.running = false;
    TEST_ASSERT_EQUAL(!head_fails, fit_session_end(&s, &r));
}

/** A steady ride of `secs` points, 8 m a second at 212 m, a lap at `lap_at` (0: none) */
static void steady(uint32_t secs, uint32_t lap_at)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= secs; t++) {
        point(t, (float)t * 8.0f, 212.0f, 28.8f, 140U, 85U, 180);
        if (t == lap_at) {
            update(1U, true, t);
        }
    }
}

/** The boot after a cut that left the first `cut` bytes: read, decide, and do it */
static enum fit_repair_action repair(size_t cut)
{
    fit_repair_init(&rep);
    for (size_t at = 0U; at < cut; at += PIECE) {
        size_t n = ((cut - at) < PIECE) ? (cut - at) : PIECE;

        fit_repair_feed(&rep, &file[at], n);
    }

    enum fit_repair_action a = fit_repair_verdict(&rep);

    fixed_len = 0U;
    if (a == FIT_REPAIR_CLOSE) {
        uint8_t block[FIT_BLOCK_MAX];
        uint32_t keep = fit_repair_keep(&rep);
        size_t n;

        TEST_ASSERT_TRUE(keep <= cut);
        (void)memcpy(fixed, file, keep);
        fixed_len = keep;
        while ((n = fit_repair_next(&rep, block, sizeof(block))) != 0U) {
            TEST_ASSERT_TRUE((fixed_len + n) <= FILE_MAX);
            (void)memcpy(&fixed[fixed_len], block, n);
            fixed_len += n;
        }
        TEST_ASSERT_EQUAL_size_t(FIT_HEADER_LEN, fit_repair_header(&rep, block, sizeof(block)));
        (void)memcpy(fixed, block, FIT_HEADER_LEN);
    }

    return a;
}

/** A finished FIT: the size in the header, the header CRC, the file CRC */
static void assert_finished(const uint8_t *f, size_t n)
{
    TEST_ASSERT_TRUE(n > (FIT_HEADER_LEN + 2U));
    TEST_ASSERT_EQUAL_UINT32(n - FIT_HEADER_LEN - 2U, fit_walk_rd32(f, 4U));
    TEST_ASSERT_EQUAL_HEX16(fit_crc(0U, f, 12U), fit_walk_rd16(f, 12U));
    /* a file followed by its own CRC sums to zero */
    TEST_ASSERT_EQUAL_HEX16(0U, fit_crc(0U, f, n));
}

/** The header CRC again over a changed header, so that only the change is tested */
static void reseal_header(void)
{
    uint16_t crc = fit_crc(0U, file, 12U);

    file[12] = (uint8_t)(crc & 0xFFU);
    file[13] = (uint8_t)(crc >> 8);
}

/** An event the session never writes, as another writer might, straight on the card */
static void raw_event(uint32_t time, uint8_t event, uint8_t type)
{
    /* local 1 is the event's (`fit_encode.c`), defined with the start of the timer */
    const uint8_t msg[] = {
        1U, (uint8_t)time, (uint8_t)(time >> 8), (uint8_t)(time >> 16), (uint8_t)(time >> 24),
        event, type,
    };

    TEST_ASSERT_TRUE(ram_append(NULL, msg, sizeof(msg)));
}

/** Points whole in the first `n` bytes, from where the session put each one */
static unsigned int records_before(size_t n)
{
    unsigned int count = 0U;

    for (unsigned int i = 0U; i < points_n; i++) {
        if (point_end[i] <= n) {
            count++;
        }
    }

    return count;
}

static void test_only_the_names_of_rides_are_read(void)
{
    TEST_ASSERT_TRUE(fit_repair_is_ride_name("210926.FIT"));
    TEST_ASSERT_TRUE(fit_repair_is_ride_name("210926A.FIT"));
    TEST_ASSERT_TRUE(fit_repair_is_ride_name("091299Z.FIT"));
    TEST_ASSERT_FALSE(fit_repair_is_ride_name(NULL));
    TEST_ASSERT_FALSE(fit_repair_is_ride_name(""));
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("21092.FIT"));      /* five digits */
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("21092X.FIT"));     /* a letter for the sixth */
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("210926AB.FIT"));   /* two letters */
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("2109261.FIT"));    /* a digit for the letter */
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("210926a.FIT"));    /* the device writes capitals */
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("210926@.FIT"));    /* one below A */
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("210926[.FIT"));    /* one above Z */
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("21O926.FIT"));     /* a letter O for a zero */
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("21/926.FIT"));     /* one below 0 */
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("21:926.FIT"));     /* one above 9 */
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("210926.fit"));
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("210926.GPX"));
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("210926A.FITX"));
    TEST_ASSERT_FALSE(fit_repair_is_ride_name("Morning Ride.FIT"));
}

static void test_an_empty_file_is_deleted(void)
{
    /* created, and the power went before the first sync */
    TEST_ASSERT_EQUAL(FIT_REPAIR_DELETE, repair(0U));
}

static void test_a_closed_file_is_left_alone_after_its_header(void)
{
    steady(30U, 0U);
    end(1U, 30U);
    fit_repair_init(&rep);
    fit_repair_feed(&rep, file, FIT_HEADER_LEN);
    TEST_ASSERT_FALSE(fit_repair_wants_more(&rep));
    fit_repair_feed(&rep, &file[FIT_HEADER_LEN], len - FIT_HEADER_LEN);
    TEST_ASSERT_EQUAL(FIT_REPAIR_LEAVE, fit_repair_verdict(&rep));

    /* a size that is a multiple of 256 still says closed: all four bytes count */
    file[4] = 0U;
    file[5] = 2U;
    file[6] = 0U;
    file[7] = 0U;
    reseal_header();
    fit_repair_init(&rep);
    fit_repair_feed(&rep, file, len);
    TEST_ASSERT_FALSE(fit_repair_wants_more(&rep));
    TEST_ASSERT_EQUAL(FIT_REPAIR_LEAVE, fit_repair_verdict(&rep));
}

static void test_a_file_of_another_maker_is_left_alone(void)
{
    steady(400U, 0U);
    TEST_ASSERT_TRUE(syncs > 0U);
    /* header 14, the file_id definition 21, its header byte and type: then the maker */
    TEST_ASSERT_EQUAL_UINT8(FIT_MANUFACTURER_DEV, file[37]);
    file[37] = 1U;  /* Garmin */
    TEST_ASSERT_EQUAL(FIT_REPAIR_LEAVE, repair(sync_len[0]));
    TEST_ASSERT_FALSE(fit_repair_wants_more(&rep));

    /* the maker in its place, but the first message is not a file_id */
    file[37] = FIT_MANUFACTURER_DEV;
    TEST_ASSERT_EQUAL_HEX8(0x40U, file[FIT_HEADER_LEN] & 0x40U);
    TEST_ASSERT_EQUAL_UINT8(0U, file[FIT_HEADER_LEN + 3U]);    /* global 0, file_id */
    file[FIT_HEADER_LEN + 3U] = 49U;                            /* file_creator */
    TEST_ASSERT_EQUAL(FIT_REPAIR_LEAVE, repair(sync_len[0]));
}

static void test_the_first_sector_tells_a_file_that_may_close(void)
{
    steady(400U, 0U);
    TEST_ASSERT_TRUE(syncs > 0U);

    /* the header alone: open, and nothing says yet who wrote it */
    fit_repair_init(&rep);
    fit_repair_feed(&rep, file, FIT_HEADER_LEN);
    TEST_ASSERT_TRUE(fit_repair_may_close(&rep));

    /* the first sector: open, and this device's file_id */
    fit_repair_init(&rep);
    fit_repair_feed(&rep, file, 512U);
    TEST_ASSERT_TRUE(fit_repair_may_close(&rep));

    /* a page torn after the first points: still this device's, and one to close */
    TEST_ASSERT_TRUE(point_end[5] < 512U);
    file[point_end[5]] = 0xFFU;
    fit_repair_init(&rep);
    fit_repair_feed(&rep, file, 512U);
    TEST_ASSERT_FALSE(fit_repair_wants_more(&rep));
    TEST_ASSERT_TRUE(fit_repair_may_close(&rep));
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, fit_repair_verdict(&rep));

    /* torn right after the header: what the verdict leaves alone is no file to close */
    const uint8_t first = file[FIT_HEADER_LEN];

    file[FIT_HEADER_LEN] = 0xFFU;
    fit_repair_init(&rep);
    fit_repair_feed(&rep, file, 512U);
    TEST_ASSERT_FALSE(fit_repair_may_close(&rep));
    TEST_ASSERT_EQUAL(FIT_REPAIR_LEAVE, fit_repair_verdict(&rep));

    /* another maker's, read whole only to be left alone: no place among those to close */
    file[FIT_HEADER_LEN] = first;
    file[37] = 1U;
    fit_repair_init(&rep);
    fit_repair_feed(&rep, file, 512U);
    TEST_ASSERT_FALSE(fit_repair_may_close(&rep));
    TEST_ASSERT_EQUAL(FIT_REPAIR_LEAVE, fit_repair_verdict(&rep));
}

static void test_a_file_whose_end_came_but_not_its_header_may_close(void)
{
    /* the end synced, and the power went before the header: what wants_more() cannot tell */
    steady(10U, 0U);
    head_fails = true;
    end(1U, 10U);
    fit_repair_init(&rep);
    fit_repair_feed(&rep, file, len);
    TEST_ASSERT_FALSE(fit_repair_wants_more(&rep));
    TEST_ASSERT_TRUE(fit_repair_may_close(&rep));

    /* and once the header says the size, it is closed */
    head_fails = false;
    setUp();
    steady(10U, 0U);
    end(1U, 10U);
    fit_repair_init(&rep);
    fit_repair_feed(&rep, file, len);
    TEST_ASSERT_FALSE(fit_repair_may_close(&rep));
    TEST_ASSERT_FALSE(fit_repair_may_close(NULL));
}

static void test_a_header_that_is_not_this_format_is_left_alone(void)
{
    steady(400U, 0U);

    uint8_t keep[FIT_HEADER_LEN];

    (void)memcpy(keep, file, sizeof(keep));
    /* each check alone: the header CRC is made good again after each change */
    file[0] = 12U;                          /* the short header of old files */
    reseal_header();
    TEST_ASSERT_EQUAL(FIT_REPAIR_LEAVE, repair(sync_len[0]));
    for (size_t i = 8U; i < 12U; i++) {
        /* ".FIT", one letter at a time */
        (void)memcpy(file, keep, sizeof(keep));
        file[i] = (uint8_t)'X';
        reseal_header();
        TEST_ASSERT_EQUAL(FIT_REPAIR_LEAVE, repair(sync_len[0]));
    }
    (void)memcpy(file, keep, sizeof(keep));
    file[12] ^= 0x01U;                      /* a header CRC that does not check */
    TEST_ASSERT_EQUAL(FIT_REPAIR_LEAVE, repair(sync_len[0]));
    (void)memcpy(file, keep, sizeof(keep));
    TEST_ASSERT_EQUAL(FIT_REPAIR_LEAVE, repair(1U));    /* cut after its first byte */
    TEST_ASSERT_EQUAL(FIT_REPAIR_LEAVE, repair(FIT_HEADER_LEN - 1U));
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(sync_len[0]));
}

static void test_a_file_without_a_point_is_deleted(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    TEST_ASSERT_EQUAL(FIT_REPAIR_DELETE, repair(len));
}

static void test_a_ride_cut_at_a_sync_keeps_every_point_before_it(void)
{
    steady(700U, 0U);
    TEST_ASSERT_EQUAL_UINT(2U, syncs);      /* at 300 s and 600 s */
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(sync_len[0]));
    TEST_ASSERT_EQUAL_UINT32(sync_len[0], fit_repair_keep(&rep));
    assert_finished(fixed, fixed_len);

    struct fit_walk w;

    fit_walk(fixed, fixed_len, &w);
    TEST_ASSERT_EQUAL_UINT(300U, w.records);
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);     /* the whole ride, the file had none */
    TEST_ASSERT_EQUAL_UINT(1U, w.sessions);
    TEST_ASSERT_EQUAL_UINT(2U, w.events);   /* the start, and the stop of the repair */
    TEST_ASSERT_EQUAL_UINT8(4U, w.event_type_last);     /* a stop_all, not a start */
    /* the only lap is the whole ride, from the start of the timer */
    TEST_ASSERT_EQUAL_UINT32(t0, fit_walk_rd32(fixed, w.lap_at[0] + 1U + SES_START));
    TEST_ASSERT_EQUAL_UINT16(1U, fit_walk_rd16(fixed, w.session_at + 1U + SES_LAPS));
    /* from the first point to the last: 8 m to 2400 m */
    TEST_ASSERT_EQUAL_UINT32(239200U, fit_walk_rd32(fixed, w.session_at + 1U + SES_DIST));
    TEST_ASSERT_EQUAL_UINT32(239200U, w.lap_cm[0]);
}

/**
 * A ride of `secs` points, 8 m a second, with the point at `odd_at` given the
 * time and distance of another ride, as the old content of a sector would
 * have them; the points around it are this ride's.
 */
static void ride_with_odd_point(uint32_t secs, uint32_t odd_at, uint32_t odd_t, float odd_dist)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= secs; t++) {
        if (t == odd_at) {
            point(odd_t, odd_dist, 212.0f, 28.8f, 140U, 85U, 180);
        } else {
            point(t, (float)t * 8.0f, 212.0f, 28.8f, 140U, 85U, 180);
        }
    }
}

/** The repair at the last sync keeps the ride up to the point before `odd_at`, and closes it there */
static void assert_cut_before(uint32_t odd_at)
{
    TEST_ASSERT_TRUE(syncs > 0U);
    TEST_ASSERT_TRUE(sync_len[syncs - 1U] >= point_end[odd_at - 1U]);
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(sync_len[syncs - 1U]));
    TEST_ASSERT_EQUAL_UINT32(point_end[odd_at - 2U], fit_repair_keep(&rep));
    assert_finished(fixed, fixed_len);

    struct fit_walk w;

    fit_walk(fixed, fixed_len, &w);
    TEST_ASSERT_EQUAL_UINT(odd_at - 1U, w.records);
    /* from the first point, 8 m, to the last one of the ride */
    TEST_ASSERT_EQUAL_UINT32(((odd_at - 1U) * 800U) - 800U,
                             fit_walk_rd32(fixed, w.session_at + 1U + SES_DIST));
}

/** The repair at the last sync keeps every point the sync holds */
static void assert_kept_whole(void)
{
    TEST_ASSERT_TRUE(syncs > 0U);
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(sync_len[syncs - 1U]));
    TEST_ASSERT_EQUAL_UINT32(sync_len[syncs - 1U], fit_repair_keep(&rep));
    assert_finished(fixed, fixed_len);

    struct fit_walk w;

    fit_walk(fixed, fixed_len, &w);
    TEST_ASSERT_EQUAL_UINT(records_before(sync_len[syncs - 1U]), w.records);
}

static void test_a_point_whose_distance_goes_down_ends_the_ride(void)
{
    /* at 450 s, a point at 100 m: the ride is at 3592 m and never goes back */
    ride_with_odd_point(700U, 450U, 450U, 100.0f);
    assert_cut_before(450U);
}

static void test_a_point_more_than_an_hour_back_ends_the_ride(void)
{
    ride_with_odd_point(700U, 450U, 449U - 3601U, 450.0f * 8.0f);
    assert_cut_before(450U);
}

static void test_a_point_more_than_a_day_ahead_ends_the_ride(void)
{
    ride_with_odd_point(700U, 450U, 449U + 86401U, 450.0f * 8.0f);
    assert_cut_before(450U);
}

static void test_a_rider_standing_still_is_kept(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= 700U; t++) {
        /* stopped at 1600 m from 200 s on: the same distance, point after point */
        float dist = (t <= 200U) ? ((float)t * 8.0f) : 1600.0f;

        point(t, dist, 212.0f, 0.0f, 140U, 0U, 0);
    }
    assert_kept_whole();
    TEST_ASSERT_EQUAL_UINT(600U, records_before(fit_repair_keep(&rep)));
}

static void test_a_clock_that_steps_an_hour_back_is_kept(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= 800U; t++) {
        /* from 450 s on, the clock of another source, an hour behind the first */
        uint32_t when = (t < 450U) ? t : (t - 3600U - 1U);

        point(when, (float)t * 8.0f, 212.0f, 28.8f, 140U, 85U, 180);
    }
    assert_kept_whole();
    TEST_ASSERT_TRUE(records_before(fit_repair_keep(&rep)) > 450U);
}

static void test_a_stop_of_a_day_is_kept(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= 800U; t++) {
        /* a day between the point of 450 s and the next */
        uint32_t when = (t <= 450U) ? t : (t + 86400U - 1U);

        point(when, (float)t * 8.0f, 212.0f, 28.8f, 140U, 85U, 180);
    }
    assert_kept_whole();
    TEST_ASSERT_TRUE(records_before(fit_repair_keep(&rep)) > 450U);
}

static void test_a_cut_inside_a_message_keeps_the_whole_ones(void)
{
    steady(400U, 0U);
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(sync_len[0] + 5U));
    TEST_ASSERT_EQUAL_UINT32(sync_len[0], fit_repair_keep(&rep));
    assert_finished(fixed, fixed_len);
}

static void test_the_totals_are_counted_from_the_points(void)
{
    /*
     * Ten minutes at 36 km/h with a stop of a minute: up 100 m in the first
     * 200 s, flat, down 100 m from 400 s to 500 s. A strap at 150 (170 once),
     * the cranks at 90 (stopped for the first ten seconds), 200 W (300 once).
     * In the stop the bicycle stands, the heart slows to 120: none of it may
     * reach the averages.
     */
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= 600U; t++) {
        bool stopped = (t > 300U) && (t < 360U);
        float dist = (t <= 300U) ? (10.0f * (float)t)
                                 : ((t < 360U) ? 3000.0f : (3000.0f + (10.0f * (float)(t - 360U))));
        float alt = (t <= 200U) ? (200.0f + (0.5f * (float)t))
                                : ((t <= 400U) ? 300.0f
                                               : ((t <= 500U) ? (300.0f - (float)(t - 400U)) : 200.0f));

        if (t == 360U) {
            update(0U, true, t);            /* moving again */
        }
        point(t, dist, alt, stopped ? 0.0f : 36.0f, stopped ? 120U : ((t == 100U) ? 170U : 150U),
              (t <= 10U) ? 0U : 90U, stopped ? 0 : ((t == 50U) ? 300 : 200));
        if (t == 300U) {
            update(0U, false, t);           /* stopped */
        }
    }
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(len));
    assert_finished(fixed, fixed_len);

    struct fit_walk w;

    fit_walk(fixed, fixed_len, &w);

    size_t at = w.session_at + 1U;

    TEST_ASSERT_EQUAL_UINT32(t0, fit_walk_rd32(fixed, at + SES_START));
    TEST_ASSERT_EQUAL_UINT32(t0 + 600U, fit_walk_rd32(fixed, at + SES_END));
    TEST_ASSERT_EQUAL_UINT32(600000U, fit_walk_rd32(fixed, at + SES_ELAPSED));
    TEST_ASSERT_EQUAL_UINT32(540000U, fit_walk_rd32(fixed, at + SES_TIMER));
    TEST_ASSERT_EQUAL_UINT32(539000U, fit_walk_rd32(fixed, at + SES_DIST));   /* 10 m to 5400 m */
    TEST_ASSERT_UINT16_WITHIN(1U, 9981U, fit_walk_rd16(fixed, at + SES_AVG_SPEED)); /* 5390 m in 540 s */
    TEST_ASSERT_EQUAL_UINT16(10000U, fit_walk_rd16(fixed, at + SES_MAX_SPEED));
    TEST_ASSERT_EQUAL_UINT8(150U, fixed[at + SES_AVG_HR]);
    TEST_ASSERT_EQUAL_UINT8(170U, fixed[at + SES_MAX_HR]);
    /*
     * The cranks still for the first ten seconds count, as the model counts
     * them (`activity_avg_cadence()`), though the point stores a cadence of
     * zero as absent: 531 points at 90 over 541, 88.3.
     */
    TEST_ASSERT_EQUAL_UINT8(88U, fixed[at + SES_AVG_CAD]);
    TEST_ASSERT_EQUAL_UINT16(200U, fit_walk_rd16(fixed, at + SES_AVG_POWER));
    TEST_ASSERT_EQUAL_UINT16(300U, fit_walk_rd16(fixed, at + SES_MAX_POWER));
    TEST_ASSERT_EQUAL_UINT16(108U, fit_walk_rd16(fixed, at + SES_KCAL));     /* 108.3 kJ */
    /*
     * The dead band of 2 m keeps a little of each end. Up: 200.6 to 298.0,
     * 97.4 m, where the model counts 97.5 (98) from the 200.5 it was given:
     * the file keeps the altitude in steps of 0.2 m, and 200.5 is stored as
     * 200.6. Down: 298.0 to 202.0, 96 m, in both.
     */
    TEST_ASSERT_EQUAL_UINT16(97U, fit_walk_rd16(fixed, at + SES_ASCENT));
    TEST_ASSERT_EQUAL_UINT16(96U, fit_walk_rd16(fixed, at + SES_DESCENT));
    /* the start, the stop, the start again, and the stop of the repair */
    TEST_ASSERT_EQUAL_UINT(4U, w.events);
}

static void test_noise_under_the_dead_band_climbs_nothing(void)
{
    /* the altitude jumping 1.6 m up and down every second for ten minutes:
     * inside the 2 m dead band, so no climb and no descent */
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= 600U; t++) {
        point(t, 10.0f * (float)t, ((t % 2U) == 0U) ? 213.6f : 212.0f, 36.0f, 150U, 90U, 200);
    }
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(len));
    assert_finished(fixed, fixed_len);

    struct fit_walk w;

    fit_walk(fixed, fixed_len, &w);

    size_t at = w.session_at + 1U;

    TEST_ASSERT_EQUAL_UINT16(0U, fit_walk_rd16(fixed, at + SES_ASCENT));
    TEST_ASSERT_EQUAL_UINT16(0U, fit_walk_rd16(fixed, at + SES_DESCENT));
}

static void test_a_lap_in_the_file_starts_the_open_lap(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= 500U; t++) {
        point(t, (float)t * 8.0f, 212.0f, 28.8f, 0U, 0U, 0);
        if ((t == 200U) || (t == 400U)) {
            update((t == 200U) ? 1U : 2U, true, t);
        }
    }
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(len));
    assert_finished(fixed, fixed_len);

    struct fit_walk w;

    fit_walk(fixed, fixed_len, &w);
    TEST_ASSERT_EQUAL_UINT(3U, w.laps);
    TEST_ASSERT_EQUAL_UINT32(80000U, w.lap_cm[2]);  /* 3200 m to 4000 m */
    TEST_ASSERT_EQUAL_UINT16(3U, fit_walk_rd16(fixed, w.session_at + 1U + SES_LAPS));
}

static void test_the_open_lap_counts_only_from_its_lap(void)
{
    /*
     * A lap at 100 s and the cut at 300 s. Before the lap: 10 m a second at
     * 36 km/h, up 24 m and down 16 m, a strap at 170, the cranks at 100 and
     * 300 W. After it: 5 m a second at 18 km/h, down 20 m and up 10 m, the
     * strap at 120, the cranks at 80 and 150 W, with twenty seconds of
     * coasting at no cadence and no power. The open lap is what the file
     * holds after its lap message: none of the first 100 s may reach it.
     */
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= 300U; t++) {
        bool first = (t <= 100U);
        bool coast = (t > 120U) && (t <= 140U);
        float dist = first ? (10.0f * (float)t) : (1000.0f + (5.0f * (float)(t - 100U)));
        float alt;

        if (t <= 60U) {
            alt = 200.0f + (4.0f * (float)(t / 10U));           /* up to 224 */
        } else if (t <= 100U) {
            alt = 224.0f - (4.0f * (float)((t - 60U) / 10U));   /* down to 208 */
        } else if (t <= 200U) {
            alt = 208.0f - (4.0f * (float)((t - 100U) / 20U));  /* down to 188 */
        } else {
            alt = 188.0f + (5.0f * (float)((t - 200U) / 50U));  /* up to 198 */
        }
        point(t, dist, alt, first ? 36.0f : 18.0f, first ? 170U : 120U,
              first ? 100U : (coast ? 0U : 80U), first ? 300 : (coast ? 0 : 150));
        if (t == 100U) {
            update(1U, true, t);
        }
    }
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(len));
    assert_finished(fixed, fixed_len);

    struct fit_walk w;

    fit_walk(fixed, fixed_len, &w);
    TEST_ASSERT_EQUAL_UINT(2U, w.laps);

    size_t at = w.lap_at[1] + 1U;

    TEST_ASSERT_EQUAL_UINT32(t0 + 100U, fit_walk_rd32(fixed, at + SES_START));
    TEST_ASSERT_EQUAL_UINT32(t0 + 300U, fit_walk_rd32(fixed, at + SES_END));
    TEST_ASSERT_EQUAL_UINT32(200000U, fit_walk_rd32(fixed, at + SES_ELAPSED));
    TEST_ASSERT_EQUAL_UINT32(200000U, fit_walk_rd32(fixed, at + SES_TIMER));
    TEST_ASSERT_EQUAL_UINT32(100000U, fit_walk_rd32(fixed, at + SES_DIST));  /* 1000 m to 2000 m */
    TEST_ASSERT_UINT16_WITHIN(1U, 5000U, fit_walk_rd16(fixed, at + SES_AVG_SPEED));
    TEST_ASSERT_UINT16_WITHIN(1U, 5000U, fit_walk_rd16(fixed, at + SES_MAX_SPEED));
    TEST_ASSERT_EQUAL_UINT8(120U, fixed[at + SES_AVG_HR]);
    TEST_ASSERT_EQUAL_UINT8(120U, fixed[at + SES_MAX_HR]);
    /* the coasting counts as zeros, as the model counts it: 180 at 80 over 200 */
    TEST_ASSERT_EQUAL_UINT8(72U, fixed[at + SES_AVG_CAD]);
    TEST_ASSERT_EQUAL_UINT16(135U, fit_walk_rd16(fixed, at + SES_AVG_POWER));
    TEST_ASSERT_EQUAL_UINT16(150U, fit_walk_rd16(fixed, at + SES_MAX_POWER));
    TEST_ASSERT_EQUAL_UINT16(27U, fit_walk_rd16(fixed, at + SES_KCAL));     /* 27 kJ */
    /* the second climb counts from the bottom of the drop, not from the top before it */
    TEST_ASSERT_EQUAL_UINT16(10U, fit_walk_rd16(fixed, at + SES_ASCENT));
    TEST_ASSERT_EQUAL_UINT16(20U, fit_walk_rd16(fixed, at + SES_DESCENT));

    /* and the whole ride */
    at = w.session_at + 1U;
    TEST_ASSERT_EQUAL_UINT16(34U, fit_walk_rd16(fixed, at + SES_ASCENT));
    TEST_ASSERT_EQUAL_UINT16(36U, fit_walk_rd16(fixed, at + SES_DESCENT));
    TEST_ASSERT_EQUAL_UINT16(300U, fit_walk_rd16(fixed, at + SES_MAX_POWER));
    TEST_ASSERT_EQUAL_UINT8(170U, fixed[at + SES_MAX_HR]);
}

static void test_a_point_dated_before_the_last_moves_no_end_back(void)
{
    /* the receiver's clock steps back a minute for the last point */
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= 200U; t++) {
        point((t == 200U) ? 140U : t, (float)t * 8.0f, 212.0f, 28.8f, 0U, 0U, 0);
    }
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(len));
    assert_finished(fixed, fixed_len);

    struct fit_walk w;

    fit_walk(fixed, fixed_len, &w);

    size_t at = w.session_at + 1U;

    TEST_ASSERT_EQUAL_UINT32(t0 + 199U, fit_walk_rd32(fixed, at + SES_END));
    TEST_ASSERT_EQUAL_UINT32(199000U, fit_walk_rd32(fixed, at + SES_ELAPSED));
    TEST_ASSERT_EQUAL_UINT32(199000U, fit_walk_rd32(fixed, at + SES_TIMER));
}

static void test_only_the_timer_events_move_the_timer(void)
{
    /*
     * Two events the session never writes: a second start while the timer
     * runs, and the type of a stop on an event that is not the timer's, a
     * lap (9). Neither may change the time the ride ran.
     */
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= 300U; t++) {
        point(t, (float)t * 8.0f, 212.0f, 28.8f, 0U, 0U, 0);
        if (t == 100U) {
            raw_event(t0 + t, 0U, 0U);
        } else if (t == 200U) {
            raw_event(t0 + t, 9U, 4U);
        } else {
            /* nothing else */
        }
    }
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(len));
    assert_finished(fixed, fixed_len);

    struct fit_walk w;

    fit_walk(fixed, fixed_len, &w);

    size_t at = w.session_at + 1U;

    TEST_ASSERT_EQUAL_UINT32(300000U, fit_walk_rd32(fixed, at + SES_TIMER));
    TEST_ASSERT_EQUAL_UINT32(300000U, fit_walk_rd32(fixed, at + SES_ELAPSED));
    /* the start, the two strange ones, and the stop of the repair */
    TEST_ASSERT_EQUAL_UINT(4U, w.events);
    TEST_ASSERT_EQUAL_UINT8(4U, w.event_type_last);
}

static void test_a_cut_right_after_a_lap_adds_no_empty_lap(void)
{
    steady(250U, 200U);
    TEST_ASSERT_EQUAL_UINT(1U, syncs);              /* the lap's */
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(sync_len[0]));
    assert_finished(fixed, fixed_len);

    struct fit_walk w;

    fit_walk(fixed, fixed_len, &w);
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);
    TEST_ASSERT_EQUAL_UINT16(1U, fit_walk_rd16(fixed, w.session_at + 1U + SES_LAPS));
}

static void test_a_cut_in_a_pause_writes_no_second_stop(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= 100U; t++) {
        point(t, (float)t * 8.0f, 212.0f, 28.8f, 0U, 0U, 0);
    }
    update(0U, false, 100U);
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(len));

    struct fit_walk w;

    fit_walk(fixed, fixed_len, &w);
    TEST_ASSERT_EQUAL_UINT(2U, w.events);           /* the start and the pause */
    TEST_ASSERT_EQUAL_UINT32(100000U, fit_walk_rd32(fixed, w.session_at + 1U + SES_TIMER));
}

static void test_every_cut_of_a_short_ride_is_deleted_left_or_closed_whole(void)
{
    /*
     * A minute with a lap and a pause, ended, but with the power gone before
     * the header: the stream a card sees, byte by byte. Every prefix is a
     * power cut somewhere in the ride.
     */
    head_fails = true;
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= 60U; t++) {
        point(t, (float)t * 8.0f, 212.0f + (float)(t % 7U), 28.8f, 140U, 85U, 180);
        if (t == 30U) {
            update(1U, true, t);
        }
        if (t == 40U) {
            update(1U, false, t);
        }
        if (t == 45U) {
            update(1U, true, t);
        }
    }
    end(1U, 60U);

    size_t full = len;
    unsigned int closed = 0U;

    for (size_t cut = 0U; cut <= full; cut++) {
        enum fit_repair_action a = repair(cut);
        unsigned int recs = records_before(cut);

        if (cut == 0U) {
            TEST_ASSERT_EQUAL(FIT_REPAIR_DELETE, a);
        } else if (recs == 0U) {
            /* before the first point: not yet known as this device's, or nothing in it */
            TEST_ASSERT_TRUE((a == FIT_REPAIR_LEAVE) || (a == FIT_REPAIR_DELETE));
        } else {
            struct fit_walk w;

            TEST_ASSERT_EQUAL_MESSAGE(FIT_REPAIR_CLOSE, a, "a cut after a point must close");
            assert_finished(fixed, fixed_len);
            fit_walk(fixed, fixed_len, &w);
            TEST_ASSERT_EQUAL_UINT(recs, w.records);
            TEST_ASSERT_EQUAL_UINT(1U, w.sessions);
            closed++;
        }
    }
    TEST_ASSERT_TRUE(closed > (full / 2U));
}

static void test_a_cut_after_the_activity_closes_as_the_session_would_have(void)
{
    /* the same ride twice: once the header goes, once the power goes first */
    steady(90U, 0U);
    end(1U, 90U);   /* activity_finish() closes the open lap */

    static uint8_t whole[FILE_MAX];
    size_t whole_len = len;

    (void)memcpy(whole, file, len);
    setUp();
    head_fails = true;
    steady(90U, 0U);
    end(1U, 90U);   /* activity_finish() closes the open lap */
    TEST_ASSERT_EQUAL_size_t(whole_len, len);

    /* without the CRC, and with it: the repair puts back the same bytes */
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(len - 2U));
    TEST_ASSERT_EQUAL_size_t(whole_len, fixed_len);
    TEST_ASSERT_EQUAL_MEMORY(whole, fixed, whole_len);
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(len));
    TEST_ASSERT_FALSE(fit_repair_wants_more(&rep));
    TEST_ASSERT_EQUAL_MEMORY(whole, fixed, whole_len);
}

static void test_a_cut_after_the_session_adds_only_the_activity(void)
{
    head_fails = true;
    steady(90U, 0U);
    end(1U, 90U);   /* activity_finish() closes the open lap */

    struct fit_walk w;

    fit_walk(file, len, &w);

    /* the session data ends with num_laps, then event, event_type and sport */
    size_t cut = w.session_at + 1U + SES_LAPS + 2U + 3U;

    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(cut));
    assert_finished(fixed, fixed_len);
    fit_walk(fixed, fixed_len, &w);
    TEST_ASSERT_EQUAL_UINT(1U, w.sessions);
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);
}

/** A valid open prefix and then `bad`: the reading stops before the bad bytes */
static void stops_at(const uint8_t *bad, size_t n)
{
    setUp();
    steady(400U, 0U);

    size_t cut = sync_len[0];

    (void)memcpy(&file[cut], bad, n);
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(cut + n));
    TEST_ASSERT_EQUAL_UINT32(cut, fit_repair_keep(&rep));
    TEST_ASSERT_FALSE(fit_repair_wants_more(&rep));
    assert_finished(fixed, fixed_len);
}

static void test_bytes_that_are_not_this_devices_end_the_reading(void)
{
    static const uint8_t compressed[] = {0x80U, 0U, 0U};
    static const uint8_t undefined[] = {0x07U, 0U, 0U};
    static const uint8_t far_local[] = {0x48U, 0U, 0U, 20U, 0U, 1U, 253U, 4U, 0x86U};
    static const uint8_t big_endian[] = {0x46U, 0U, 1U, 20U, 0U, 1U, 253U, 4U, 0x86U};
    static const uint8_t too_many[] = {0x46U, 0U, 0U, 20U, 0U, 33U};
    static const uint8_t dev_data[] = {0x66U, 0U, 0U, 20U, 0U, 1U, 253U, 4U, 0x86U};
    static const uint8_t reserved[] = {0x12U, 0U, 0U};
    static const uint8_t empty_field[] = {0x46U, 0U, 0U, 20U, 0U, 1U, 253U, 0U, 0x86U};
    static const uint8_t too_long[] = {0x46U, 0U, 0U, 20U, 0U, 1U, 253U, 255U, 0x0DU};
    /* one byte more than the repair holds: 103 with the header byte */
    static const uint8_t one_too_long[] = {0x46U, 0U, 0U, 20U, 0U, 1U, 0U, 102U, 0x0DU};

    stops_at(compressed, sizeof(compressed));
    stops_at(undefined, sizeof(undefined));
    stops_at(far_local, sizeof(far_local));
    stops_at(big_endian, sizeof(big_endian));
    stops_at(too_many, sizeof(too_many));
    stops_at(dev_data, sizeof(dev_data));
    stops_at(reserved, sizeof(reserved));
    stops_at(empty_field, sizeof(empty_field));
    stops_at(too_long, sizeof(too_long));
    stops_at(one_too_long, sizeof(one_too_long));
}

static void test_the_longest_message_the_repair_holds_is_read(void)
{
    /* a definition of 101 bytes of data, a message of 102 with its header byte */
    static const uint8_t def[] = {0x47U, 0U, 0U, 0x00U, 0xFFU, 1U, 0U, 101U, 0x0DU};
    uint8_t data[1U + 101U];

    steady(400U, 0U);

    size_t cut = sync_len[0];

    (void)memset(data, 0xA5, sizeof(data));
    data[0] = 0x07U;
    (void)memcpy(&file[cut], def, sizeof(def));
    (void)memcpy(&file[cut + sizeof(def)], data, sizeof(data));
    TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, repair(cut + sizeof(def) + sizeof(data)));
    TEST_ASSERT_EQUAL_UINT32(cut + sizeof(def) + sizeof(data), fit_repair_keep(&rep));
    assert_finished(fixed, fixed_len);
}

static void test_the_reading_goes_on_while_it_can_change_something(void)
{
    steady(400U, 0U);
    fit_repair_init(&rep);
    TEST_ASSERT_TRUE(fit_repair_wants_more(&rep));
    fit_repair_feed(&rep, file, sync_len[0]);
    TEST_ASSERT_TRUE(fit_repair_wants_more(&rep));
    TEST_ASSERT_EQUAL_UINT(300U, rep.records);
}

static void test_wrong_arguments_and_small_buffers_are_refused(void)
{
    uint8_t small[FIT_BLOCK_MAX - 1U];
    uint8_t block[FIT_BLOCK_MAX];

    fit_repair_init(NULL);
    fit_repair_feed(NULL, file, 4U);
    TEST_ASSERT_EQUAL(FIT_REPAIR_LEAVE, fit_repair_verdict(NULL));
    TEST_ASSERT_EQUAL_UINT32(0U, fit_repair_keep(NULL));
    TEST_ASSERT_FALSE(fit_repair_wants_more(NULL));
    TEST_ASSERT_EQUAL_size_t(0U, fit_repair_next(NULL, block, sizeof(block)));
    TEST_ASSERT_EQUAL_size_t(0U, fit_repair_header(NULL, block, sizeof(block)));

    steady(400U, 0U);
    fit_repair_init(&rep);
    fit_repair_feed(&rep, NULL, 4U);
    TEST_ASSERT_EQUAL_UINT32(0U, rep.fed);
    fit_repair_feed(&rep, file, sync_len[0]);
    /* the header waits for the end */
    TEST_ASSERT_EQUAL_size_t(0U, fit_repair_header(&rep, block, sizeof(block)));
    TEST_ASSERT_EQUAL_size_t(0U, fit_repair_next(&rep, NULL, sizeof(block)));
    TEST_ASSERT_EQUAL_size_t(0U, fit_repair_next(&rep, small, sizeof(small)));
    /* nothing moved: the whole end still comes */
    TEST_ASSERT_TRUE(fit_repair_next(&rep, block, sizeof(block)) != 0U);

    /* a file to delete or to leave has no end to write */
    fit_repair_init(&rep);
    TEST_ASSERT_EQUAL_size_t(0U, fit_repair_next(&rep, block, sizeof(block)));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_only_the_names_of_rides_are_read);
    RUN_TEST(test_an_empty_file_is_deleted);
    RUN_TEST(test_a_closed_file_is_left_alone_after_its_header);
    RUN_TEST(test_a_file_of_another_maker_is_left_alone);
    RUN_TEST(test_the_first_sector_tells_a_file_that_may_close);
    RUN_TEST(test_a_file_whose_end_came_but_not_its_header_may_close);
    RUN_TEST(test_a_header_that_is_not_this_format_is_left_alone);
    RUN_TEST(test_a_file_without_a_point_is_deleted);
    RUN_TEST(test_a_ride_cut_at_a_sync_keeps_every_point_before_it);
    RUN_TEST(test_a_cut_inside_a_message_keeps_the_whole_ones);
    RUN_TEST(test_a_point_whose_distance_goes_down_ends_the_ride);
    RUN_TEST(test_a_point_more_than_an_hour_back_ends_the_ride);
    RUN_TEST(test_a_point_more_than_a_day_ahead_ends_the_ride);
    RUN_TEST(test_a_rider_standing_still_is_kept);
    RUN_TEST(test_a_clock_that_steps_an_hour_back_is_kept);
    RUN_TEST(test_a_stop_of_a_day_is_kept);
    RUN_TEST(test_the_totals_are_counted_from_the_points);
    RUN_TEST(test_noise_under_the_dead_band_climbs_nothing);
    RUN_TEST(test_a_lap_in_the_file_starts_the_open_lap);
    RUN_TEST(test_the_open_lap_counts_only_from_its_lap);
    RUN_TEST(test_a_point_dated_before_the_last_moves_no_end_back);
    RUN_TEST(test_only_the_timer_events_move_the_timer);
    RUN_TEST(test_a_cut_right_after_a_lap_adds_no_empty_lap);
    RUN_TEST(test_a_cut_in_a_pause_writes_no_second_stop);
    RUN_TEST(test_every_cut_of_a_short_ride_is_deleted_left_or_closed_whole);
    RUN_TEST(test_a_cut_after_the_activity_closes_as_the_session_would_have);
    RUN_TEST(test_a_cut_after_the_session_adds_only_the_activity);
    RUN_TEST(test_bytes_that_are_not_this_devices_end_the_reading);
    RUN_TEST(test_the_longest_message_the_repair_holds_is_read);
    RUN_TEST(test_the_reading_goes_on_while_it_can_change_something);
    RUN_TEST(test_wrong_arguments_and_small_buffers_are_refused);
    return UNITY_END();
}
