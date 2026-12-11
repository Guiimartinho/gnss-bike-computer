/**
 * @file test_e2e_activity.c
 * @brief A whole ride, from the model to the FIT file on the card
 *
 * The modules of the ride together, the way the firmware runs them:
 * `model/activity.c` takes one sample per second from the model,
 * `model/fit_session.c` decides what goes in the file and when, and
 * `model/fit_encode.c` builds the bytes the storage service writes. Each has
 * its own tests; this one checks that the chain makes an activity a reader
 * would accept, with the numbers a rider would recognise, and that every
 * lap the model closes is in the file once.
 *
 * The ride is the one the legacy was measured on: out of Nancy, a climb, a
 * traffic light, a descent and a sprint, an hour and a bit in all. One more
 * ride starts after a crash: the model takes back what was ridden before
 * it, and none of that may reach the new file.
 */

#include <math.h>
#include <string.h>

#include "unity.h"

#include "fit_walk.h"
#include "model/activity.h"
#include "model/fit_encode.h"
#include "model/fit_repair.h"
#include "model/fit_session.h"

/* an hour at one point a second, with room to spare */
#define FILE_MAX    (140U * 1024U)

static struct activity act;
static struct fit_session ses;
static uint8_t *file;
static size_t len;

/* what the ride looked like, for the assertions at the end */
static unsigned int seconds;
static unsigned int records;
static unsigned int timer_events;

static uint8_t backing[FILE_MAX];

/* the card at each sync: where the directory would have the file end */
#define SYNCS_MAX   32U
static unsigned int syncs;
static size_t sync_len[SYNCS_MAX];
static unsigned int sync_records[SYNCS_MAX];
static uint16_t sync_laps[SYNCS_MAX];
static float sync_dist_m[SYNCS_MAX];
/** The header while the file was open: the end writes the real one over it */
static uint8_t open_head[FIT_HEADER_LEN];

/** The card, as the storage service writes it */
static bool card_append(void *ctx, const uint8_t *buf, size_t n)
{
    (void)ctx;
    TEST_ASSERT_TRUE_MESSAGE((len + n) <= FILE_MAX, "the ride did not fit the buffer");
    (void)memcpy(&file[len], buf, n);
    len += n;

    return true;
}

/** The seek back to zero and the header written over the first bytes */
static bool card_overwrite_head(void *ctx, const uint8_t *buf, size_t n)
{
    (void)ctx;
    TEST_ASSERT_EQUAL_size_t(FIT_HEADER_LEN, n);
    (void)memcpy(file, buf, n);

    return true;
}

/** The sync of the storage service: here, what a power cut would leave */
static bool card_sync(void *ctx)
{
    (void)ctx;
    TEST_ASSERT_TRUE(syncs < SYNCS_MAX);
    if (syncs == 0U) {
        (void)memcpy(open_head, file, sizeof(open_head));
    }
    sync_len[syncs] = len;
    sync_records[syncs] = records;
    sync_laps[syncs] = act.laps;
    sync_dist_m[syncs] = act.ride.dist_m;
    syncs++;

    return true;
}

static const struct fit_sink card = {
    .append = card_append,
    .overwrite_head = card_overwrite_head,
    .sync = card_sync,
};

void setUp(void)
{
    file = backing;
    len = 0U;
    seconds = 0U;
    records = 0U;
    timer_events = 0U;
    syncs = 0U;
    (void)memset(backing, 0, sizeof(backing));
}

void tearDown(void) {}

