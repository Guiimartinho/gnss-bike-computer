/**
 * @file test_segment.c
 * @brief Segments on the card (src/model/segment.c)
 *
 * The rules of `legacy/source/routes/Segment.h:21-38` and of the allocator
 * of `legacy/source/sd/sd_functions.cpp:518-596`: the card is scanned by
 * name, a segment is loaded when the rider comes within DIST_ALLOC (300 m)
 * of its start, unloaded past that while it is off and past twice that
 * while it is on, and it activates when the rider arrives at the start in
 * the direction of the segment.
 *
 * The card is the fake file system of `support/host_fs.c`, with segments
 * written in the text of the legacy.
 */

#include <math.h>
#include <stdio.h>
#include <string.h>

#include "unity.h"

#include <zephyr/fs/fs.h>

#include "host_fs.h"
#include "host_kernel.h"
#include "model/segment.h"
#include "model/segment_file.h"

#define BASE_LAT        48.6921f
#define BASE_LON        6.1844f
#define M_PER_DEG_LAT   111132.0f
#define DEG_LAT(m)      ((float)(m) / M_PER_DEG_LAT)
#define DEG_LON(m)      ((float)(m) / (M_PER_DEG_LAT * cosf(BASE_LAT * 0.0174532925f)))

/** Name of the segment that starts at the base position */
static char base_name[16];

static void make_name(char *out, size_t size, float lat, float lon)
{
    static const char digits[] = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    uint32_t ilat = (uint32_t)(((double)lat + 90.0) * 100000.0 + 0.5);
    uint32_t ilon = (uint32_t)(((double)lon + 180.0) * 100000.0 + 0.5);
    char la[5];
    char lo[5];

    for (int i = 4; i >= 0; i--) {
        la[i] = digits[ilat % 36U];
        ilat /= 36U;
        lo[i] = digits[ilon % 36U];
        ilon /= 36U;
    }
    (void)snprintf(out, size, "%c%c%c%c%c#%c%c.%c%c%c", la[0], la[1], la[2], la[3], la[4],
                   lo[0], lo[1], lo[2], lo[3], lo[4]);
}

/**
 * Write a segment of @p points points going east from (@p lat, @p lon),
 * one point every 20 m and 5 s, in the text of the legacy.
 */
static void add_segment(float lat, float lon, unsigned int points, char *name_out)
{
    char name[16];
    char path[32];
    static char body[65536]; /* a long segment does not fit on the stack */
    size_t len = 0U;

    make_name(name, sizeof(name), lat, lon);
    (void)snprintf(path, sizeof(path), "/SD:/%s", name);

    len += (size_t)snprintf(&body[len], sizeof(body) - len, "<Name>TEST SEGMENT</Name>\r\n");
    for (unsigned int i = 0U; i < points; i++) {
        /* the columns of the legacy: lat ; lon ; rtime ; alt */
        len += (size_t)snprintf(&body[len], sizeof(body) - len, "%.6f ; %.6f ; %.1f ; %.1f\r\n",
                                (double)lat, (double)(lon + DEG_LON(20.0f * (float)i)),
                                (double)(200.0f + (5.0f * (float)i)),
                                (double)(100.0f + (5.0f * (float)i)));
    }

    TEST_ASSERT_TRUE(host_fs_add_file(path, body));
    if (name_out != NULL) {
        (void)memcpy(name_out, name, strlen(name) + 1U);
    }
}

static loc_data_t at(float east_m, float north_m, uint32_t ms)
{
    loc_data_t loc = {
        .lat = BASE_LAT + DEG_LAT(north_m),
        .lon = BASE_LON + DEG_LON(east_m),
        .alt = 100.0f,
        .speed = 25.0f,
        .course = 90.0f,
        .timestamp = ms,
    };

    return loc;
}

/** Path of the base segment, and the name it is written under first */
static char base_path[32];
static char temp_path[32];

/** The rider's clock, one fix a second */
static uint32_t clock_ms;

/** The base segment, @p points points of 20 m and 5 s, loaded up to its start */
static void base_segment(unsigned int points)
{
    char temp[16];

    add_segment(BASE_LAT, BASE_LON, points, base_name);
    TEST_ASSERT_TRUE(segment_file_temp_name(base_name, temp, sizeof(temp)));
    (void)snprintf(base_path, sizeof(base_path), "/SD:/%s", base_name);
    (void)snprintf(temp_path, sizeof(temp_path), "/SD:/%s", temp);
    TEST_ASSERT_EQUAL(1, segment_load_all());
    (void)segment_run_allocator(BASE_LAT, BASE_LON - DEG_LON(100.0f));
}

/**
 * Ride east on the line of the base segment, from @p from_m to @p to_m
 * metres off its start at @p mps, a fix a second, as the model does it:
 * the update, then the records when one waits.
 *
 * @return records written
 */
static unsigned int ride_east(float from_m, float to_m, float mps, bool can_write)
{
    unsigned int saved = 0U;
    unsigned int steps = (unsigned int)((to_m - from_m) / mps);

    for (unsigned int i = 0U; i <= steps; i++) {
        clock_ms += 1000U;

        loc_data_t loc = at(from_m + (mps * (float)i), 0.0f, clock_ms);

        host_uptime_set(clock_ms);
        (void)segment_update(&loc);
        if (segment_has_records()) {
            saved += segment_save_records(can_write);
        }
        /* written or dropped, nothing waits after the call */
        TEST_ASSERT_FALSE(segment_has_records());
    }

    return saved;
}

