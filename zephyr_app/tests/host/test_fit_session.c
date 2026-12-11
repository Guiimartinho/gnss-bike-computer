/**
 * @file test_fit_session.c
 * @brief The FIT file of one ride: what goes in, when, and only once
 *
 * The session (`model/fit_session.c`) writes through a sink; here the sink
 * is a buffer that can be told to fail, so every path of the file is seen:
 * the open, the points, the pauses, the laps, the end, and a card that
 * stops taking bytes half way.
 *
 * The defect this module was written for: the storage service wrote "the
 * last lap the model closed" at the end of every file, and when a ride
 * ended right after a lap closed (an automatic lap, or a lap by hand just
 * before the end) the open lap was empty, `activity_finish()` left it open,
 * and the file got the previous lap a second time.
 */

#include <string.h>

#include "unity.h"

#include "fit_walk.h"
#include "model/fit_encode.h"
#include "model/fit_session.h"

#define FILE_MAX    (64U * 1024U)

/** 21/09/2026, 09:00 UTC in FIT time */
static uint32_t t0;
static uint8_t file[FILE_MAX];
static size_t len;
static int appends_left;        /**< appends before the card fails; -1 never */
static bool head_fails;
static unsigned int head_writes;
static unsigned int syncs;      /**< syncs the session asked for */
static unsigned int heads_at_sync; /**< header writes before the last sync */
static bool sync_fails;
static int ctx_marker;
static struct fit_session s;

static bool ram_append(void *ctx, const uint8_t *buf, size_t n)
{
    TEST_ASSERT_EQUAL_PTR(&ctx_marker, ctx);
    if (appends_left == 0) {
        return false;
    }
    if (appends_left > 0) {
        appends_left--;
    }
    TEST_ASSERT_TRUE_MESSAGE((len + n) <= FILE_MAX, "the test file is too small");
    (void)memcpy(&file[len], buf, n);
    len += n;

    return true;
}

static bool ram_overwrite_head(void *ctx, const uint8_t *buf, size_t n)
{
    TEST_ASSERT_EQUAL_PTR(&ctx_marker, ctx);
    head_writes++;
    if (head_fails) {
        return false;
    }
    TEST_ASSERT_TRUE_MESSAGE(n <= len, "a header longer than the file");
    (void)memcpy(file, buf, n);

    return true;
}

static bool ram_sync(void *ctx)
{
    TEST_ASSERT_EQUAL_PTR(&ctx_marker, ctx);
    syncs++;
    heads_at_sync = head_writes;

    return !sync_fails;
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
    appends_left = -1;
    head_fails = false;
    head_writes = 0U;
    syncs = 0U;
    heads_at_sync = 0U;
    sync_fails = false;
    fit_session_init(&s, &sink, &ctx_marker);
}

void tearDown(void) {}

/** The ride as the model would send it: lap_m tells the laps apart */
static struct fit_session_ride ride(uint16_t laps, bool running, float lap_m, uint32_t t)
{
    struct fit_session_ride r;

    (void)memset(&r, 0, sizeof(r));
    r.ride.start_time = t0;
    r.ride.end_time = t0 + t;
    r.ride.elapsed_ms = t * 1000U;
    r.ride.timer_ms = t * 1000U;
    r.ride.dist_m = 5000.0f;
    r.lap.start_time = t0;
    r.lap.end_time = t0 + t;
    r.lap.elapsed_ms = 1000U;
    r.lap.timer_ms = 1000U;
    r.lap.dist_m = lap_m;
    r.laps = laps;
    r.running = running;

    return r;
}

static void point(uint32_t t)
{
    struct fit_record r = {
        .time = t0 + t,
        .lat_semi = fit_semicircles(48.6921f),
        .lon_semi = fit_semicircles(6.1844f),
        .alt_m = 212.0f,
        .dist_m = (float)t * 8.0f,
        .speed_kmh = 28.8f,
        .power_w = 180,
        .hr_bpm = 140U,
        .cadence_rpm = 88U,
        .temp_c = INT8_MIN,
    };

    TEST_ASSERT_TRUE(fit_session_point(&s, &r));
}