/** The compact totals the channel carries, as the encoder wants them */
static void totals_of(struct fit_totals *out, const struct activity_totals *t)
{
    (void)memset(out, 0, sizeof(*out));
    out->start_time = t->start_time;
    out->end_time = t->end_time;
    out->elapsed_ms = t->elapsed_ms;
    out->timer_ms = t->timer_ms;
    out->dist_m = t->dist_m;
    out->ascent_m = t->ascent_m;
    out->descent_m = t->descent_m;
    out->avg_speed_kmh = activity_avg_speed(t);
    out->max_speed_kmh = t->max_speed_kmh;
    out->avg_power_w = activity_avg_power(t);
    out->max_power_w = t->max_power_w;
    out->calories_kcal = activity_calories(t);
    out->avg_hr_bpm = activity_avg_hr(t);
    out->max_hr_bpm = t->max_hr_bpm;
    out->avg_cadence_rpm = activity_avg_cadence(t);
}

/** The message of the model, as the storage service hands it to the session */
static void ride_of(struct fit_session_ride *r)
{
    totals_of(&r->ride, activity_ride(&act));
    totals_of(&r->lap, activity_lap(&act));
    r->laps = act.laps;
    r->running = act.running;
}

/* the ride as the model would publish it, second by second */
static uint32_t now;
static float dist_m;
static float climb_m;
static float alt_m;
static bool running_before;

/** One second of riding: the model, then the activity, then the file */
static void tick(float kmh, float dalt, int16_t power, uint8_t hr, uint8_t cad)
{
    now++;
    seconds++;
    dist_m += kmh / 3.6f;
    alt_m += dalt;
    if (dalt > 0.0f) {
        climb_m += dalt;
    }

    struct activity_sample s = {
        .time = now,
        .speed_kmh = kmh,
        .dist_m = dist_m,
        .climb_m = climb_m,
        .alt_m = alt_m,
        .power_w = power,
        .hr_bpm = hr,
        .cadence_rpm = cad,
    };

    /* the model updates the ride before it publishes the point, which
     * carries the distance of the ride and not its own */
    (void)activity_update(&act, &s, 1000U);

    /* the storage writes the record of the epoch before the activity
     * message, so a lap lands after the records that belong to it */
    struct fit_record r = {
        .time = now,
        .lat_semi = fit_semicircles(48.6921f + (dist_m * 0.0000090f)),
        .lon_semi = fit_semicircles(6.1844f),
        .alt_m = alt_m,
        .dist_m = activity_ride(&act)->dist_m,
        .speed_kmh = kmh,
        .power_w = power,
        .hr_bpm = hr,
        .cadence_rpm = cad,
        .temp_c = 18,
    };

    /* counted first: the sync inside the point sees it on the card */
    records++;
    TEST_ASSERT_TRUE(fit_session_point(&ses, &r));

    /* what a reader should find, counted from the model and not the file */
    if (act.running != running_before) {
        running_before = act.running;
        timer_events++;
    }

    struct fit_session_ride fr;

    ride_of(&fr);
    TEST_ASSERT_TRUE(fit_session_update(&ses, &fr));
}

/** Open the ride: the file header, the file_id and the timer start */
static void ride_begin(uint32_t autolap_m)
{
    now = fit_time_from_date(210926U, 32400U);  /* 21/09/2026, 09:00 UTC */
    dist_m = 0.0f;
    climb_m = 0.0f;
    alt_m = 212.0f;

    activity_init(&act, autolap_m, true);
    running_before = act.running;

    fit_session_init(&ses, &card, NULL);
    TEST_ASSERT_TRUE(fit_session_begin(&ses, now, act.laps));
    timer_events++;

    /* the first sample only sets the starting point */
    struct activity_sample s = {.time = now, .alt_m = alt_m};

    (void)activity_update(&act, &s, 1000U);
}

/** Close it as the storage service does, header last */
static void ride_end(void)
{
    activity_finish(&act);

    struct fit_session_ride fr;

    ride_of(&fr);
    TEST_ASSERT_TRUE(fit_session_end(&ses, &fr));
    timer_events++;
}

/**
 * The model takes back the ride a crash cut (`attitude.c`, FDIR): its
 * distance and climb jump in one epoch, and it tells the activity, as the
 * model service does on the notice of the attitude.
 */