/** The points of a segment file on the fake card, at most @p max */
static unsigned int read_points(const char *path, struct segment_file_point *out,
                                unsigned int max)
{
    const char *c = host_fs_file_content(path);
    unsigned int n = 0U;
    char line[128];

    while ((c != NULL) && (*c != '\0') && (n < max)) {
        size_t len = strcspn(c, "\r\n");

        if (len < sizeof(line)) {
            (void)memcpy(line, c, len);
            line[len] = '\0';
            if (segment_file_parse_line(line, &out[n])) {
                n++;
            }
        }
        c += len;
        c += strspn(c, "\r\n");
    }

    return n;
}

/** Times the watchdog was fed */
static unsigned int feeds;

/** Blocks the card stays for before it leaves; negative, it stays */
static int stay_for;

static bool count_feed(void)
{
    feeds++;
    if (stay_for < 0) {
        return true;
    }
    if (stay_for == 0) {
        return false;
    }
    stay_for--;

    return true;
}

/** The card leaves once the journal is closed, before the file of the segment */
static bool leave_when_closed(void)
{
    feeds++;

    return host_fs_files_open() > 0U;
}

void setUp(void)
{
    host_fs_reset();
    host_uptime_set(0U);
    clock_ms = 0U;
    feeds = 0U;
    stay_for = -1;
    segment_set_progress(NULL);
    segment_unload_all();
    (void)segment_init();
}

void tearDown(void) {}

static void test_a_card_without_segments_loads_nothing(void)
{
    TEST_ASSERT_EQUAL_INT(0, segment_load_all());
    TEST_ASSERT_EQUAL_UINT16(0U, segment_get_total_count());
}

static void test_a_second_reading_gives_the_card_as_it_is_now(void)
{
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);
    TEST_ASSERT_EQUAL_INT(1, segment_load_all());

    /* the card read again, as after a file over Bluetooth or the PC */
    TEST_ASSERT_EQUAL_INT(1, segment_load_all());
    TEST_ASSERT_EQUAL_UINT16(1U, segment_get_total_count());

    /* a segment added in between counts once, with the one before */
    add_segment(BASE_LAT + DEG_LAT(5000.0f), BASE_LON, 10U, NULL);
    TEST_ASSERT_EQUAL_INT(2, segment_load_all());
    TEST_ASSERT_EQUAL_UINT16(2U, segment_get_total_count());

    /* and a card that lost its segments leaves none behind */
    host_fs_reset();
    TEST_ASSERT_EQUAL_INT(0, segment_load_all());
    TEST_ASSERT_EQUAL_UINT16(0U, segment_get_total_count());
}

static void test_the_scan_takes_the_names_of_the_legacy(void)
{
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);
    add_segment(BASE_LAT + DEG_LAT(5000.0f), BASE_LON, 10U, NULL);
    TEST_ASSERT_TRUE(host_fs_add_file("/SD:/MJ_40.PAR", "48.69 6.18 200\r\n"));
    TEST_ASSERT_TRUE(host_fs_add_file("/SD:/@50925.txt", "48.69;6.18;200.00;1;\r\n"));

    /* only the two segments count: the route and the log stay out */
    TEST_ASSERT_EQUAL_INT(2, segment_load_all());
    TEST_ASSERT_EQUAL_UINT16(2U, segment_get_total_count());

    segment_t seg;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &seg));
    TEST_ASSERT_EQUAL_STRING(base_name, seg.name);
    TEST_ASSERT_EQUAL_UINT8(SEG_OFF, seg.status);
    TEST_ASSERT_EQUAL_UINT16(0U, seg.num_points); /* the points come later */
}

static void test_the_scan_does_not_open_the_files(void)
{
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);

    unsigned int before = host_fs_open_count();

    (void)segment_load_all();

    /* the position comes from the name: the legacy opens nothing here */
    TEST_ASSERT_EQUAL_UINT(before, host_fs_open_count());
}

static void test_a_segment_far_away_stays_closed(void)
{
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);
    (void)segment_load_all();

    /* one kilometre north: over the 300 m of the legacy */
    float dist = segment_run_allocator(BASE_LAT + DEG_LAT(1000.0f), BASE_LON);

    TEST_ASSERT_FLOAT_WITHIN(50.0f, 1000.0f, dist);

    segment_t seg;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &seg));
    TEST_ASSERT_EQUAL_UINT16(0U, seg.num_points);
}

static void test_a_segment_within_three_hundred_metres_is_loaded(void)
{
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);
    (void)segment_load_all();

    (void)segment_run_allocator(BASE_LAT + DEG_LAT(100.0f), BASE_LON);

    segment_t seg;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &seg));
    TEST_ASSERT_EQUAL_UINT16(30U, seg.num_points);
    /* 29 steps of 5 s and of 5 m of climb */
    TEST_ASSERT_FLOAT_WITHIN(1.0f, 145.0f, seg.total_time);
    TEST_ASSERT_FLOAT_WITHIN(1.0f, 145.0f, seg.total_elev);
}

static void test_a_segment_longer_than_the_slot_is_halved(void)
{
    /* over the 256 points of a slot of the pool (`SEG_SLOTS` in segment.c) */
    add_segment(BASE_LAT, BASE_LON, 600U, base_name);
    (void)segment_load_all();

    (void)segment_run_allocator(BASE_LAT + DEG_LAT(100.0f), BASE_LON);

    segment_t seg;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &seg));
    TEST_ASSERT_TRUE(seg.num_points > 0U);
    TEST_ASSERT_TRUE(seg.num_points <= 256U);
    /*
     * The end of the file survives the halving, so the segment still knows
     * how long it is: 599 steps of 5 s and of 5 m of climb.
     */
    TEST_ASSERT_FLOAT_WITHIN(1.0f, 2995.0f, seg.total_time);
    TEST_ASSERT_FLOAT_WITHIN(1.0f, 2995.0f, seg.total_elev);
}