static void walk(struct fit_walk *w)
{
    fit_walk(file, len, w);
}

static uint16_t session_num_laps(const struct fit_walk *w)
{
    /* header, message_index, then num_laps 39 bytes into the session */
    return fit_walk_rd16(file, w->session_at + 1U + 2U + 39U);
}

/* ---- the open --------------------------------------------------------- */

static void test_the_open_writes_the_header_the_file_id_and_the_timer_start(void)
{
    TEST_ASSERT_FALSE(fit_session_is_open(&s));
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    TEST_ASSERT_TRUE(fit_session_is_open(&s));

    TEST_ASSERT_EQUAL_UINT8(FIT_HEADER_LEN, file[0]);
    TEST_ASSERT_EQUAL_UINT8('.', file[8]);
    /* the size stays zero until the end */
    TEST_ASSERT_EQUAL_UINT32(0U, fit_walk_rd32(file, 4U));
    TEST_ASSERT_TRUE(len > FIT_HEADER_LEN);
}

static void test_a_point_with_no_date_opens_nothing(void)
{
    TEST_ASSERT_FALSE(fit_session_begin(&s, 0U, 0U));
    TEST_ASSERT_FALSE(fit_session_is_open(&s));
    TEST_ASSERT_EQUAL_size_t(0U, len);
}

static void test_a_session_without_a_whole_sink_opens_nothing(void)
{
    static const struct fit_sink no_head = {.append = ram_append, .overwrite_head = NULL};
    static const struct fit_sink no_append = {.append = NULL, .overwrite_head = ram_overwrite_head};

    fit_session_init(&s, NULL, &ctx_marker);
    TEST_ASSERT_FALSE(fit_session_begin(&s, t0, 0U));
    fit_session_init(&s, &no_head, &ctx_marker);
    TEST_ASSERT_FALSE(fit_session_begin(&s, t0, 0U));
    fit_session_init(&s, &no_append, &ctx_marker);
    TEST_ASSERT_FALSE(fit_session_begin(&s, t0, 0U));
    TEST_ASSERT_FALSE(fit_session_is_open(&s));
    TEST_ASSERT_EQUAL_size_t(0U, len);
}

static void test_null_arguments_are_refused(void)
{
    struct fit_session_ride r = ride(0U, true, 0.0f, 1U);
    struct fit_record rec = {.time = t0};

    fit_session_init(NULL, &sink, &ctx_marker);
    TEST_ASSERT_FALSE(fit_session_begin(NULL, t0, 0U));
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    TEST_ASSERT_FALSE(fit_session_point(NULL, &rec));
    TEST_ASSERT_FALSE(fit_session_point(&s, NULL));
    TEST_ASSERT_FALSE(fit_session_update(NULL, &r));
    TEST_ASSERT_FALSE(fit_session_update(&s, NULL));
    TEST_ASSERT_FALSE(fit_session_end(NULL, &r));
    TEST_ASSERT_FALSE(fit_session_end(&s, NULL));
    TEST_ASSERT_FALSE(fit_session_is_open(NULL));
    /* none of that touched the open file */
    TEST_ASSERT_TRUE(fit_session_is_open(&s));
}

static void test_nothing_is_written_without_an_open_file(void)
{
    struct fit_session_ride idle = ride(0U, false, 0.0f, 1U);
    struct fit_session_ride r = ride(1U, true, 1000.0f, 1U);
    struct fit_record rec = {.time = t0};

    /* nothing to write is still no file: the answer is false all the same */
    TEST_ASSERT_FALSE(fit_session_update(&s, &idle));
    TEST_ASSERT_FALSE(fit_session_point(&s, &rec));
    TEST_ASSERT_FALSE(fit_session_update(&s, &r));
    TEST_ASSERT_FALSE(fit_session_end(&s, &r));
    TEST_ASSERT_EQUAL_size_t(0U, len);
    TEST_ASSERT_EQUAL_UINT(0U, head_writes);
}

/* ---- the laps --------------------------------------------------------- */