static void crash_restore(float ridden_m, float climbed_m)
{
    dist_m += ridden_m;
    climb_m += climbed_m;
    activity_rebase(&act, dist_m, climb_m);
}

/** The whole ride, once, so several tests read the same file */
static void a_ride_out_of_nancy(uint32_t autolap_m)
{
    ride_begin(autolap_m);

    /* ten minutes of flat, 30 km/h */
    for (unsigned int i = 0U; i < 600U; i++) {
        tick(30.0f, 0.0f, 180, 145U, 88U);
    }
    /* twelve minutes of climb, 12 km/h, 400 m of it */
    for (unsigned int i = 0U; i < 720U; i++) {
        tick(12.0f, 400.0f / 720.0f, 260, 168U, 72U);
    }
    /* three minutes at a traffic light */
    for (unsigned int i = 0U; i < 180U; i++) {
        tick(0.0f, 0.0f, 0, 110U, 0U);
    }
    /* eight minutes of descent, 55 km/h, and the 400 m back */
    for (unsigned int i = 0U; i < 480U; i++) {
        tick(55.0f, -400.0f / 480.0f, 0, 132U, 0U);
    }
    /* a two-minute sprint home */
    for (unsigned int i = 0U; i < 120U; i++) {
        tick(42.0f, 0.0f, 420, 178U, 102U);
    }

    ride_end();
}

static void test_the_file_a_reader_gets_is_whole(void)
{
    a_ride_out_of_nancy(0U);

    struct fit_walk w;

    fit_walk(file, len, &w);

    /* one record per second of the ride, whatever the timer did */
    TEST_ASSERT_EQUAL_UINT(seconds, w.records);
    TEST_ASSERT_EQUAL_UINT(2100U, w.records);
    /* one lap, because no automatic lap was asked for */
    TEST_ASSERT_EQUAL_UINT(1U, w.laps);
    TEST_ASSERT_EQUAL_UINT(act.laps, w.laps);
    TEST_ASSERT_EQUAL_UINT(1U, w.sessions);
    /* start, the pause at the light, the resume, and the stop at the end */
    TEST_ASSERT_EQUAL_UINT(4U, w.events);
    TEST_ASSERT_EQUAL_UINT(timer_events, w.events);

    /* the header and the CRC are what a reader checks first */
    TEST_ASSERT_EQUAL_UINT8(FIT_HEADER_LEN, file[0]);
    TEST_ASSERT_EQUAL_UINT8('.', file[8]);
    TEST_ASSERT_EQUAL_UINT32((uint32_t)(len - FIT_HEADER_LEN - 2U), fit_walk_rd32(file, 4U));
    TEST_ASSERT_EQUAL_UINT16(fit_crc(0U, file, 12U), fit_walk_rd16(file, 12U));
    TEST_ASSERT_EQUAL_UINT16(fit_crc(0U, file, len - 2U), fit_walk_rd16(file, len - 2U));
}

static void test_the_numbers_of_the_ride_are_the_ones_a_rider_would_see(void)
{
    a_ride_out_of_nancy(0U);

    const struct activity_totals *t = activity_ride(&act);

    /* 5 km flat + 2,4 km of climb + 7,33 km of descent + 1,4 km of sprint */
    TEST_ASSERT_FLOAT_WITHIN(60.0f, 16133.0f, t->dist_m);
    /* the three minutes at the light are out of the moving time, less the
     * three seconds it takes the timer to notice */
    TEST_ASSERT_EQUAL_UINT32(2100U * 1000U, t->elapsed_ms);
    TEST_ASSERT_UINT32_WITHIN(2000U, (2100U - 180U + 3U) * 1000U, t->timer_ms);
    /* 400 m up and 400 m down, less the dead band of the last step */
    TEST_ASSERT_FLOAT_WITHIN(5.0f, 400.0f, t->ascent_m);
    TEST_ASSERT_FLOAT_WITHIN(5.0f, 400.0f, t->descent_m);
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 55.0f, t->max_speed_kmh);
    TEST_ASSERT_EQUAL_UINT16(420U, t->max_power_w);
    TEST_ASSERT_EQUAL_UINT8(178U, t->max_hr_bpm);

    /* the average is of the ride, not of the wait: over the wall clock it
     * would be 27,7 km/h, and over the moving time it is 30,3 */
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 30.3f, activity_avg_speed(t));
}