static void test_a_fourth_segment_waits_for_a_free_slot(void)
{
    /* the pool holds three segments at a time */
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);
    add_segment(BASE_LAT + DEG_LAT(30.0f), BASE_LON, 30U, NULL);
    add_segment(BASE_LAT + DEG_LAT(60.0f), BASE_LON, 30U, NULL);
    add_segment(BASE_LAT + DEG_LAT(90.0f), BASE_LON, 30U, NULL); /* no slot left */

    TEST_ASSERT_EQUAL_INT(4, segment_load_all());
    (void)segment_run_allocator(BASE_LAT, BASE_LON);

    uint8_t loaded = 0U;

    for (uint8_t i = 0U; i < 4U; i++) {
        segment_t seg;

        TEST_ASSERT_EQUAL(APP_OK, segment_get(i, &seg));
        if (seg.num_points > 0U) {
            loaded++;
        }
    }

    TEST_ASSERT_EQUAL_UINT8(3U, loaded);

    /* the fourth is the only one left out */
    segment_t fourth;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(3U, &fourth));
    TEST_ASSERT_EQUAL_UINT16(0U, fourth.num_points);

    /*
     * Its slot comes when the others are behind: the rider goes 350 m north,
     * where the first two are past the 300 m of the legacy and the fourth,
     * 260 m away, is not.
     */
    (void)segment_run_allocator(BASE_LAT + DEG_LAT(350.0f), BASE_LON);

    TEST_ASSERT_EQUAL(APP_OK, segment_get(3U, &fourth));
    TEST_ASSERT_EQUAL_UINT16(30U, fourth.num_points);

    segment_t first;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &first));
    TEST_ASSERT_EQUAL_UINT16(0U, first.num_points);
}

static void test_going_away_unloads_the_segment(void)
{
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);
    (void)segment_load_all();

    (void)segment_run_allocator(BASE_LAT + DEG_LAT(100.0f), BASE_LON);
    (void)segment_run_allocator(BASE_LAT + DEG_LAT(2000.0f), BASE_LON);

    segment_t seg;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &seg));
    TEST_ASSERT_EQUAL_UINT16(0U, seg.num_points);
}

static void test_the_nearest_distance_is_reported(void)
{
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);
    add_segment(BASE_LAT + DEG_LAT(400.0f), BASE_LON, 10U, NULL);
    (void)segment_load_all();

    (void)segment_run_allocator(BASE_LAT + DEG_LAT(50.0f), BASE_LON);

    TEST_ASSERT_FLOAT_WITHIN(20.0f, 50.0f, segment_get_nearest_distance());
}

static void test_riding_into_a_segment_activates_it(void)
{
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);
    (void)segment_load_all();
    (void)segment_run_allocator(BASE_LAT, BASE_LON - DEG_LON(100.0f));

    /* arrive from the west and cross the start heading east */
    for (unsigned int i = 0U; i < 12U; i++) {
        loc_data_t loc = at(-60.0f + (10.0f * (float)i), 0.0f, 1000U * (i + 1U));

        host_uptime_set(1000U * (i + 1U));
        TEST_ASSERT_EQUAL(APP_OK, segment_update(&loc));
    }

    TEST_ASSERT_TRUE(segment_is_any_active());
    TEST_ASSERT_GREATER_THAN_UINT8(0U, segment_get_active_count());

    segment_t active[2];

    TEST_ASSERT_GREATER_THAN_UINT8(0U, segment_get_active(active, 2U));
    TEST_ASSERT_EQUAL_STRING(base_name, active[0].name);
}

static void test_riding_to_the_end_finishes_the_segment(void)
{
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);
    (void)segment_load_all();
    (void)segment_run_allocator(BASE_LAT, BASE_LON - DEG_LON(100.0f));

    /* the whole segment: 30 points of 20 m, plus the run-up and the run-out */
    for (unsigned int i = 0U; i < 80U; i++) {
        loc_data_t loc = at(-60.0f + (10.0f * (float)i), 0.0f, 1000U * (i + 1U));

        host_uptime_set(1000U * (i + 1U));
        (void)segment_update(&loc);
    }

    segment_t seg;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &seg));
    /* off again, or counting down at the end, but no longer running */
    TEST_ASSERT_NOT_EQUAL_UINT8(SEG_ON, seg.status);
}

static void test_a_bad_position_is_refused(void)
{
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);
    (void)segment_load_all();

    TEST_ASSERT_EQUAL(APP_ERR_INVALID_PARAM, segment_update(NULL));
}

static void test_unloading_everything_empties_the_list(void)
{
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);
    (void)segment_load_all();
    TEST_ASSERT_EQUAL_UINT16(1U, segment_get_total_count());

    segment_unload_all();
    TEST_ASSERT_EQUAL_UINT16(0U, segment_get_total_count());
    TEST_ASSERT_FALSE(segment_is_any_active());
}

static void test_the_nearby_list_comes_sorted(void)
{
    add_segment(BASE_LAT + DEG_LAT(500.0f), BASE_LON, 10U, NULL);  /* far */
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);               /* near */
    (void)segment_load_all();

    segment_t near[4];
    uint8_t n = segment_get_nearby(near, 4U, BASE_LAT, BASE_LON);

    TEST_ASSERT_GREATER_THAN_UINT8(0U, n);
    TEST_ASSERT_EQUAL_STRING(base_name, near[0].name);
}