static void test_a_lap_goes_in_once_when_the_count_passes(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    point(1U);

    struct fit_session_ride r = ride(1U, true, 1000.0f, 1U);

    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    /* the same count again, as every epoch after the lap sends it */
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    point(2U);
    r = ride(2U, true, 2000.0f, 2U);
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    /* the ride ends with an empty open lap: the count stays at two */
    TEST_ASSERT_TRUE(fit_session_end(&s, &r));

    struct fit_walk w;

    walk(&w);
    TEST_ASSERT_EQUAL_UINT(2U, w.laps);
    TEST_ASSERT_EQUAL_UINT32(100000UL, w.lap_cm[0]);
    TEST_ASSERT_EQUAL_UINT32(200000UL, w.lap_cm[1]);
    TEST_ASSERT_EQUAL_UINT(1U, w.sessions);
    TEST_ASSERT_EQUAL_UINT16(2U, session_num_laps(&w));
}

static void test_the_end_right_after_a_lap_repeats_nothing(void)
{
    /*
     * The defect: a lap closes, the ride ends at once, the open lap is
     * empty and stays open, and the totals of the last closed lap come
     * with the end. The file used to get that lap twice.
     */
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    point(1U);

    struct fit_session_ride r = ride(1U, true, 1000.0f, 1U);

    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    TEST_ASSERT_TRUE(fit_session_end(&s, &r));

    struct fit_walk w;

    walk(&w);
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);
    TEST_ASSERT_EQUAL_UINT16(1U, session_num_laps(&w));
}

static void test_the_end_takes_the_lap_it_closed(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    point(1U);

    struct fit_session_ride r = ride(1U, true, 1000.0f, 1U);

    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    point(2U);
    /* the end closed the open lap: 500 m of it */
    r = ride(2U, true, 500.0f, 2U);
    TEST_ASSERT_TRUE(fit_session_end(&s, &r));

    struct fit_walk w;

    walk(&w);
    TEST_ASSERT_EQUAL_UINT(2U, w.laps);
    TEST_ASSERT_EQUAL_UINT32(100000UL, w.lap_cm[0]);
    TEST_ASSERT_EQUAL_UINT32(50000UL, w.lap_cm[1]);
}

static void test_a_ride_of_one_lap_ends_with_that_lap(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    point(1U);

    struct fit_session_ride r = ride(0U, true, 0.0f, 1U);

    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    /* activity_finish() always closes the first lap */
    r = ride(1U, true, 8.0f, 1U);
    TEST_ASSERT_TRUE(fit_session_end(&s, &r));

    struct fit_walk w;

    walk(&w);
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);
    TEST_ASSERT_EQUAL_UINT32(800UL, w.lap_cm[0]);
}

static void test_a_file_opened_mid_ride_takes_only_the_laps_after_it(void)
{
    /* the card came back from the PC with three laps already closed */
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 3U));
    point(1U);

    struct fit_session_ride r = ride(3U, true, 3000.0f, 1U);

    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    r = ride(4U, true, 4000.0f, 2U);
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    TEST_ASSERT_TRUE(fit_session_end(&s, &r));

    struct fit_walk w;

    walk(&w);
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);
    TEST_ASSERT_EQUAL_UINT32(400000UL, w.lap_cm[0]);
}

static void test_a_count_that_goes_down_starts_over_without_a_lap(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 2U));

    struct fit_session_ride r = ride(0U, true, 0.0f, 1U);

    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    r = ride(1U, true, 1000.0f, 2U);
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    TEST_ASSERT_TRUE(fit_session_end(&s, &r));

    struct fit_walk w;

    walk(&w);
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);
    TEST_ASSERT_EQUAL_UINT32(100000UL, w.lap_cm[0]);
}

static void test_the_card_leaving_before_the_end_adds_no_lap(void)
{
    /*
     * The card gate closes the file with the last message when the ride
     * does not close in time: that message carries the count of laps the
     * file already has, so the end writes no lap.
     */
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));

    struct fit_session_ride r = ride(1U, true, 1000.0f, 1U);

    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    point(2U);
    TEST_ASSERT_TRUE(fit_session_end(&s, &r));

    struct fit_walk w;

    walk(&w);
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);
    TEST_ASSERT_EQUAL_UINT(1U, w.sessions);
}