static void test_the_session_in_the_file_carries_those_same_numbers(void)
{
    a_ride_out_of_nancy(0U);

    struct fit_walk w;

    fit_walk(file, len, &w);
    TEST_ASSERT_TRUE_MESSAGE(w.session_at != 0U, "no session in the file");

    /* header, message_index, timestamp, start_time, elapsed, timer, dist */
    size_t d = w.session_at + 1U + 2U;

    TEST_ASSERT_EQUAL_UINT32(2100U * 1000U, fit_walk_rd32(file, d + 8U));      /* elapsed, ms */
    TEST_ASSERT_UINT32_WITHIN(2000U, 1923U * 1000U, fit_walk_rd32(file, d + 12U));  /* timer, ms */
    /* the distance in centimetres, as the format keeps it */
    TEST_ASSERT_UINT32_WITHIN(6000U, 1613300UL, fit_walk_rd32(file, d + 16U));
    /*
     * ascent and descent, after calories, the two speeds, the three
     * one-byte averages and the two powers: 20 + 2 + 2 + 2 + 3 + 2 + 2
     */
    TEST_ASSERT_UINT16_WITHIN(5U, 400U, fit_walk_rd16(file, d + 33U));
    TEST_ASSERT_UINT16_WITHIN(5U, 400U, fit_walk_rd16(file, d + 35U));
    /* and right after them, the lap count of a ride with no automatic lap */
    TEST_ASSERT_EQUAL_UINT16(0U, fit_walk_rd16(file, d + 37U));    /* first_lap_index */
    TEST_ASSERT_EQUAL_UINT16(1U, fit_walk_rd16(file, d + 39U));    /* num_laps */
}

static void test_a_ride_with_automatic_laps_splits_the_file(void)
{
    a_ride_out_of_nancy(5000U);     /* a lap every five kilometres */

    struct fit_walk w;

    fit_walk(file, len, &w);

    /* 16,1 km makes three full laps and the piece that was left */
    TEST_ASSERT_EQUAL_UINT(4U, w.laps);
    TEST_ASSERT_EQUAL_UINT(act.laps, w.laps);
    TEST_ASSERT_EQUAL_UINT(1U, w.sessions);
    TEST_ASSERT_EQUAL_UINT(seconds, w.records);
    TEST_ASSERT_EQUAL_UINT16(fit_crc(0U, file, len - 2U), fit_walk_rd16(file, len - 2U));
}

static void test_a_ride_that_ends_as_a_lap_closes_has_each_lap_once(void)
{
    /*
     * The ride stops on the second its third automatic lap closes: the
     * open lap is empty, activity_finish() leaves it open, and the end of
     * the file must not bring the third lap a second time.
     */
    ride_begin(1000U);
    for (unsigned int i = 0U; (i < 1000U) && (act.laps < 3U); i++) {
        tick(36.0f, 0.0f, 200, 150U, 90U);
    }
    TEST_ASSERT_EQUAL_UINT16(3U, act.laps);
    ride_end();
    TEST_ASSERT_EQUAL_UINT16(3U, act.laps);

    struct fit_walk w;

    fit_walk(file, len, &w);
    TEST_ASSERT_EQUAL_UINT(3U, w.laps);
    /* three different laps, each of a kilometre */
    for (unsigned int i = 0U; i < 3U; i++) {
        TEST_ASSERT_UINT32_WITHIN(1100UL, 100000UL, w.lap_cm[i]);
    }

    /* the session counts the same three */
    TEST_ASSERT_EQUAL_UINT16(3U, fit_walk_rd16(file, w.session_at + 1U + 2U + 39U));
}