/* --------------------------------------------------------------------------
 * The record: the legacy only reads segments, the port keeps a faster ride
 * as the new reference (model/segment_record.h). The base segment runs
 * 580 m in 145 s, at 4 m/s.
 * ------------------------------------------------------------------------ */

/** The file as it was before the ride */
static char file_before[32768];

static void keep_the_file(void)
{
    const char *c = host_fs_file_content(base_path);

    TEST_ASSERT_NOT_NULL(c);
    TEST_ASSERT_LESS_THAN_size_t(sizeof(file_before), strlen(c));
    (void)memcpy(file_before, c, strlen(c) + 1U);
}

static void test_a_faster_ride_becomes_the_reference_of_the_file(void)
{
    struct segment_file_point old_pts[40];
    struct segment_file_point new_pts[40];

    base_segment(30U);
    TEST_ASSERT_EQUAL_UINT(30U, read_points(base_path, old_pts, 40U));

    /* 6 m/s: 580 m in 96.7 s, two thirds of the reference */
    TEST_ASSERT_EQUAL_UINT(1U, ride_east(-60.0f, 700.0f, 6.0f, true));

    const char *after = host_fs_file_content(base_path);

    TEST_ASSERT_NOT_NULL(after);
    /* the name line of the file stays, in the text of the legacy */
    TEST_ASSERT_EQUAL_STRING_LEN("<Name>TEST SEGMENT</Name>\r\n", after, 27U);
    TEST_ASSERT_EQUAL_UINT(30U, read_points(base_path, new_pts, 40U));
    for (unsigned int k = 0U; k < 30U; k++) {
        /* each point where it was, at the time the rider went by it */
        TEST_ASSERT_FLOAT_WITHIN(0.00001f, old_pts[k].lat, new_pts[k].lat);
        TEST_ASSERT_FLOAT_WITHIN(0.00001f, old_pts[k].lon, new_pts[k].lon);
        TEST_ASSERT_FLOAT_WITHIN(0.05f, old_pts[k].alt, new_pts[k].alt);
        TEST_ASSERT_FLOAT_WITHIN(0.6f, (20.0f * (float)k) / 6.0f, new_pts[k].rtime);
    }
    /* nothing left under the temporary name */
    TEST_ASSERT_NULL(host_fs_file_content(temp_path));
    TEST_ASSERT_EQUAL_UINT(1U, host_fs_file_count());

    /* and the device races against it at once */
    segment_t seg;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &seg));
    TEST_ASSERT_FLOAT_WITHIN(0.6f, 580.0f / 6.0f, seg.total_time);
}

static void test_a_slower_ride_leaves_the_reference_as_it_was(void)
{
    base_segment(30U);
    keep_the_file();

    TEST_ASSERT_EQUAL_UINT(0U, ride_east(-60.0f, 700.0f, 3.0f, true));
    TEST_ASSERT_EQUAL_STRING(file_before, host_fs_file_content(base_path));

    segment_t seg;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &seg));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 145.0f, seg.total_time);
}

static void test_a_repeat_of_the_climb_races_the_new_record(void)
{
    base_segment(30U);
    TEST_ASSERT_EQUAL_UINT(1U, ride_east(-60.0f, 700.0f, 6.0f, true));
    keep_the_file();

    /*
     * Back down and up again at 5 m/s: 116 s, faster than the 145 s of the
     * old reference but not than the 96.7 s of the new one.
     */
    TEST_ASSERT_EQUAL_UINT(0U, ride_east(-300.0f, 700.0f, 5.0f, true));
    TEST_ASSERT_EQUAL_STRING(file_before, host_fs_file_content(base_path));
}

static void test_a_ride_while_the_card_is_away_writes_nothing(void)
{
    base_segment(30U);
    keep_the_file();

    TEST_ASSERT_EQUAL_UINT(0U, ride_east(-60.0f, 700.0f, 6.0f, false));
    /* dropped, not kept for later */
    TEST_ASSERT_EQUAL_UINT8(0U, segment_save_records(true));
    TEST_ASSERT_EQUAL_STRING(file_before, host_fs_file_content(base_path));
}

static void test_a_write_cut_short_keeps_the_old_reference(void)
{
    base_segment(30U);
    keep_the_file();

    /* the card goes away after the first block of 512 B */
    host_fs_fail_writes_after(1);
    TEST_ASSERT_EQUAL_UINT(0U, ride_east(-60.0f, 700.0f, 6.0f, true));
    host_fs_fail_writes_after(-1);

    TEST_ASSERT_EQUAL_STRING(file_before, host_fs_file_content(base_path));
    TEST_ASSERT_NULL(host_fs_file_content(temp_path));

    segment_t seg;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &seg));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 145.0f, seg.total_time);
}

static void test_a_journal_cut_before_its_end_is_dropped(void)
{
    base_segment(30U);
    keep_the_file();
    /* a cut while the record was written: the old file is still there */
    TEST_ASSERT_TRUE(host_fs_add_file(temp_path, "<Name>TEST SEGMENT</Name>\r\n48.69"));

    TEST_ASSERT_EQUAL(1, segment_load_all());
    TEST_ASSERT_NULL(host_fs_file_content(temp_path));
    TEST_ASSERT_EQUAL_STRING(file_before, host_fs_file_content(base_path));
}

/** The file after a record written whole: what a cut may leave besides the old one */
static char file_after[32768];