static void test_the_card_leaving_before_any_lap_writes_the_ride_as_one(void)
{
    /*
     * The gate's last message, before any lap closed: the file still gets
     * the one lap the session counts, the whole ride.
     */
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    point(1U);

    struct fit_session_ride r = ride(0U, true, 0.0f, 2U);

    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    point(2U);
    TEST_ASSERT_TRUE(fit_session_end(&s, &r));

    struct fit_walk w;

    walk(&w);
    TEST_ASSERT_EQUAL_UINT16(fit_crc(0U, file, len - 2U), fit_walk_rd16(file, len - 2U));
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);
    TEST_ASSERT_EQUAL_UINT32(500000UL, w.lap_cm[0]);
    TEST_ASSERT_EQUAL_UINT16(1U, session_num_laps(&w));
}

/* ---- the timer -------------------------------------------------------- */

static void test_pauses_become_timer_events(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));     /* start */

    struct fit_session_ride r = ride(0U, true, 0.0f, 1U);

    TEST_ASSERT_TRUE(fit_session_update(&s, &r));        /* no change */
    r = ride(0U, false, 0.0f, 2U);
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));        /* stop */
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));        /* still stopped */
    r = ride(0U, true, 0.0f, 3U);
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));        /* start */
    r = ride(1U, true, 10.0f, 4U);
    TEST_ASSERT_TRUE(fit_session_end(&s, &r));           /* stop */
    /* the file ends with the timer stopped, whatever the ride said */
    TEST_ASSERT_FALSE(s.running);

    struct fit_walk w;

    walk(&w);
    TEST_ASSERT_EQUAL_UINT(4U, w.events);
}

/* ---- the end ---------------------------------------------------------- */

static void test_the_end_writes_the_size_into_the_header(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    for (uint32_t t = 1U; t <= 30U; t++) {
        point(t);
    }

    struct fit_session_ride r = ride(1U, true, 240.0f, 30U);

    TEST_ASSERT_TRUE(fit_session_end(&s, &r));
    TEST_ASSERT_FALSE(fit_session_is_open(&s));
    TEST_ASSERT_EQUAL_UINT(1U, head_writes);

    /* the size, the CRC of the header and the CRC of the file */
    TEST_ASSERT_EQUAL_UINT32((uint32_t)(len - FIT_HEADER_LEN - 2U), fit_walk_rd32(file, 4U));
    TEST_ASSERT_EQUAL_UINT16(fit_crc(0U, file, 12U), fit_walk_rd16(file, 12U));
    TEST_ASSERT_EQUAL_UINT16(fit_crc(0U, file, len - 2U), fit_walk_rd16(file, len - 2U));

    struct fit_walk w;

    walk(&w);
    TEST_ASSERT_EQUAL_UINT(30U, w.records);
    TEST_ASSERT_EQUAL_UINT(1U, w.sessions);
}

static void test_a_second_end_writes_nothing(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));

    struct fit_session_ride r = ride(1U, true, 10.0f, 1U);

    TEST_ASSERT_TRUE(fit_session_end(&s, &r));

    size_t closed = len;

    TEST_ASSERT_FALSE(fit_session_end(&s, &r));
    TEST_ASSERT_EQUAL_size_t(closed, len);
    TEST_ASSERT_EQUAL_UINT(1U, head_writes);
}

/* ---- a card that stops taking bytes ----------------------------------- */

static void test_a_failed_open_leaves_no_file_open(void)
{
    appends_left = 1;       /* the header goes, the file_id does not */
    TEST_ASSERT_FALSE(fit_session_begin(&s, t0, 0U));
    TEST_ASSERT_FALSE(fit_session_is_open(&s));
}