static void test_the_file_of_an_hour_fits_the_storage(void)
{
    a_ride_out_of_nancy(5000U);

    /* 35 minutes of riding, 2100 points: about 55 KB, which is 26 bytes a
     * point plus the definitions. A four-hour ride is about 380 KB, and the
     * 8 MB of the new board hold around twenty of them beside the segments */
    TEST_ASSERT_TRUE_MESSAGE(len > 54000U, "smaller than a FIT of this ride can be");
    TEST_ASSERT_TRUE_MESSAGE(len < 57000U, "bigger than a FIT of this ride should be");
    TEST_ASSERT_UINT32_WITHIN(2U, 26U, (uint32_t)((len - 500U) / records));
}

static void test_a_ride_that_never_gets_a_date_writes_no_file(void)
{
    /*
     * The storage does not open a FIT until a point carries a date: a file
     * with no time base is not an activity. The session refuses to open
     * with a time of zero, and the time of a point without a date is zero.
     */
    TEST_ASSERT_EQUAL_UINT32(0U, fit_time_from_date(0U, 0U));
    TEST_ASSERT_EQUAL_UINT32(0U, fit_time_from_date(0U, 43200U));

    fit_session_init(&ses, &card, NULL);
    TEST_ASSERT_FALSE(fit_session_begin(&ses, fit_time_from_date(0U, 43200U), 0U));
    TEST_ASSERT_EQUAL_size_t(0U, len);
}

static void test_a_power_cut_at_any_sync_leaves_a_file_the_next_boot_closes(void)
{
    /*
     * The ride with laps every 5 km, cut at each sync the session asked
     * for: the file as the directory had it, read at the next boot and
     * closed. Each one must be a whole FIT with every point up to the cut,
     * and the distance the model had then.
     */
    static uint8_t fixed[FILE_MAX];
    static struct fit_repair rep;

    a_ride_out_of_nancy(5000U);
    TEST_ASSERT_TRUE(syncs >= 7U);      /* every 5 min of 35, and the laps */

    for (unsigned int i = 0U; i < syncs; i++) {
        uint8_t block[FIT_BLOCK_MAX];
        size_t n;

        size_t fixed_len = sync_len[i];

        /* the card as it was at that sync: the bytes so far, the open header */
        (void)memcpy(fixed, file, fixed_len);
        (void)memcpy(fixed, open_head, sizeof(open_head));
        fit_repair_init(&rep);
        fit_repair_feed(&rep, fixed, fixed_len);
        TEST_ASSERT_EQUAL(FIT_REPAIR_CLOSE, fit_repair_verdict(&rep));
        if (i == (syncs - 1U)) {
            /* the sync of the end: all of it there but the header, CRC and all */
            TEST_ASSERT_TRUE(rep.ended);
            TEST_ASSERT_EQUAL_UINT32(sync_len[i] - 2U, fit_repair_keep(&rep));
        } else {
            TEST_ASSERT_EQUAL_UINT32(sync_len[i], fit_repair_keep(&rep));
        }
        /* cut where the reading kept, as the storage service does */
        fixed_len = fit_repair_keep(&rep);
        while ((n = fit_repair_next(&rep, block, sizeof(block))) != 0U) {
            (void)memcpy(&fixed[fixed_len], block, n);
            fixed_len += n;
        }
        TEST_ASSERT_EQUAL_size_t(FIT_HEADER_LEN, fit_repair_header(&rep, fixed, FIT_HEADER_LEN));
        if (i == (syncs - 1U)) {
            /* cut before its header, the file comes back as the session closed it */
            TEST_ASSERT_EQUAL_size_t(len, fixed_len);
            TEST_ASSERT_EQUAL_MEMORY(file, fixed, len);
        }

        struct fit_walk w;

        fit_walk(fixed, fixed_len, &w);
        TEST_ASSERT_EQUAL_UINT32((uint32_t)(fixed_len - FIT_HEADER_LEN - 2U), fit_walk_rd32(fixed, 4U));
        TEST_ASSERT_EQUAL_UINT16(0U, fit_crc(0U, fixed, fixed_len));
        TEST_ASSERT_EQUAL_UINT(sync_records[i], w.records);
        TEST_ASSERT_EQUAL_UINT(1U, w.sessions);
        /* the laps of the model, and the open one if it holds points */
        TEST_ASSERT_TRUE((w.laps == sync_laps[i]) || (w.laps == (sync_laps[i] + 1U)));
        TEST_ASSERT_TRUE(w.laps >= 1U);

        /* the distance of the file is the model's, less the first point */
        float dist = (float)fit_walk_rd32(fixed, w.session_at + 1U + 18U) / 100.0f;

        TEST_ASSERT_FLOAT_WITHIN(20.0f, sync_dist_m[i], dist);
    }
}