/** The base segment beaten once, without a cut: file_before and file_after */
static void record_once(void)
{
    base_segment(30U);
    keep_the_file();
    TEST_ASSERT_EQUAL_UINT(1U, ride_east(-60.0f, 700.0f, 6.0f, true));

    const char *c = host_fs_file_content(base_path);

    TEST_ASSERT_NOT_NULL(c);
    TEST_ASSERT_LESS_THAN_size_t(sizeof(file_after), strlen(c));
    (void)memcpy(file_after, c, strlen(c) + 1U);
    TEST_ASSERT_TRUE(strcmp(file_before, file_after) != 0);
}

/** A whole journal of @p body, as a cut while the file was written again leaves it */
static void put_journal(const char *body)
{
    static char journal[sizeof(file_after) + 8U];
    size_t len = strlen(body);

    TEST_ASSERT_LESS_THAN_size_t(sizeof(journal) - 7U, len);
    (void)memcpy(journal, body, len);
    (void)memcpy(&journal[len], "~END\r\n", 7U);
    TEST_ASSERT_TRUE(host_fs_add_file(temp_path, journal));
}

static void test_a_whole_journal_is_written_over_the_segment(void)
{
    record_once();

    /* the file cut while it was written again, empty or still the old one */
    for (unsigned int i = 0U; i < 2U; i++) {
        setUp();
        base_segment(30U);
        put_journal(file_after);
        TEST_ASSERT_TRUE(host_fs_add_file(base_path, (i == 0U) ? "" : file_before));

        TEST_ASSERT_EQUAL(1, segment_load_all());
        TEST_ASSERT_EQUAL_STRING(file_after, host_fs_file_content(base_path));
        TEST_ASSERT_NULL(host_fs_file_content(temp_path));
    }
}

static void test_a_whole_journal_of_a_segment_deleted_since_is_dropped(void)
{
    record_once();
    setUp();
    base_segment(30U);
    put_journal(file_after);
    /* the phone, or the PC, takes the segment away before the next reading */
    TEST_ASSERT_EQUAL(0, fs_unlink(base_path));

    TEST_ASSERT_EQUAL(0, segment_load_all());
    TEST_ASSERT_NULL(host_fs_file_content(base_path));
    TEST_ASSERT_NULL(host_fs_file_content(temp_path));
}

static void test_a_record_cut_anywhere_leaves_the_old_reference_or_the_new_one(void)
{
    bool survived = false;
    bool whole = false;
    unsigned int cuts = 0U;

    record_once();
    for (int k = 0; (k < 400) && !whole; k++) {
        setUp();
        base_segment(30U);
        host_fs_cut_after(k);
        (void)ride_east(-60.0f, 700.0f, 6.0f, true);
        whole = !host_fs_was_cut();
        host_fs_power_cycle();

        /* the boot after the cut, and its reading of the card */
        TEST_ASSERT_EQUAL(1, segment_load_all());

        const char *now = host_fs_file_content(base_path);

        TEST_ASSERT_NOT_NULL(now);
        TEST_ASSERT_NULL(host_fs_file_content(temp_path));
        if (strcmp(now, file_after) == 0) {
            survived = true;
        } else {
            /* the old reference whole, and never once a cut kept the record */
            TEST_ASSERT_EQUAL_STRING(file_before, now);
            TEST_ASSERT_FALSE(survived);
        }
        cuts += whole ? 0U : 1U;
    }
    /* every change of the card was cut once, and then the record went through */
    TEST_ASSERT_TRUE(whole);
    TEST_ASSERT_TRUE(survived);
    TEST_ASSERT_GREATER_THAN_UINT(6U, cuts);
}

static void test_the_repair_cut_anywhere_finishes_the_record_at_the_next_reading(void)
{
    bool whole = false;
    unsigned int cuts = 0U;

    record_once();
    for (int k = 0; (k < 400) && !whole; k++) {
        setUp();
        base_segment(30U);
        put_journal(file_after);
        TEST_ASSERT_TRUE(host_fs_add_file(base_path, ""));
        host_fs_cut_after(k);
        (void)segment_load_all();
        whole = !host_fs_was_cut();
        host_fs_power_cycle();

        TEST_ASSERT_EQUAL(1, segment_load_all());
        TEST_ASSERT_EQUAL_STRING(file_after, host_fs_file_content(base_path));
        TEST_ASSERT_NULL(host_fs_file_content(temp_path));
        cuts += whole ? 0U : 1U;
    }
    TEST_ASSERT_TRUE(whole);
    TEST_ASSERT_GREATER_THAN_UINT(3U, cuts);
}

static void test_a_journal_that_cannot_be_read_is_kept_for_the_next_reading(void)
{
    record_once();
    setUp();
    base_segment(30U);
    put_journal(file_after);
    TEST_ASSERT_TRUE(host_fs_add_file(base_path, ""));

    /* the journal does not read: it may be the only copy of the record */
    host_fs_fail_path(temp_path);
    (void)segment_load_all();
    host_fs_fail_path(NULL);
    TEST_ASSERT_NOT_NULL(host_fs_file_content(temp_path));
    TEST_ASSERT_EQUAL_STRING("", host_fs_file_content(base_path));

    /* the file of the segment does not read: that is no segment deleted */
    host_fs_fail_path(base_path);
    (void)segment_load_all();
    host_fs_fail_path(NULL);
    TEST_ASSERT_NOT_NULL(host_fs_file_content(temp_path));

    /* both read again: the record is finished */
    TEST_ASSERT_EQUAL(1, segment_load_all());
    TEST_ASSERT_EQUAL_STRING(file_after, host_fs_file_content(base_path));
    TEST_ASSERT_NULL(host_fs_file_content(temp_path));
}