static void test_a_failed_point_stops_the_file(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    appends_left = 0;

    struct fit_record rec = {.time = t0 + 1U};

    TEST_ASSERT_FALSE(fit_session_point(&s, &rec));
    TEST_ASSERT_FALSE(fit_session_is_open(&s));

    /* and nothing after it reaches the card */
    size_t stopped = len;
    struct fit_session_ride r = ride(1U, false, 10.0f, 1U);

    appends_left = -1;
    TEST_ASSERT_FALSE(fit_session_point(&s, &rec));
    TEST_ASSERT_FALSE(fit_session_update(&s, &r));
    TEST_ASSERT_FALSE(fit_session_end(&s, &r));
    TEST_ASSERT_EQUAL_size_t(stopped, len);
    TEST_ASSERT_EQUAL_UINT(0U, head_writes);
}

static void test_a_failed_timer_event_stops_the_file(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    appends_left = 0;

    struct fit_session_ride r = ride(1U, false, 10.0f, 1U);

    /* the pause fails before the lap is looked at */
    TEST_ASSERT_FALSE(fit_session_update(&s, &r));
    TEST_ASSERT_FALSE(fit_session_is_open(&s));
}

static void test_a_failed_lap_stops_the_file(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    appends_left = 0;

    struct fit_session_ride r = ride(1U, true, 10.0f, 1U);

    TEST_ASSERT_FALSE(fit_session_update(&s, &r));
    TEST_ASSERT_FALSE(fit_session_is_open(&s));
}

static void test_an_end_that_fails_still_closes_the_file(void)
{
    struct fit_session_ride r = ride(1U, true, 10.0f, 1U);

    /* the timer stop fails: no lap, no session, no header */
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    appends_left = 0;
    TEST_ASSERT_FALSE(fit_session_end(&s, &r));
    TEST_ASSERT_FALSE(fit_session_is_open(&s));
    TEST_ASSERT_EQUAL_UINT(0U, head_writes);

    /* the stop and the lap go, the session does not */
    setUp();
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    appends_left = 2;
    TEST_ASSERT_FALSE(fit_session_end(&s, &r));
    TEST_ASSERT_FALSE(fit_session_is_open(&s));
    TEST_ASSERT_EQUAL_UINT(0U, head_writes);

    /* everything goes but the header */
    setUp();
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    head_fails = true;
    TEST_ASSERT_FALSE(fit_session_end(&s, &r));
    TEST_ASSERT_FALSE(fit_session_is_open(&s));
    TEST_ASSERT_EQUAL_UINT(1U, head_writes);
}

static void test_a_new_file_starts_clean_after_the_last_one(void)
{
    struct fit_session_ride r = ride(2U, true, 2000.0f, 1U);

    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    TEST_ASSERT_TRUE(fit_session_end(&s, &r));

    /* the storage ties the session again for each file */
    (void)memset(file, 0, sizeof(file));
    len = 0U;
    head_writes = 0U;
    fit_session_init(&s, &sink, &ctx_marker);
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0 + 100U, 0U));
    r = ride(1U, true, 700.0f, 101U);
    TEST_ASSERT_TRUE(fit_session_end(&s, &r));

    struct fit_walk w;

    walk(&w);
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);
    TEST_ASSERT_EQUAL_UINT32(70000UL, w.lap_cm[0]);
    TEST_ASSERT_EQUAL_UINT16(1U, session_num_laps(&w));
}

static void test_tying_the_session_again_leaves_no_file_open(void)
{
    /* nothing of the file before reaches the next one */
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 4U));
    fit_session_init(&s, &sink, &ctx_marker);
    TEST_ASSERT_FALSE(fit_session_is_open(&s));
    TEST_ASSERT_EQUAL_UINT16(0U, s.laps_out);
    TEST_ASSERT_FALSE(s.running);
}

/** Points at t0 + from ... t0 + to, one a second; each must go in */
static void points(uint32_t from, uint32_t to)
{
    for (uint32_t t = from; t <= to; t++) {
        struct fit_record rec = {.time = t0 + t};

        TEST_ASSERT_TRUE(fit_session_point(&s, &rec));
    }
}