static void test_a_ride_a_crash_brought_back_is_not_in_the_new_file(void)
{
    /*
     * The device comes back from a crash and the ride starts again. Two
     * minutes in, the first fix with an altitude brings back the 25 km and
     * 400 m of climb ridden before the crash, whose file the mount already
     * closed. Ten more minutes, and the file of this ride has only its
     * 6 km: no lap of 25 km, no step in the distance of its points, no
     * climb it did not ride.
     */
    ride_begin(5000U);
    for (unsigned int i = 0U; i < 120U; i++) {
        tick(30.0f, 0.0f, 180, 145U, 88U);
    }
    crash_restore(25000.0f, 400.0f);
    for (unsigned int i = 0U; i < 600U; i++) {
        tick(30.0f, 0.0f, 180, 145U, 88U);
    }
    ride_end();

    struct fit_walk w;

    fit_walk(file, len, &w);
    TEST_ASSERT_EQUAL_UINT(seconds, w.records);

    /* 720 s at 30 km/h: one automatic lap at 5 km and the kilometre left */
    TEST_ASSERT_EQUAL_UINT(2U, w.laps);
    TEST_ASSERT_UINT32_WITHIN(1000U, 500000UL, w.lap_cm[0]);
    TEST_ASSERT_UINT32_WITHIN(1000U, 100000UL, w.lap_cm[1]);

    /* the points go up by 8.33 m a second, from the first to the last */
    TEST_ASSERT_UINT32_WITHIN(2U, 833U, w.record_cm_first);
    TEST_ASSERT_UINT32_WITHIN(2U, 834U, w.record_cm_step);

    size_t d = w.session_at + 1U + 2U;

    TEST_ASSERT_UINT32_WITHIN(100U, 600000UL, fit_walk_rd32(file, d + 16U));   /* distance */
    TEST_ASSERT_UINT32_WITHIN(2U, w.record_cm_last, fit_walk_rd32(file, d + 16U));
    TEST_ASSERT_EQUAL_UINT16(0U, fit_walk_rd16(file, d + 33U));                 /* ascent */
    /* 6 km in 12 min: 30 km/h, not the 155 of 31 km */
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 30.0f, activity_avg_speed(activity_ride(&act)));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_the_file_a_reader_gets_is_whole);
    RUN_TEST(test_the_numbers_of_the_ride_are_the_ones_a_rider_would_see);
    RUN_TEST(test_the_session_in_the_file_carries_those_same_numbers);
    RUN_TEST(test_a_ride_with_automatic_laps_splits_the_file);
    RUN_TEST(test_a_ride_that_ends_as_a_lap_closes_has_each_lap_once);
    RUN_TEST(test_the_file_of_an_hour_fits_the_storage);
    RUN_TEST(test_a_ride_that_never_gets_a_date_writes_no_file);
    RUN_TEST(test_a_power_cut_at_any_sync_leaves_a_file_the_next_boot_closes);
    RUN_TEST(test_a_ride_a_crash_brought_back_is_not_in_the_new_file);

    return UNITY_END();
}