static void test_a_file_begun_is_finished_when_the_card_is_leaving(void)
{
    record_once();
    setUp();
    base_segment(30U);

    /* the card stays for the blocks of the journal and the look after it, and then leaves */
    size_t len = strlen(file_after);

    stay_for = (int)(((len + 6U + 511U) / 512U) + 1U);
    segment_set_progress(count_feed);

    TEST_ASSERT_EQUAL_UINT(1U, ride_east(-60.0f, 700.0f, 6.0f, true));
    TEST_ASSERT_EQUAL_STRING(file_after, host_fs_file_content(base_path));
    TEST_ASSERT_NULL(host_fs_file_content(temp_path));
}

static void test_a_record_keeps_the_points_the_device_rides_on(void)
{
    static struct segment_file_point pts[300];

    /* 400 points, 8 km in 1995 s: the slot keeps one point in two past 256 */
    base_segment(400U);

    /* 6 m/s: 7980 m in 1330 s */
    TEST_ASSERT_EQUAL_UINT(1U, ride_east(-60.0f, 8100.0f, 6.0f, true));

    segment_t seg;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &seg));

    unsigned int n = read_points(base_path, pts, 300U);

    TEST_ASSERT_LESS_THAN_UINT(400U, n);
    TEST_ASSERT_EQUAL_UINT(seg.num_points, n);
    TEST_ASSERT_FLOAT_WITHIN(0.6f, 7980.0f / 6.0f, pts[n - 1U].rtime);
    TEST_ASSERT_FLOAT_WITHIN(0.6f, 7980.0f / 6.0f, seg.total_time);
    for (unsigned int k = 1U; k < n; k++) {
        TEST_ASSERT_TRUE(pts[k].rtime >= pts[k - 1U].rtime);
    }
}

static void test_each_point_keeps_the_time_the_rider_passed_it(void)
{
    struct segment_file_point pts[40];

    base_segment(30U);

    /*
     * 8 m/s up to 284 m, then 4 m/s: 109.5 s. A ride at one speed gives the
     * times a straight line from the start to the finish would give too;
     * this one tells them apart.
     */
    TEST_ASSERT_EQUAL_UINT(0U, ride_east(-60.0f, 290.0f, 8.0f, true));
    TEST_ASSERT_EQUAL_UINT(1U, ride_east(288.0f, 700.0f, 4.0f, true));
    TEST_ASSERT_EQUAL_UINT(30U, read_points(base_path, pts, 40U));
    for (unsigned int k = 0U; k < 30U; k++) {
        float x = 20.0f * (float)k;
        float t = (x <= 284.0f) ? (x / 8.0f) : (35.5f + ((x - 284.0f) / 4.0f));

        TEST_ASSERT_FLOAT_WITHIN(0.6f, t, pts[k].rtime);
    }
}

static void test_a_temporary_file_left_from_before_is_written_over(void)
{
    static char stale[8192];
    struct segment_file_point pts[80];
    size_t len = 0U;

    base_segment(30U);

    /* a record whose rename failed earlier in the ride, longer than this one */
    len += (size_t)snprintf(stale, sizeof(stale), "<Name>TEST SEGMENT</Name>\r\n");
    for (unsigned int i = 0U; i < 60U; i++) {
        len += (size_t)snprintf(&stale[len], sizeof(stale) - len, "%.6f ; %.6f ; %.1f ; 100.0\r\n",
                                (double)BASE_LAT, (double)BASE_LON, (double)i);
    }
    TEST_ASSERT_TRUE(host_fs_add_file(temp_path, stale));

    TEST_ASSERT_EQUAL_UINT(1U, ride_east(-60.0f, 700.0f, 6.0f, true));
    TEST_ASSERT_EQUAL_UINT(30U, read_points(base_path, pts, 80U));
    TEST_ASSERT_NULL(host_fs_file_content(temp_path));
}

static void test_a_long_name_is_cut_and_closed_again(void)
{
    static char body[32768];
    char name[201];
    struct segment_file_point pts[40];

    base_segment(30U);

    /* the same points under a name of 200 characters */
    const char *points = strstr(host_fs_file_content(base_path), "\r\n");

    TEST_ASSERT_NOT_NULL(points);
    (void)memset(name, 'A', sizeof(name) - 1U);
    name[sizeof(name) - 1U] = '\0';
    (void)snprintf(body, sizeof(body), "<Name>%s</Name>%s", name, points);
    TEST_ASSERT_TRUE(host_fs_add_file(base_path, body));

    TEST_ASSERT_EQUAL_UINT(1U, ride_east(-60.0f, 700.0f, 6.0f, true));

    const char *after = host_fs_file_content(base_path);
    size_t first = strcspn(after, "\r\n");

    /* cut, and still a name line of the legacy */
    TEST_ASSERT_LESS_THAN_size_t(strlen(name) + 13U, first);
    TEST_ASSERT_EQUAL_STRING_LEN("<Name>AAAA", after, 10U);
    TEST_ASSERT_EQUAL_STRING_LEN("</Name>\r\n", &after[first - 7U], 9U);
    TEST_ASSERT_EQUAL_UINT(30U, read_points(base_path, pts, 40U));
}

static void test_a_segment_deleted_during_the_ride_does_not_come_back(void)
{
    base_segment(30U);
    /* the phone takes it away while it is ridden */
    TEST_ASSERT_EQUAL(0, fs_unlink(base_path));

    TEST_ASSERT_EQUAL_UINT(0U, ride_east(-60.0f, 700.0f, 6.0f, true));
    TEST_ASSERT_NULL(host_fs_file_content(base_path));
    TEST_ASSERT_NULL(host_fs_file_content(temp_path));
}