static void test_the_file_is_synced_every_five_minutes(void)
{
    /* a power cut loses at most five minutes; the period is written as a
     * number here, so a change of the constant shows */
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    points(1U, 299U);
    TEST_ASSERT_EQUAL_UINT(0U, syncs);
    points(300U, 300U);
    TEST_ASSERT_EQUAL_UINT(1U, syncs);
    points(301U, 599U);
    TEST_ASSERT_EQUAL_UINT(1U, syncs);
    points(600U, 600U);
    TEST_ASSERT_EQUAL_UINT(2U, syncs);
}

static void test_a_lap_syncs_the_file_and_starts_the_period_again(void)
{
    struct fit_session_ride r = ride(1U, true, 1000.0f, 100U);

    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    points(1U, 100U);
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    TEST_ASSERT_EQUAL_UINT(1U, syncs);
    /* the same count again writes no lap and asks for nothing */
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    TEST_ASSERT_EQUAL_UINT(1U, syncs);
    points(101U, 399U);
    TEST_ASSERT_EQUAL_UINT(1U, syncs);
    points(400U, 400U);
    TEST_ASSERT_EQUAL_UINT(2U, syncs);
}

static void test_a_pause_asks_for_no_sync_and_the_end_for_one_before_its_header(void)
{
    /* a pause is one event; the end syncs once, after its last byte */
    struct fit_session_ride paused = ride(0U, false, 0.0f, 10U);
    struct fit_session_ride last = ride(1U, false, 1000.0f, 20U);

    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    points(1U, 10U);
    TEST_ASSERT_TRUE(fit_session_update(&s, &paused));
    TEST_ASSERT_EQUAL_UINT(0U, syncs);
    TEST_ASSERT_TRUE(fit_session_end(&s, &last));   /* with the lap the end closed */
    TEST_ASSERT_EQUAL_UINT(1U, syncs);
    /* the whole end was on the card, and the header had not changed yet */
    TEST_ASSERT_EQUAL_UINT(0U, heads_at_sync);
    TEST_ASSERT_EQUAL_UINT(1U, head_writes);

    struct fit_walk w;

    fit_walk(file, len, &w);
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);
}

static void test_a_failed_sync_keeps_the_file_and_waits_a_period(void)
{
    sync_fails = true;
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    points(1U, 300U);
    TEST_ASSERT_EQUAL_UINT(1U, syncs);
    TEST_ASSERT_TRUE(fit_session_is_open(&s));
    points(301U, 599U);
    TEST_ASSERT_EQUAL_UINT(1U, syncs);      /* not at every point */
    points(600U, 600U);
    TEST_ASSERT_EQUAL_UINT(2U, syncs);
}

static void test_a_clock_that_goes_back_starts_the_period_again(void)
{
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    points(1U, 300U);                       /* the first sync, at 300 */
    TEST_ASSERT_EQUAL_UINT(1U, syncs);
    points(250U, 549U);                     /* back 50 s: the period starts at 250 */
    TEST_ASSERT_EQUAL_UINT(1U, syncs);
    points(550U, 550U);
    TEST_ASSERT_EQUAL_UINT(2U, syncs);
}

static void test_a_failed_sync_at_the_end_keeps_the_header_of_the_start(void)
{
    struct fit_session_ride last = ride(1U, false, 1000.0f, 20U);

    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    points(1U, 20U);
    sync_fails = true;
    TEST_ASSERT_FALSE(fit_session_end(&s, &last));
    TEST_ASSERT_FALSE(fit_session_is_open(&s));
    /* the size of the start, zero: the next mount closes the file */
    TEST_ASSERT_EQUAL_UINT(0U, head_writes);
    TEST_ASSERT_EQUAL_UINT32(0U, fit_walk_rd32(file, 4U));

    struct fit_walk w;

    fit_walk(file, len, &w);
    TEST_ASSERT_EQUAL_UINT(1U, w.sessions);
}