static void test_a_segment_without_a_name_line_is_written_without_one(void)
{
    static char body[32768];
    struct segment_file_point pts[40];

    base_segment(30U);

    /* a copy first: the content of the fake is the file itself */
    const char *points = strstr(host_fs_file_content(base_path), "\r\n");

    TEST_ASSERT_NOT_NULL(points);
    TEST_ASSERT_LESS_THAN_size_t(sizeof(body), strlen(points + 2));
    (void)memcpy(body, points + 2, strlen(points + 2) + 1U);
    TEST_ASSERT_TRUE(host_fs_add_file(base_path, body));

    TEST_ASSERT_EQUAL_UINT(1U, ride_east(-60.0f, 700.0f, 6.0f, true));
    TEST_ASSERT_EQUAL_UINT(30U, read_points(base_path, pts, 40U));
    /* the first line is the first point, as before */
    TEST_ASSERT_TRUE(segment_file_parse_line(host_fs_file_content(base_path), &pts[0]));
}

static void test_a_full_card_keeps_the_old_reference(void)
{
    char path[32];

    base_segment(30U);
    /* no room left for the record under its temporary name */
    for (unsigned int i = 0U; host_fs_file_count() < 8U; i++) {
        (void)snprintf(path, sizeof(path), "/SD:/F%u.TXT", i);
        TEST_ASSERT_TRUE(host_fs_add_file(path, "x"));
    }
    keep_the_file();

    TEST_ASSERT_EQUAL_UINT(0U, ride_east(-60.0f, 700.0f, 6.0f, true));
    TEST_ASSERT_EQUAL_STRING(file_before, host_fs_file_content(base_path));
    TEST_ASSERT_NULL(host_fs_file_content(temp_path));

    segment_t seg;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &seg));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 145.0f, seg.total_time);
}

static void test_a_record_feeds_the_watchdog_while_it_is_written(void)
{
    base_segment(30U);
    segment_set_progress(count_feed);

    TEST_ASSERT_EQUAL_UINT(1U, ride_east(-60.0f, 700.0f, 6.0f, true));

    size_t len = strlen(host_fs_file_content(base_path));

    /* after each block of the journal, once before the file, and after each block of it */
    TEST_ASSERT_GREATER_THAN_size_t(1024U, len);
    TEST_ASSERT_EQUAL_UINT(((len + 6U + 511U) / 512U) + 1U + ((len + 511U) / 512U), feeds);
}

static void test_a_record_stops_at_its_next_block_when_the_card_is_leaving(void)
{
    base_segment(30U);
    keep_the_file();
    stay_for = 1;
    segment_set_progress(count_feed);

    TEST_ASSERT_EQUAL_UINT(0U, ride_east(-60.0f, 700.0f, 6.0f, true));
    /* one block out, the second told to stop, nothing after */
    TEST_ASSERT_EQUAL_UINT(2U, feeds);
    TEST_ASSERT_EQUAL_STRING(file_before, host_fs_file_content(base_path));
    TEST_ASSERT_NULL(host_fs_file_content(temp_path));

    segment_t seg;

    TEST_ASSERT_EQUAL(APP_OK, segment_get(0U, &seg));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 145.0f, seg.total_time);
}

static void test_a_whole_journal_leaves_the_file_as_it_was_when_the_card_is_leaving(void)
{
    base_segment(30U);
    keep_the_file();
    segment_set_progress(leave_when_closed);

    TEST_ASSERT_EQUAL_UINT(0U, ride_east(-60.0f, 700.0f, 6.0f, true));
    TEST_ASSERT_EQUAL_STRING(file_before, host_fs_file_content(base_path));
    TEST_ASSERT_NULL(host_fs_file_content(temp_path));
}

static void test_the_repair_after_a_cut_feeds_the_watchdog(void)
{
    base_segment(30U);
    TEST_ASSERT_TRUE(host_fs_add_file(temp_path, "<Name>TEST SEGMENT</Name>"));
    segment_set_progress(count_feed);

    TEST_ASSERT_EQUAL(1, segment_load_all());
    TEST_ASSERT_EQUAL_UINT(1U, feeds);

    /* a whole journal: once for it, and after each block of the file written again */
    record_once();
    setUp();
    base_segment(30U);
    put_journal(file_after);
    segment_set_progress(count_feed);

    TEST_ASSERT_EQUAL(1, segment_load_all());
    TEST_ASSERT_EQUAL_UINT(1U + ((strlen(file_after) + 511U) / 512U), feeds);
}

static void test_the_repair_waits_for_the_next_reading_when_the_card_is_leaving(void)
{
    base_segment(30U);
    TEST_ASSERT_TRUE(host_fs_add_file(temp_path, "<Name>TEST SEGMENT</Name>"));
    stay_for = 0;
    segment_set_progress(count_feed);

    TEST_ASSERT_EQUAL(1, segment_load_all());
    TEST_ASSERT_NOT_NULL(host_fs_file_content(temp_path));

    stay_for = -1;
    TEST_ASSERT_EQUAL(1, segment_load_all());
    TEST_ASSERT_NULL(host_fs_file_content(temp_path));
}

/** Path of a second segment 1 m east of the base one, on the same road */
static char second_path[32];