static void test_a_point_without_a_date_leaves_the_period_alone(void)
{
    struct fit_record no_date = {.time = 0U};

    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    points(1U, 200U);
    TEST_ASSERT_TRUE(fit_session_point(&s, &no_date));
    points(201U, 299U);
    TEST_ASSERT_EQUAL_UINT(0U, syncs);
    points(300U, 300U);
    TEST_ASSERT_EQUAL_UINT(1U, syncs);
}

static void test_a_point_that_failed_asks_for_no_sync(void)
{
    struct fit_record late = {.time = 0U};

    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    points(1U, 299U);
    late.time = t0 + 300U;
    appends_left = 0;
    TEST_ASSERT_FALSE(fit_session_point(&s, &late));
    TEST_ASSERT_EQUAL_UINT(0U, syncs);
}

static void test_a_sink_without_sync_still_writes_the_file(void)
{
    static const struct fit_sink no_sync = {
        .append = ram_append, .overwrite_head = ram_overwrite_head, .sync = NULL};
    struct fit_session_ride r = ride(1U, true, 1000.0f, 600U);

    fit_session_init(&s, &no_sync, &ctx_marker);
    TEST_ASSERT_TRUE(fit_session_begin(&s, t0, 0U));
    points(1U, 600U);
    TEST_ASSERT_TRUE(fit_session_update(&s, &r));
    TEST_ASSERT_TRUE(fit_session_end(&s, &r));
    TEST_ASSERT_EQUAL_UINT(0U, syncs);

    struct fit_walk w;

    fit_walk(file, len, &w);
    TEST_ASSERT_EQUAL_UINT(600U, w.records);
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_the_open_writes_the_header_the_file_id_and_the_timer_start);
    RUN_TEST(test_a_point_with_no_date_opens_nothing);
    RUN_TEST(test_a_session_without_a_whole_sink_opens_nothing);
    RUN_TEST(test_null_arguments_are_refused);
    RUN_TEST(test_nothing_is_written_without_an_open_file);
    RUN_TEST(test_a_lap_goes_in_once_when_the_count_passes);
    RUN_TEST(test_the_end_right_after_a_lap_repeats_nothing);
    RUN_TEST(test_the_end_takes_the_lap_it_closed);
    RUN_TEST(test_a_ride_of_one_lap_ends_with_that_lap);
    RUN_TEST(test_a_file_opened_mid_ride_takes_only_the_laps_after_it);
    RUN_TEST(test_a_count_that_goes_down_starts_over_without_a_lap);
    RUN_TEST(test_the_card_leaving_before_the_end_adds_no_lap);
    RUN_TEST(test_the_card_leaving_before_any_lap_writes_the_ride_as_one);
    RUN_TEST(test_pauses_become_timer_events);
    RUN_TEST(test_the_end_writes_the_size_into_the_header);
    RUN_TEST(test_a_second_end_writes_nothing);
    RUN_TEST(test_a_failed_open_leaves_no_file_open);
    RUN_TEST(test_a_failed_point_stops_the_file);
    RUN_TEST(test_a_failed_timer_event_stops_the_file);
    RUN_TEST(test_a_failed_lap_stops_the_file);
    RUN_TEST(test_an_end_that_fails_still_closes_the_file);
    RUN_TEST(test_a_new_file_starts_clean_after_the_last_one);
    RUN_TEST(test_tying_the_session_again_leaves_no_file_open);
    RUN_TEST(test_the_file_is_synced_every_five_minutes);
    RUN_TEST(test_a_lap_syncs_the_file_and_starts_the_period_again);
    RUN_TEST(test_a_pause_asks_for_no_sync_and_the_end_for_one_before_its_header);
    RUN_TEST(test_a_failed_sync_at_the_end_keeps_the_header_of_the_start);
    RUN_TEST(test_a_failed_sync_keeps_the_file_and_waits_a_period);
    RUN_TEST(test_a_clock_that_goes_back_starts_the_period_again);
    RUN_TEST(test_a_point_without_a_date_leaves_the_period_alone);
    RUN_TEST(test_a_point_that_failed_asks_for_no_sync);
    RUN_TEST(test_a_sink_without_sync_still_writes_the_file);

    return UNITY_END();
}