/** The base segment and the second one, both loaded */
static void two_segments(void)
{
    char name[16];

    add_segment(BASE_LAT, BASE_LON + DEG_LON(1.0f), 30U, name);
    (void)snprintf(second_path, sizeof(second_path), "/SD:/%s", name);
    add_segment(BASE_LAT, BASE_LON, 30U, base_name);
    (void)snprintf(base_path, sizeof(base_path), "/SD:/%s", base_name);
    TEST_ASSERT_EQUAL(2, segment_load_all());
    (void)segment_run_allocator(BASE_LAT, BASE_LON - DEG_LON(100.0f));
}

static void test_two_segments_finished_together_are_both_written(void)
{
    struct segment_file_point pts[40];

    two_segments();

    /* both end within the same second: two records in one call */
    TEST_ASSERT_EQUAL_UINT(2U, ride_east(-60.0f, 700.0f, 6.0f, true));
    TEST_ASSERT_EQUAL_UINT(30U, read_points(base_path, pts, 40U));
    TEST_ASSERT_FLOAT_WITHIN(0.6f, 580.0f / 6.0f, pts[29].rtime);
    TEST_ASSERT_EQUAL_UINT(30U, read_points(second_path, pts, 40U));
    TEST_ASSERT_FLOAT_WITHIN(0.6f, 580.0f / 6.0f, pts[29].rtime);
}

static void test_once_the_card_is_leaving_the_other_records_are_dropped(void)
{
    static char second_before[32768];

    two_segments();
    keep_the_file();

    const char *c = host_fs_file_content(second_path);

    TEST_ASSERT_NOT_NULL(c);
    (void)memcpy(second_before, c, strlen(c) + 1U);
    stay_for = 1;
    segment_set_progress(count_feed);

    TEST_ASSERT_EQUAL_UINT(0U, ride_east(-60.0f, 700.0f, 6.0f, true));
    /* the first told to stop at its second block, the other never opened */
    TEST_ASSERT_EQUAL_UINT(2U, feeds);
    TEST_ASSERT_EQUAL_STRING(file_before, host_fs_file_content(base_path));
    TEST_ASSERT_EQUAL_STRING(second_before, host_fs_file_content(second_path));
    TEST_ASSERT_EQUAL_UINT(2U, host_fs_file_count());
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_a_card_without_segments_loads_nothing);
    RUN_TEST(test_a_second_reading_gives_the_card_as_it_is_now);
    RUN_TEST(test_the_scan_takes_the_names_of_the_legacy);
    RUN_TEST(test_the_scan_does_not_open_the_files);
    RUN_TEST(test_a_segment_far_away_stays_closed);
    RUN_TEST(test_a_segment_within_three_hundred_metres_is_loaded);
    RUN_TEST(test_a_segment_longer_than_the_slot_is_halved);
    RUN_TEST(test_a_fourth_segment_waits_for_a_free_slot);
    RUN_TEST(test_going_away_unloads_the_segment);
    RUN_TEST(test_the_nearest_distance_is_reported);
    RUN_TEST(test_riding_into_a_segment_activates_it);
    RUN_TEST(test_riding_to_the_end_finishes_the_segment);
    RUN_TEST(test_a_bad_position_is_refused);
    RUN_TEST(test_unloading_everything_empties_the_list);
    RUN_TEST(test_the_nearby_list_comes_sorted);
    RUN_TEST(test_a_faster_ride_becomes_the_reference_of_the_file);
    RUN_TEST(test_a_slower_ride_leaves_the_reference_as_it_was);
    RUN_TEST(test_a_repeat_of_the_climb_races_the_new_record);
    RUN_TEST(test_a_ride_while_the_card_is_away_writes_nothing);
    RUN_TEST(test_a_write_cut_short_keeps_the_old_reference);
    RUN_TEST(test_a_journal_cut_before_its_end_is_dropped);
    RUN_TEST(test_a_whole_journal_is_written_over_the_segment);
    RUN_TEST(test_a_whole_journal_of_a_segment_deleted_since_is_dropped);
    RUN_TEST(test_a_record_cut_anywhere_leaves_the_old_reference_or_the_new_one);
    RUN_TEST(test_the_repair_cut_anywhere_finishes_the_record_at_the_next_reading);
    RUN_TEST(test_a_journal_that_cannot_be_read_is_kept_for_the_next_reading);
    RUN_TEST(test_a_file_begun_is_finished_when_the_card_is_leaving);
    RUN_TEST(test_a_record_keeps_the_points_the_device_rides_on);
    RUN_TEST(test_each_point_keeps_the_time_the_rider_passed_it);
    RUN_TEST(test_a_temporary_file_left_from_before_is_written_over);
    RUN_TEST(test_a_long_name_is_cut_and_closed_again);
    RUN_TEST(test_a_segment_deleted_during_the_ride_does_not_come_back);
    RUN_TEST(test_a_segment_without_a_name_line_is_written_without_one);
    RUN_TEST(test_a_full_card_keeps_the_old_reference);
    RUN_TEST(test_a_record_feeds_the_watchdog_while_it_is_written);
    RUN_TEST(test_the_repair_after_a_cut_feeds_the_watchdog);
    RUN_TEST(test_a_record_stops_at_its_next_block_when_the_card_is_leaving);
    RUN_TEST(test_a_whole_journal_leaves_the_file_as_it_was_when_the_card_is_leaving);
    RUN_TEST(test_the_repair_waits_for_the_next_reading_when_the_card_is_leaving);
    RUN_TEST(test_two_segments_finished_together_are_both_written);
    RUN_TEST(test_once_the_card_is_leaving_the_other_records_are_dropped);

    return UNITY_END();
}
