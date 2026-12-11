/**
 * @file model_svc.c
 * @brief The model thread: the legacy loop driven by events
 *
 * docs/16-arquitetura-firmware.md (Threads, Máquinas de estado): the only
 * writer of the device state. It takes the positions, the sensors and the
 * commands from its inbox, runs the model code ported from the legacy
 * (attitude and its Kalman filter, segments, zones, route) and publishes a
 * copy of what the screens show on chan_model_state, once per epoch and at
 * least once a second.
 *
 * The mode machine (CRS, PRC, FEC, Zwift, DBG) lives apart, in
 * `model/mode_fsm.c`, so that its rules run in the host tests; this file
 * only lends it the four operations it needs.
 */

#include <math.h>
#include <zephyr/fs/fs.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/smf.h>
#include <zephyr/zbus/zbus.h>

#include "app/app_channels.h"
#include "app/app_services.h"
#include "app/app_svc.h"
#include "model/activity.h"
#include "model/alerts.h"
#include "model/attitude.h"
#include "model/climb.h"
#include "model/incident.h"
#include "model/loc_arbiter.h"
#include "model/power_metrics.h"
#include "model/radar.h"
#include "model/vecteur.h"
#include "model/fit_encode.h"
#include "model/crash_recovery.h"
#include "model/parcours.h"
#include "model/segment.h"
#include "model/user_settings.h"
#include "model/workout.h"
#include "rf/ble_fec_client.h"
#include "model_internal.h"

LOG_MODULE_REGISTER(model_svc, CONFIG_LOG_DEFAULT_LEVEL);

/*
 * The altitude Kalman chain needs about 2200 bytes (measured on the former
 * main_loop, docs/05); the rest is the zbus publish and the event handlers.
 */
#define MODEL_STACK_SIZE        4096
#define MODEL_INBOX_LEN         32
/** The screens get a new snapshot at least this often (clock, GNSS age) */
#define MODEL_STATE_PERIOD_MS   1000U
/** Default FTP until the settings give one (legacy UserSettings) */
#define MODEL_DEFAULT_FTP_W     200U
/** An external value older than this is lost (docs/16, Sensor externo) */
#define MODEL_EXT_MAX_AGE_MS    5000U

struct model_msg {
    const struct zbus_channel *chan;
    /* small messages travel by copy; the big ones are read from the channel */
    union {
        struct app_gnss_fix fix;
        struct app_baro baro;
        struct app_imu imu;
        struct app_mag mag;
        struct app_mag_cal mag_cal;
        struct app_ext_sensor ext;
        struct app_link_status link;
        struct app_power_status power;
        struct app_system_cmd cmd;
        struct app_system_state sys;
        struct app_phone_nav nav;
        struct app_radar radar;
    } u;
};

K_MSGQ_DEFINE(model_inbox, sizeof(struct model_msg), MODEL_INBOX_LEN, 4);

static struct model_ctx ctx;

/*
 * Totals, auto-pause and laps of the ride (`model/activity.h`). The model
 * owns it, as it owns everything else the ride is made of; the storage and
 * the interface read it from `chan_activity`.
 */
static struct activity act;
static uint32_t act_last_ms;

static enum activity_event step_activity(const attitude_t *att, const loc_data_t *loc);
static void announce_activity(enum activity_event ev, const attitude_t *att, const loc_data_t *loc);
static void publish_activity(enum activity_event ev, bool finished);
static uint8_t current_hr(void);
static void publish_state(void);

/* The thinned copy of the route the climb scan walks (model_internal.h) */
static struct {
    float dist_m[MODEL_CLIMB_SCAN_MAX];
    float alt_m[MODEL_CLIMB_SCAN_MAX];
    uint16_t n;
} climb_scan;

/** The snapshot is big (UI maps): it lives here, not on the stack */
static ui_model_t snapshot;

static void model_listener(const struct zbus_channel *chan)
{
    struct model_msg msg = {.chan = chan};
    size_t size = zbus_chan_msg_size(chan);

    if (size <= sizeof(msg.u)) {
        (void)memcpy(&msg.u, zbus_chan_const_msg(chan), size);
    }
    app_inbox_put(&model_inbox, &msg, "model");
}

ZBUS_LISTENER_DEFINE(model_lis, model_listener);
ZBUS_CHAN_ADD_OBS(chan_gnss_fix, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_gnss_sky, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_baro, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_imu, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_mag, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_mag_cal, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_ext_sensor, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_radar, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_link_status, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_pair_list, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_phone_nav, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_power_status, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_system_cmd, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_system_state, model_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_storage_info, model_lis, 3);

/* ==========================================================================
 * Mode machine: the rules in model/mode_fsm.c, the effects here
 * ========================================================================== */

static void publish_mode(void)
{
    struct app_mode_state m = {.mode = ctx.mode, .route = parcours_is_active(),
                               .recording = ctx.recording};

    (void)app_publish(&chan_mode, &m);
}

/* ---- what the machine of model/mode_fsm.c asks of this service ---- */

static void mode_op_publish(enum app_mode mode, void *user)
{
    ARG_UNUSED(user);
    ctx.mode = (uint8_t)mode;
    publish_mode();
}

static void mode_op_route_start(void *user)
{
    ARG_UNUSED(user);
    (void)parcours_start();
}

static void mode_op_route_stop(void *user)
{
    ARG_UNUSED(user);
    parcours_stop();
}

static void mode_op_refused(enum app_mode wanted, enum mode_refusal why, void *user)
{
    ARG_UNUSED(user);
    ARG_UNUSED(wanted);

    /* the rider is told why the key did nothing, instead of nothing happening */
    switch (why) {
    case MODE_REFUSED_NO_ROUTE:
        app_notify("MODO", "Carregue um percurso", NULL, false, 0U, APP_SIG_BAD);
        break;
    case MODE_REFUSED_RECORDING:
        app_notify("MODO", "Termine o pedal antes", NULL, false, 0U, APP_SIG_BAD);
        break;
    default:
        break;      /* the same mode, or one that does not exist: stay quiet */
    }
}

static void session_start(void);

/**
 * The ride ends on purpose: the lap that was open closes and the storage
 * hears it, which is what finishes the FIT with its session and lets the
 * card go (`svc/card_gate.h`). The saved ride is forgotten, so a reset
 * after this does not bring back a ride that was closed
 * (`legacy power_scheduler__shutdown()`).
 */
static void ride_close(void)
{
    activity_finish(&act);
    publish_activity(ACTIVITY_EVENT_NONE, true);
    crash_recovery_clear_saved_state();
}

/**
 * A new ride from nothing, attitude included, as the legacy resets it
 * (`legacy/source/model/BoucleZwift.h:23-36`); the storage opens a file of
 * its own for it at its first point.
 */
static void ride_open(void)
{
    activity_init(&act, (uint32_t)CONFIG_GNSS_AUTOLAP_M, IS_ENABLED(CONFIG_GNSS_AUTO_PAUSE));
    act_last_ms = 0U;
    attitude_reset();
    session_start();
    /*
     * A workout counts the seconds and the metres of the ride it started in,
     * which just went back to zero: it stops, and the trainer, if it was
     * taking its orders, is let go.
     */
    workout_stop(&ctx.wk);
    if (ctx.wk_target_w != 0U) {
        ctx.wk_target_w = 0U;
        (void)ble_fec_client_set_target_power(0U);
    }
    /*
     * The position of the source before means nothing to the new ride: the
     * status bar shows the GNSS off, and the pages wait on the GNSS screen,
     * until the first position of the new source (the PC in ZWIFT). The
     * arbiter starts over too, so its ages hold nothing from before.
     */
    ctx.have_fix_msg = false;
    ctx.have_pos = false;
    loc_arbiter_init(&ctx.arb);
    publish_activity(ACTIVITY_EVENT_NONE, false);
    LOG_INF("a new ride starts");
}

/** Entering or leaving ZWIFT (`model/mode_fsm.h`) ends a ride and starts one */
static void mode_op_ride_restart(void *user)
{
    ARG_UNUSED(user);

    ride_close();
    ride_open();
}

static const struct mode_fsm_ops mode_ops = {
    .publish = mode_op_publish,
    .route_start = mode_op_route_start,
    .route_stop = mode_op_route_stop,
    .ride_restart = mode_op_ride_restart,
    .refused = mode_op_refused,
};

static void set_mode(int32_t mode)
{
    (void)mode_fsm_select(&ctx.fsm, mode);
}

/* ==========================================================================
 * Handlers
 * ========================================================================== */

/**
 * @brief Open the route the interface chose, as the legacy does in PRC
 *
 * The list comes from the storage service, with the name of the file as it
 * is on the card (`legacy/source/sd/sd_functions.cpp:451`, `load_parcours`).
 */
/** The channel of this thread, for the loaders that take their time */
static int model_wdt_channel = -1;

static void model_feed_wdt(void)
{
    if (model_wdt_channel >= 0) {
        app_wdt_feed(model_wdt_channel);
    }
}

/**
 * Between two blocks of a segment record: each can wait for the flash to
 * erase 4 KB, and the record stops when the card is leaving
 * (storage_card_take()).
 */
static bool model_record_progress(void)
{
    model_feed_wdt();

    return !storage_card_leaving();
}

static void climb_scan_point(uint16_t index, float *dist_m, float *alt_m, void *user)
{
    ARG_UNUSED(user);
    *dist_m = climb_scan.dist_m[index];
    *alt_m = climb_scan.alt_m[index];
}

/** Walk the route once and write down where its climbs are */
static void find_climbs(void)
{
    uint16_t n = parcours_get_num_points();

    climb_scan.n = 0U;
    (void)memset(&ctx.climbs, 0, sizeof(ctx.climbs));
    if (n < 2U) {
        return;
    }

    uint16_t step = (uint16_t)(((uint32_t)n + MODEL_CLIMB_SCAN_MAX - 1U) / MODEL_CLIMB_SCAN_MAX);

    if (step < 1U) {
        step = 1U;
    }

    float total = 0.0f;
    const point_t *prev = parcours_get_point(0U);

    if (prev == NULL) {
        return;
    }

    float plat = prev->lat;
    float plon = prev->lon;

    climb_scan.dist_m[0] = 0.0f;
    climb_scan.alt_m[0] = prev->alt;
    climb_scan.n = 1U;

    for (uint16_t i = 1U; (i < n) && (climb_scan.n < MODEL_CLIMB_SCAN_MAX); i++) {
        const point_t *p = parcours_get_point(i);

        if (p == NULL) {
            break;
        }
        /* the distance follows every point, so thinning does not cut corners */
        total += distance_between(plat, plon, p->lat, p->lon);
        plat = p->lat;
        plon = p->lon;

        if (((i % step) == 0U) || (i == (n - 1U))) {
            climb_scan.dist_m[climb_scan.n] = total;
            climb_scan.alt_m[climb_scan.n] = p->alt;
            climb_scan.n++;
        }
    }

    uint8_t found = climb_find(&ctx.climbs, climb_scan.n, climb_scan_point, NULL);

    LOG_INF("route: %u climbs over %u m", (unsigned int)found, (unsigned int)total);
}

/**
 * @brief Open the structured session the interface chose
 *
 * Read line by line into `model/workout.c`, which flattens the repeats and
 * refuses the file whole if any line is wrong: a rider given half the plan
 * they wrote would ride the wrong session without knowing.
 */
static void load_selected_workout(int32_t index)
{
    char path[48];
    struct fs_file_t f;
    char line[80];
    size_t len = 0U;

    workout_init(&ctx.wk);
    ctx.wk_sel = -1;

    if ((index < 0) || ((uint8_t)index >= ctx.storage.nworkouts)) {
        publish_state();
        return;     /* the rider unloaded it */
    }

    (void)snprintf(path, sizeof(path), "/SD:/%s", ctx.storage.workout[index]);
    fs_file_t_init(&f);
    if (fs_open(&f, path, FS_O_READ) != 0) {
        app_notify("Treino", "Arquivo nao abriu", NULL, false, 0U, APP_SIG_BAD);
        return;
    }

    char buf[128];
    ssize_t got;
    bool ok = true;

    while (ok && ((got = fs_read(&f, buf, sizeof(buf))) > 0)) {
        for (ssize_t i = 0; ok && (i < got); i++) {
            char c = buf[i];

            if ((c == '\n') || (c == '\r')) {
                if (len > 0U) {
                    line[len] = '\0';
                    ok = workout_parse_line(&ctx.wk, line);
                    len = 0U;
                }
            } else if (len < (sizeof(line) - 1U)) {
                line[len] = c;
                len++;
            } else {
                ok = false;     /* a line longer than any session needs */
            }
        }
        model_feed_wdt();
    }
    if (ok && (len > 0U)) {
        line[len] = '\0';
        ok = workout_parse_line(&ctx.wk, line);
    }
    (void)fs_close(&f);

    if (!ok || !workout_parse_end(&ctx.wk)) {
        workout_init(&ctx.wk);
        app_notify("Treino", "Arquivo invalido", NULL, false, 0U, APP_SIG_BAD);
        return;
    }

    ctx.wk_sel = index;
    LOG_INF("workout %s loaded, %u steps", workout_name(&ctx.wk), workout_steps(&ctx.wk));
    app_notify("Treino", workout_name(&ctx.wk), NULL, true, 0U, APP_SIG_INFO);
    publish_state();
}

/**
 * @brief Run the session over this epoch, and drive the trainer
 *
 * ERG only while the device is indoors: asking a trainer for watts while
 * the rider is on the road would be asking a machine that is not there,
 * and a session by heart rate or cadence sets no watts at all. The steps
 * count the seconds and the metres of the ride (`model/activity.h`), which
 * do not jump when a crash brings the model's distance back.
 */
static void run_workout(uint32_t ride_s, float ride_m)
{
    if (!workout_is_loaded(&ctx.wk)) {
        return;
    }

    enum wk_event ev = workout_update(&ctx.wk, ride_s, ride_m);

    if (ev == WK_EVENT_DONE) {
        app_notify("Treino", "Terminado", NULL, true, 0U, APP_SIG_GOOD);
        (void)ble_fec_client_set_target_power(0U);
        return;
    }
    if (ev == WK_EVENT_STEP) {
        const struct workout_step *st = workout_current(&ctx.wk);

        app_notify("Treino", (st != NULL) ? st->label : NULL, NULL, true, 0U, APP_SIG_INFO);
    }

    if (ctx.mode != APP_MODE_ID_FEC) {
        /* the trainer takes orders only in FEC: in ZWIFT the PC drives it */
        return;
    }

    uint16_t target = workout_target_power(&ctx.wk);

    if ((target != 0U) && (target != ctx.wk_target_w)) {
        ctx.wk_target_w = target;
        (void)ble_fec_client_set_target_power(target);
        LOG_INF("ERG: asking the trainer for %u W", target);
    }
}

static void load_selected_route(void)
{
    char path[48];

    if ((ctx.route_sel < 0) || ((uint8_t)ctx.route_sel >= ctx.storage.nroutes)) {
        return;
    }

    (void)snprintf(path, sizeof(path), "/SD:/%s", ctx.storage.route[ctx.route_sel]);

    if (parcours_load(path) != APP_OK) {
        LOG_WRN("route %s did not load", path);
        app_notify("PRC", "Percurso nao abriu", NULL, false, 0U, APP_SIG_BAD);
        /*
         * A failed load may have taken the route that was there with it, so
         * the machine hears the truth and not an assumption: with no route
         * left it drops a rider who was in PRC back to the free ride.
         */
        mode_fsm_set_route_loaded(&ctx.fsm, parcours_is_loaded());
        return;
    }

    LOG_INF("route %s loaded", path);
    find_climbs();
    mode_fsm_set_route_loaded(&ctx.fsm, true);
    if (ctx.mode == APP_MODE_ID_PRC) {
        (void)parcours_start();
    }
    publish_mode();
}

static void publish_state(void)
{
    model_ui_fill(&ctx, &snapshot);
    (void)app_publish(&chan_model_state, &snapshot);

    /*
     * Whoever is not the interface only needs to know whether a ride is
     * being recorded, and only when that changes: the radio refuses an
     * update over the air in the middle of one (`model/dfu_state.c`).
     */
    if (snapshot.status.recording != ctx.recording) {
        ctx.recording = snapshot.status.recording;
        /* rule 2 of model/mode_fsm.h needs to know a ride is under way */
        mode_fsm_set_recording(&ctx.fsm, ctx.recording);
        publish_mode();
    }
}

/** loc_data_t of the model from a GNSS epoch */
static void fix_to_loc(const struct app_gnss_fix *f, loc_data_t *loc)
{
    loc->lat = (float)((double)f->lat_e7 * 1e-7);
    loc->lon = (float)((double)f->lon_e7 * 1e-7);
    loc->alt = (float)f->alt_mm / 1000.0f;
    loc->speed = (float)f->speed_mms * 0.0036f;
    loc->course = (float)f->course_mdeg / 1000.0f;
    loc->timestamp = f->uptime_ms;
}

/**
 * The segment list follows the card (`storage.gen`): read again here, in
 * the only thread that touches the segments, and never under a segment
 * being ridden, whose run would be lost; dropped while the card is out, so
 * the allocator opens no file of a card that is not there. Until
 * 2026-12-10 the storage thread read it, appending to the list the model
 * was riding on: every reading after the first doubled the segments.
 */
static void segments_follow_card(void)
{
    if (!ctx.storage.mounted) {
        if (ctx.seg_count > 0U) {
            segment_unload_all();
            ctx.seg_count = 0U;
        }
        return;
    }
    if ((ctx.storage.gen == ctx.seg_gen) || segment_is_any_active()) {
        return;
    }
    /* the reading finishes or drops a record a cut left: it writes too */
    if (!storage_card_take()) {
        return;     /* the card is leaving: the next position tries again */
    }
    int n = segment_load_all();

    storage_card_give();
    ctx.seg_count = (n > 0) ? (uint16_t)n : 0U;
    ctx.seg_gen = ctx.storage.gen;
}

static void on_fix(const struct app_gnss_fix *f)
{
    uint32_t now = k_uptime_get_32();

    if (f->time_valid) {
        /* the clock, whichever source the position comes from */
        ctx.rx_date.date = ((uint32_t)f->day * 10000U) + ((uint32_t)f->month * 100U) + f->year2;
        ctx.rx_date.secj = ((uint32_t)f->hour * 3600U) + ((uint32_t)f->minute * 60U) +
                           (f->millisecond / 1000U);
        ctx.rx_date.timestamp = f->uptime_ms;
        ctx.rx_time = true;
    }
    if (ctx.in_msc) {
        return;     /* the ride closed with the card going to the PC */
    }

    bool zwift = (ctx.mode == APP_MODE_ID_ZWIFT);

    /*
     * The state the status bar and the GNSS screen show: the receiver's
     * own, whichever source the position comes from, or the PC's in ZWIFT,
     * which rides on the PC alone. A position of the phone says nothing of
     * the receiver and never lands here.
     */
    if (!f->phone && (f->sim == zwift)) {
        ctx.fix = *f;
        ctx.have_fix_msg = true;
        if (f->fix) {
            ctx.fix_uptime_ms = f->uptime_ms;
        }
    }
    if (!zwift && f->time_valid) {
        /*
         * The date of the ride follows the receiver's time even while no
         * position is taken, as the legacy's does
         * (`legacy/source/model/Locator.cpp:236-240`)
         */
        attitude_update_datetime(&ctx.rx_date);
    }

    /*
     * Which source the model listens to is the rule of the legacy, in
     * `model/loc_arbiter.c` with its own tests: a simulated ride wins and
     * holds the floor for two seconds between its frames, so the receiver
     * cannot slip a position in and make the bike jump; an epoch of the
     * receiver is a position only with a fix, and the phone is heard only
     * while the receiver has none.
     */
    if (f->sim) {
        loc_arbiter_feed(&ctx.arb, LOC_ARB_SIM, now);
    } else if (f->phone) {
        /* the phone, over the Location and Navigation service */
        loc_arbiter_feed(&ctx.arb, LOC_ARB_LNS, now);
    } else {
        loc_arbiter_receiver(&ctx.arb, f->fix, now);
    }

    enum loc_arb_src src = loc_arbiter_pick(&ctx.arb, now, loc_arbiter_rx_fix(&ctx.arb, now));

    if (src == LOC_ARB_NONE) {
        return;
    }

    /*
     * ZWIFT rides on the PC alone and every other mode drops the PC, as the
     * loop of the legacy does (`legacy/source/model/BoucleCRS.cpp:80-98`): a
     * stray `$LOC` on the road neither moves the rider nor ages the status
     * bar, and an epoch of the receiver caught on the way into ZWIFT does
     * not land in the ride of the PC.
     */
    if (zwift != (src == LOC_ARB_SIM)) {
        return;
    }

    ctx.pos = *f;
    ctx.have_pos = true;

    if (loc_arbiter_aid_due(&ctx.arb)) {
        /*
         * The fifth phone position in a row goes to the receiver as a place
         * to start from, as the host aiding of the legacy
         * (`legacy/source/model/Locator.cpp:215-217`); the GNSS service
         * passes it on only to a receiver awake.
         */
        struct app_gnss_aid aid = {.lat_e7 = f->lat_e7, .lon_e7 = f->lon_e7, .alt_mm = f->alt_mm};

        (void)app_publish(&chan_gnss_aid, &aid);
    }

    if (zwift) {
        /*
         * The time of a point of the PC is the last time of the receiver
         * plus the seconds of the PC, on the receiver's date
         * (`legacy/source/Model.cpp:133-135`). Past midnight the seconds
         * run over 86400, as in the legacy, and the FIT time takes them as
         * they come; without any time of the receiver the date stays zero
         * and the storage writes no FIT, as for a ride with no time.
         */
        date_data_t date = ctx.rx_date;

        date.secj += f->sim_secj;
        date.timestamp = f->uptime_ms;
        attitude_update_datetime(&date);
    }
    if (!f->fix) {
        return;     /* never: only a position with a fix is fed */
    }

    loc_data_t loc;

    fix_to_loc(f, &loc);
    if (zwift) {
        (void)attitude_update_sim(&loc);
    } else if (mode_fsm_is_outdoor(&ctx.fsm)) {
        (void)attitude_update_gps(&loc);
    } else {
        return;     /* FEC: the trainer drives the ride, a position means nothing */
    }
    segments_follow_card();
    if (ctx.seg_count > 0U) {
        /*
         * The allocator first, as the legacy does in its own loop
         * (`legacy/source/model/BoucleCRS.cpp:121`): it opens the file of a
         * segment the rider is coming to and drops the ones left behind.
         */
        (void)segment_run_allocator(loc.lat, loc.lon);
        (void)segment_update(&loc);
        /*
         * A segment beaten keeps the rider's effort as its reference
         * (model/segment_record.h), written here, in the thread that owns
         * the segment files, with the card held: the storage does not
         * unmount under a record, and the record stops at its next block
         * when the card is leaving (storage_card_take()).
         */
        if (segment_has_records()) {
            bool held = ctx.storage.mounted && !ctx.shutting_down && storage_card_take();
            uint8_t saved = segment_save_records(held);

            if (held) {
                storage_card_give();
            }
            if (saved > 0U) {
                app_notify("SEG", "Recorde gravado", NULL, true, 0U, APP_SIG_NONE);
            }
        }
    }
    if ((ctx.mode == APP_MODE_ID_PRC) && parcours_is_active()) {
        parcours_update(loc.lat, loc.lon, loc.alt);

        /* where the rider stands on the climb ahead (`model/climb.h`) */
        nav_info_t nav;
        bool was_on = ctx.climb.on_climb;
        uint8_t was_idx = ctx.climb.index;

        if (parcours_get_nav_info(&nav) == APP_OK) {
            climb_update(&ctx.climb, &ctx.climbs, nav.dist_completed, loc.alt);
            ctx.climb.ahead_grade_pct = climb_grade_ahead(climb_scan.n, climb_scan_point, NULL,
                                                          nav.dist_completed);
            if (ctx.climb.on_climb && (!was_on || (was_idx != ctx.climb.index))) {
                /* the foot of a climb: tell the rider what is coming */
                const struct climb *c = &ctx.climbs.c[ctx.climb.index];
                char what[24];
                char how[16];

                (void)snprintf(what, sizeof(what), "%.1f km a %.0f%%",
                               (double)(climb_length(c) / 1000.0f), (double)climb_grade(c));
                (void)snprintf(how, sizeof(how), "%d m", (int)climb_gain(c));
                app_notify("Subida", what, how, false, 0U, APP_SIG_INFO);
            }
        }
    } else if (ctx.climb.on_climb) {
        (void)memset(&ctx.climb, 0, sizeof(ctx.climb));
    }

    /* the vehicles behind age whether a frame came or not */
    radar_tick(&ctx.rad, k_uptime_get_32());

    bool restored = attitude_take_fdir_notice();

    if (restored) {
        /* the legacy shows "FDIR / Attitude restored" (`Attitude.cpp:410`) */
        app_notify("FDIR", "Atitude restaurada", NULL, true, 0U, APP_SIG_NONE);
    }

    /* one log point per epoch; the storage keeps one per 15 m (sd_logger) */
    attitude_t att;

    if (attitude_get(&att) == APP_OK) {
        if (restored) {
            /*
             * The distance and the climb of the ride the crash cut came
             * back in one step, and that ride's file was closed at the
             * mount (`model/fit_repair.h`). This ride, with its laps, its
             * file, its workout and its alerts, counts on from here
             * (`model/activity.h`); the screens and the text log keep the
             * whole day, as the legacy does.
             */
            activity_rebase(&act, att.dist, att.climb);
        }

        /* the ride takes the epoch first: the point carries its distance */
        enum activity_event ev = step_activity(&att, &loc);
        attitude_ext_t ext;
        struct app_log_point p = {
            .loc = loc,
            .date = att.date,
            .power_w = model_ride_power_w(&ctx, &att),
            .hr_bpm = ctx.ext[APP_EXT_HR].hr_bpm,
            .cadence_rpm = ctx.ext[APP_EXT_BSC].cadence_rpm,
            .filt_alt = attitude_get_elevation(),
            .vit_asc = att.vit_asc,
            .slope_pct = att.slope,
            .dist_m = att.dist,
            .climb_m = att.climb,
            .ride_dist_m = activity_ride(&act)->dist_m,
            .fit_time = fit_time_from_date(att.date.date, att.date.secj),
        };

        (void)memcpy(p.rough, ctx.rough, sizeof(p.rough));

        if (attitude_get_ext(&ext) == APP_OK) {
            p.baro_alt = ext.baro_altitude;
            p.alpha_bar = ext.alpha_bar;
            p.alpha_zero = ext.alpha_zero;
            p.baro_corr = ext.baro_correction;
            p.b_rough = ext.baro_roughness;
        } else {
            p.baro_alt = loc.alt;
        }
        (void)app_publish(&chan_log_point, &p);

        /*
         * After the point, not before: the storage writes the record of
         * this epoch first, so a lap that closes here lands after the
         * records that belong to it.
         */
        announce_activity(ev, &att, &loc);
    }
}

static void on_ext(const struct app_ext_sensor *e)
{
    if (e->kind >= APP_EXT_KINDS) {
        return;
    }
    ctx.ext[e->kind] = *e;
    ctx.ext_uptime_ms[e->kind] = e->uptime_ms;

    switch (e->kind) {
    case APP_EXT_HR:
        attitude_update_hrm(e->hr_bpm, true);
        if (e->rr_ms > 0U) {
            hrm_info_t hrm = {.bpm = e->hr_bpm, .rr_interval = e->rr_ms,
                              .timestamp = e->uptime_ms, .connected = true};

            rr_zone_add_data(&ctx.rr, &hrm);
        }
        break;
    case APP_EXT_POWER:
        /*
         * The rider's own power meter, outdoors. It wins over the estimate
         * of `model/power_estimate.c`, which guesses watts from speed,
         * slope and weight and cannot know the wind or what gear is
         * turning. `model_ride_power_w()` is what picks between the two.
         * The zones take it as they take the trainer's.
         */
        power_zone_add_data(&ctx.zones, e->power_w, e->uptime_ms);
        publish_state();
        break;
    case APP_EXT_FEC:
        /*
         * legacy BoucleFEC::run_internal() (BoucleFEC.cpp:75): the power zones
         * take every trainer update, whatever the power; PowerZone leaves out
         * what falls outside 50 to 1950 W but moves its clock
         */
        if (ctx.mode == APP_MODE_ID_FEC) {
            power_zone_add_data(&ctx.zones, e->power_w, e->uptime_ms);
            publish_state();
        }
        break;
    default:
        break;
    }
}

/**
 * The alarm and the crash detection, once a second with the IMU message.
 *
 * Not a safety device: what it is and what it is not, in
 * `model/incident.h`. The rider is warned and can always say no.
 */
/** A segment starts or ends (segment.c calls it in this thread): the buzzer and the LED */
static void on_segment(const segment_t *seg)
{
    if (seg->status == SEG_START) {
        app_signal(APP_SIG_SEG_START);
    } else if (seg->status == SEG_FIN) {
        /* ahead only above zero (legacy BoucleCRS.cpp:140-149) */
        app_signal((seg->advance > 0.0f) ? APP_SIG_SEG_AHEAD : APP_SIG_SEG_BEHIND);
    } else {
        /* no other change is told */
    }
}

static void on_incident(const struct app_imu *imu)
{
    attitude_t att;
    struct incident_sample s = {
        .peak_g = imu->peak_g,
        .still_g = imu->still_g,
        .speed_kmh = (attitude_get(&att) == APP_OK) ? att.loc.speed : 0.0f,
    };

    enum incident_event ev = incident_update(&ctx.inc, &s, MODEL_STATE_PERIOD_MS);

    /* an alarm or a crash countdown must not die by the power-off (app/app_svc.h) */
    if (incident_state(&ctx.inc) != (uint8_t)INCIDENT_OFF) {
        power_svc_hold();
    }

    switch (ev) {
    case INCIDENT_EVENT_ALARM:
        app_notify("ALARME", "A bicicleta se moveu", NULL, true, 0U, APP_SIG_NONE);
        break;
    case INCIDENT_EVENT_COUNTING:
        app_notify("QUEDA?", "Toque para cancelar", NULL, true, 0U, APP_SIG_NONE);
        break;
    case INCIDENT_EVENT_CRASH:
        /* the phone is told by the radio service, which reads the model */
        app_notify("QUEDA", "Sem resposta", NULL, true, 0U, APP_SIG_NONE);
        break;
    default:
        break;
    }
}

static void on_imu(const struct app_imu *imu)
{
    on_incident(imu);
    ctx.pitch_deg = imu->pitch_deg;
    (void)memcpy(ctx.rough, imu->rough, sizeof(ctx.rough));
    (void)attitude_update_imu(ctx.heading_valid ? ctx.heading_deg : 0.0f, imu->pitch_deg,
                              imu->roll_deg);

    /* slope history of CRS page 3, one sample a second (legacy fxos pitch buffer) */
    float pct = tanf(imu->pitch_deg * 0.0174533f) * 100.0f;
    int8_t v = (int8_t)((pct > 100.0f) ? 100 : ((pct < -100.0f) ? -100 : (int)pct));

    if (ctx.pitch_histo_n < UI_HISTO_MAX) {
        ctx.pitch_histo[ctx.pitch_histo_n++] = v;
    } else {
        (void)memmove(&ctx.pitch_histo[0], &ctx.pitch_histo[1], UI_HISTO_MAX - 1U);
        ctx.pitch_histo[UI_HISTO_MAX - 1U] = v;
    }
}

/** One frame of the rear radar (`model/radar.h`) */
static void on_radar(const struct app_radar *in)
{
    uint32_t now = k_uptime_get_32();

    radar_set_link(&ctx.rad, in->linked, now);
    if (!in->linked) {
        return;
    }

    struct radar_frame f = {.n = (in->n < RADAR_TARGETS_MAX) ? in->n : RADAR_TARGETS_MAX};

    for (uint8_t i = 0U; i < f.n; i++) {
        f.t[i].id = in->id[i];
        f.t[i].range_m = in->range_m[i];
        f.t[i].closing_kmh = in->closing_kmh[i];
        f.t[i].level = in->level[i];
        f.t[i].side = in->side[i];
    }
    radar_feed(&ctx.rad, &f, now);
}

/** Fill the compact form the channel carries from a set of totals */
static void fill_totals(struct app_totals *out, const struct activity_totals *t)
{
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

/** Tell the storage and the interface where the ride stands */
static void publish_activity(enum activity_event ev, bool finished)
{
    struct app_activity msg = {
        .lap_dist_m = act.lap.dist_m,
        .lap_timer_ms = act.lap.timer_ms,
        .laps = act.laps,
        .event = (uint8_t)ev,
        .running = act.running,
        .finished = finished,
    };

    fill_totals(&msg.ride, activity_ride(&act));
    fill_totals(&msg.lap, activity_lap(&act));
    /* the snapshot of the screens reads it from here (model_ui.c) */
    ctx.act = msg;
    (void)app_publish(&chan_activity, &msg);
}

/** One epoch of the ride: totals, auto-pause and the automatic lap */
/** What the screen says for each alert the rider set */
static const char *const alert_text[ALERT_COUNT] = {
    [ALERT_HR_HIGH] = "FC alta",
    [ALERT_HR_LOW] = "FC baixa",
    [ALERT_POWER_HIGH] = "Potencia alta",
    [ALERT_POWER_LOW] = "Potencia baixa",
    [ALERT_SPEED_HIGH] = "Velocidade alta",
    [ALERT_SPEED_LOW] = "Velocidade baixa",
    [ALERT_CADENCE_HIGH] = "Cadencia alta",
    [ALERT_CADENCE_LOW] = "Cadencia baixa",
    [ALERT_DISTANCE] = "Distancia",
    [ALERT_TIME] = "Tempo",
    [ALERT_DRINK] = "Beba agua",
    [ALERT_EAT] = "Coma algo",
};

/**
 * @brief Run the rider's alerts over this epoch
 *
 * The interval alerts are fed **moving** time, so an hour at a cafe does
 * not bring the next reminder any closer (`model/alerts.h`), and the
 * distance of the ride, so the kilometres a crash brings back to the model
 * do not ring one either.
 */
static void run_alerts(const attitude_t *att, const loc_data_t *loc, uint32_t now)
{
    struct alert_sample as = {
        .hr_bpm = current_hr(),
        .power_w = model_ride_power_w(&ctx, att),
        .speed_kmh10 = (uint16_t)((loc->speed * 10.0f) + 0.5f),
        .cadence_rpm = ctx.ext[APP_EXT_BSC].cadence_rpm,
        .dist_m = activity_ride(&act)->dist_m,
        .moving_s = activity_ride(&act)->timer_ms / 1000U,
    };

    uint32_t fired = alerts_update(&ctx.alerts, &as, now);

    for (unsigned int i = 0U; (fired != 0U) && (i < ALERT_COUNT); i++) {
        if ((fired & (1U << i)) != 0U) {
            app_notify("Alerta", alert_text[i], NULL, false, 0U, APP_SIG_WARN);
        }
    }
}

/**
 * The ride takes one epoch: the activity, and the power metrics over its
 * moving time. Before the point of the epoch is published, because the
 * point carries the distance of the ride for the FIT.
 */
static enum activity_event step_activity(const attitude_t *att, const loc_data_t *loc)
{
    uint32_t now = k_uptime_get_32();
    uint32_t dt = (act_last_ms != 0U) ? (now - act_last_ms) : 0U;

    act_last_ms = now;

    struct activity_sample s = {
        .time = fit_time_from_date(att->date.date, att->date.secj),
        .speed_kmh = loc->speed,
        .dist_m = att->dist,
        .climb_m = att->climb,
        .alt_m = attitude_get_elevation(),
        .power_w = model_ride_power_w(&ctx, att),
        .hr_bpm = ctx.ext[APP_EXT_HR].hr_bpm,
        .cadence_rpm = ctx.ext[APP_EXT_BSC].cadence_rpm,
    };

    enum activity_event ev = activity_update(&act, &s, dt);

    /*
     * One sample a second of **moving** time into the power metrics: the
     * timer of the activity already leaves the pauses out, so a stop at the
     * traffic lights cannot feed zeros and drag the rolling average down
     * (`model/power_metrics.h`). A late epoch catches up second by second,
     * up to a window's worth; past that the gap is long enough that
     * pretending the power held would be a lie.
     */
    uint32_t moving_s = activity_ride(&act)->timer_ms / 1000U;

    if (moving_s > ctx.pm_last_s) {
        uint32_t missing = moving_s - ctx.pm_last_s;

        if (missing > PM_WINDOW_S) {
            missing = PM_WINDOW_S;
        }
        for (uint32_t i = 0U; i < missing; i++) {
            power_metrics_add(&ctx.pm, s.power_w);
        }
        ctx.pm_last_s = moving_s;
    }

    return ev;
}

/** What the epoch of the ride sets off, once its point is published */
static void announce_activity(enum activity_event ev, const attitude_t *att, const loc_data_t *loc)
{
    const struct activity_totals *ride = activity_ride(&act);

    if (ev == ACTIVITY_EVENT_LAP) {
        app_notify("Volta", NULL, NULL, false, 0U, APP_SIG_INFO);
    }
    run_alerts(att, loc, k_uptime_get_32());
    run_workout(ride->timer_ms / 1000U, ride->dist_m);
    publish_activity(ev, false);
}

/**
 * A compass calibration that passed (model/mag_cal.h): the sensors already
 * use it, and the model, the one writer of the settings, keeps it for the
 * next start, in the field where the legacy kept it (`fxos.cpp:293-300`).
 */
static void store_mag_cal(const struct app_mag_cal *c)
{
    user_settings_t *settings = user_settings_get_global();
    mag_cal_t mc = {.calib = {c->offset[0], c->offset[1], c->offset[2]}};

    user_settings_set_mag_cal(settings, &mc);
    if (user_settings_save(settings) != APP_OK) {
        LOG_WRN("compass calibration not saved: it holds until the device turns off");
    }
}

static void on_command(const struct app_system_cmd *cmd)
{
    user_settings_t *settings = user_settings_get_global();

    switch (cmd->id) {
    case APP_CMD_SET_MODE:
        set_mode(cmd->arg);
        break;
    case APP_CMD_ROUTE_SELECT:
        ctx.route_sel = (int8_t)cmd->arg;
        load_selected_route();
        break;
    case APP_CMD_WORKOUT_SELECT:
        load_selected_workout(cmd->arg);
        break;
    case APP_CMD_WORKOUT_START:
        /*
         * The distance of the ride, as run_workout() gives it: not the one of
         * the model, which a crash restore lifts by what the day had ridden.
         */
        workout_start(&ctx.wk, activity_ride(&act)->timer_ms / 1000U, activity_ride(&act)->dist_m);
        ctx.wk_target_w = 0U;
        publish_state();
        break;
    case APP_CMD_WORKOUT_STOP:
        workout_stop(&ctx.wk);
        ctx.wk_target_w = 0U;
        (void)ble_fec_client_set_target_power(0U);
        publish_state();
        break;
    case APP_CMD_SET_ALERT: {
        uint8_t id = (uint8_t)(((uint32_t)cmd->arg >> 16) & 0xFFU);
        uint16_t value = (uint16_t)((uint32_t)cmd->arg & 0xFFFFU);

        alerts_set(&ctx.alerts, (enum alert_id)id, value, value > 0U);
        user_settings_set_alert(settings, id, value);
        break;
    }
    case APP_CMD_SET_FTP:
        user_settings_set_ftp(settings, (uint16_t)cmd->arg);
        power_zone_set_ftp(&ctx.zones, (uint16_t)cmd->arg);
        power_metrics_set_ftp(&ctx.pm, (uint16_t)cmd->arg);
        (void)user_settings_save(settings);
        break;
    case APP_CMD_SET_WEIGHT:
        /* stored in hectograms (UserSettings) */
        user_settings_set_weight(settings, (uint16_t)(cmd->arg * 10));
        attitude_set_rider_weight((float)cmd->arg);
        (void)user_settings_save(settings);
        break;
    case APP_CMD_ALARM_TOGGLE:
        incident_arm(&ctx.inc, !incident_is_armed(&ctx.inc));
        app_notify("Alarme", incident_is_armed(&ctx.inc) ? "Armado" : "Desarmado", NULL, false, 0U,
                   APP_SIG_INFO);
        break;
    case APP_CMD_KEY:
        /*
         * Any key answers the device: it silences the alarm and cancels a
         * crash countdown, because a rider who can press a key is there.
         */
        if (incident_state(&ctx.inc) != INCIDENT_OFF) {
            incident_cancel(&ctx.inc);
        }
        break;
    case APP_CMD_LAP:
        if (activity_lap_now(&act)) {
            publish_activity(ACTIVITY_EVENT_LAP, false);
            app_notify("Volta", NULL, NULL, false, 0U, APP_SIG_INFO);
        }
        break;
    case APP_CMD_ZOOM:
        if ((cmd->arg > 0) && (ctx.zoom < 5U)) {
            ctx.zoom++;
        } else if ((cmd->arg < 0) && (ctx.zoom > 1U)) {
            ctx.zoom--;
        }
        break;
    default:
        return;
    }
    publish_state();
}

static void on_system_state(const struct app_system_state *s)
{
    if (ctx.shutting_down) {
        return;
    }
    if (s->state == APP_SYS_MSC) {
        /*
         * The card goes to the PC, and the ride ends there, as the legacy
         * stops its loop for it (`legacy/source/Model.cpp:246-250`).
         */
        if (!ctx.in_msc) {
            ctx.in_msc = true;
            ride_close();
        }
        return;
    }
    if (s->state == APP_SYS_ON) {
        /* the cable left: where the legacy resets, a new ride starts */
        if (ctx.in_msc) {
            ctx.in_msc = false;
            ride_open();
        }
        return;
    }
    if (s->state != APP_SYS_SHUTDOWN) {
        return;
    }
    ctx.shutting_down = true;

    /* already closed on the way into MSC: the FIT was finished then */
    if (!ctx.in_msc) {
        ride_close();
    }

    struct app_shutdown_ack ack = {.svc = APP_SVC_MODEL};

    (void)app_publish(&chan_shutdown_ack, &ack);
}

static void handle(struct model_msg *msg)
{
    const struct zbus_channel *chan = msg->chan;

    if (chan == &chan_system_state) {
        on_system_state(&msg->u.sys);
        return;
    }
    if (ctx.shutting_down) {
        return;
    }
    if (chan == &chan_gnss_fix) {
        on_fix(&msg->u.fix);
        publish_state();
    } else if (chan == &chan_baro) {
        (void)attitude_update_baro(msg->u.baro.pressure_pa, msg->u.baro.temp_c);
    } else if (chan == &chan_imu) {
        on_imu(&msg->u.imu);
    } else if (chan == &chan_mag) {
        ctx.heading_valid = msg->u.mag.valid;
        ctx.heading_deg = msg->u.mag.heading_deg;
    } else if (chan == &chan_mag_cal) {
        store_mag_cal(&msg->u.mag_cal);
    } else if (chan == &chan_ext_sensor) {
        on_ext(&msg->u.ext);
    } else if (chan == &chan_radar) {
        on_radar(&msg->u.radar);
    } else if (chan == &chan_link_status) {
        if (msg->u.link.kind < APP_EXT_KINDS) {
            ctx.link[msg->u.link.kind] = msg->u.link;
            attitude_update_hrm(ctx.ext[APP_EXT_HR].hr_bpm,
                                ctx.link[APP_EXT_HR].link == APP_LINK_CONNECTED);
        }
    } else if (chan == &chan_power_status) {
        ctx.power = msg->u.power;
        if (ctx.power.gauge) {
            attitude_update_battery(ctx.power.pct, (float)ctx.power.mv);
        }
    } else if (chan == &chan_phone_nav) {
        ctx.nav = msg->u.nav;
    } else if (chan == &chan_system_cmd) {
        on_command(&msg->u.cmd);
    } else if (chan == &chan_gnss_sky) {
        (void)zbus_chan_read(chan, &ctx.sky, K_MSEC(10));
    } else if (chan == &chan_pair_list) {
        (void)zbus_chan_read(chan, &ctx.pair, K_MSEC(10));
        publish_state();
    } else if (chan == &chan_storage_info) {
        (void)zbus_chan_read(chan, &ctx.storage, K_MSEC(10));
        segments_follow_card();
    } else {
        /* a channel added to the listener without a handler */
    }
}

/**
 * @brief The power of the ride: the meter when there is one, else the guess
 *
 * A rider with a power meter gets what the meter says. Without one — or
 * when it has gone quiet for more than `MODEL_EXT_MAX_AGE_MS` — the ride
 * falls back to the estimate of `model/power_estimate.c`, the formula of
 * the legacy over speed, slope and rider weight, which is the best that can
 * be done without a sensor but cannot know the wind or the gear.
 *
 * Indoors the trainer is the meter, and it already reports through
 * `APP_EXT_FEC`; a separate crank meter, if the rider has one, wins over
 * the trainer because it measures the rider and not the flywheel.
 */
uint16_t model_ride_power_w(const struct model_ctx *c, const attitude_t *att)
{
    uint32_t now = k_uptime_get_32();

    if (c != NULL) {
        if ((c->link[APP_EXT_POWER].link == APP_LINK_CONNECTED) &&
            ((now - c->ext_uptime_ms[APP_EXT_POWER]) <= MODEL_EXT_MAX_AGE_MS)) {
            return c->ext[APP_EXT_POWER].power_w;
        }

        if ((c->link[APP_EXT_FEC].link == APP_LINK_CONNECTED) &&
            ((now - c->ext_uptime_ms[APP_EXT_FEC]) <= MODEL_EXT_MAX_AGE_MS)) {
            return c->ext[APP_EXT_FEC].power_w;
        }
    }

    /* the estimate is signed too: going downhill it is below zero */
    if ((att == NULL) || (att->pwr <= 0)) {
        return 0U;
    }

    return (uint16_t)att->pwr;
}

uint8_t model_ride_cadence_rpm(const struct model_ctx *c)
{
    uint32_t now = k_uptime_get_32();

    if (c == NULL) {
        return 0U;
    }

    /*
     * A crank power meter counts the pedals too, so a rider with one needs
     * no separate cadence sensor. The dedicated sensor wins when both are
     * there, because that is what the rider fitted it for.
     */
    if ((c->link[APP_EXT_BSC].link == APP_LINK_CONNECTED) &&
        ((now - c->ext_uptime_ms[APP_EXT_BSC]) <= MODEL_EXT_MAX_AGE_MS) &&
        (c->ext[APP_EXT_BSC].cadence_rpm > 0U)) {
        return c->ext[APP_EXT_BSC].cadence_rpm;
    }

    if ((c->link[APP_EXT_POWER].link == APP_LINK_CONNECTED) &&
        ((now - c->ext_uptime_ms[APP_EXT_POWER]) <= MODEL_EXT_MAX_AGE_MS)) {
        return c->ext[APP_EXT_POWER].cadence_rpm;
    }

    if ((c->link[APP_EXT_FEC].link == APP_LINK_CONNECTED) &&
        ((now - c->ext_uptime_ms[APP_EXT_FEC]) <= MODEL_EXT_MAX_AGE_MS)) {
        return c->ext[APP_EXT_FEC].cadence_rpm;
    }

    return 0U;
}

/** Heart rate of a connected strap with fresh data, else 0 */
static uint8_t current_hr(void)
{
    if ((ctx.link[APP_EXT_HR].link != APP_LINK_CONNECTED) ||
        ((k_uptime_get_32() - ctx.ext_uptime_ms[APP_EXT_HR]) > MODEL_EXT_MAX_AGE_MS)) {
        return 0U;
    }
    return ctx.ext[APP_EXT_HR].hr_bpm;
}

static void model_thread(void *p1, void *p2, void *p3)
{
    ARG_UNUSED(p1);
    ARG_UNUSED(p2);
    ARG_UNUSED(p3);

    struct model_msg msg;
    uint32_t last_state_ms = 0U;

    /* CRS, as the legacy after the boot (main.cpp: boucle__change_mode) */
    mode_fsm_init(&ctx.fsm, &mode_ops);

    loc_arbiter_init(&ctx.arb);
    activity_init(&act, (uint32_t)CONFIG_GNSS_AUTOLAP_M,
                  IS_ENABLED(CONFIG_GNSS_AUTO_PAUSE));
    incident_init(&ctx.inc, IS_ENABLED(CONFIG_GNSS_CRASH_DETECT));
    /* so the status bar does not open showing the ride as paused */
    publish_activity(ACTIVITY_EVENT_NONE, false);

    int wdt = app_wdt_add("model");

    /* a course of megabytes takes longer than the watchdog allows */
    model_wdt_channel = wdt;
    parcours_set_progress(model_feed_wdt);
    segment_set_progress(model_record_progress);

    for (;;) {
        uint32_t now = k_uptime_get_32();
        uint32_t since = now - last_state_ms;
        uint32_t wait = (since >= MODEL_STATE_PERIOD_MS) ? 0U : (MODEL_STATE_PERIOD_MS - since);

        if (app_inbox_get(&model_inbox, &msg, wdt, wait) == 0) {
            handle(&msg);
        }
        if (!ctx.shutting_down &&
            ((k_uptime_get_32() - last_state_ms) >= MODEL_STATE_PERIOD_MS)) {
            /*
             * The legacy scores the heart rate on every loop, in every mode,
             * with whatever it holds (Model.cpp:377); here once a second, with
             * 0 when the strap is lost, which moves the clock of the score
             */
            suffer_score_add_hrm(&ctx.suffer, current_hr(), k_uptime_get_32());
            publish_state();
            last_state_ms = k_uptime_get_32();
        }
    }
}

K_THREAD_DEFINE(model_tid, MODEL_STACK_SIZE, model_thread, NULL, NULL, NULL, APP_PRIO_MODEL, 0,
                SYS_FOREVER_MS);

/**
 * The numbers that belong to one ride (rule 3 of `model/mode_fsm.h`): the
 * power zones and metrics, the alerts that fired, the suffer score and the
 * heart rate zones, from the settings as they stand.
 */
static void session_start(void)
{
    const user_settings_t *settings = user_settings_get_global();
    uint16_t ftp = user_settings_get_ftp(settings);

    power_zone_init(&ctx.zones, (ftp > 0U) ? ftp : MODEL_DEFAULT_FTP_W);
    /*
     * The threshold goes in as the rider set it, zero included: without one
     * there is no intensity factor and no training stress to show, and a
     * made-up default would give them a number that means nothing.
     */
    power_metrics_init(&ctx.pm, ftp);
    alerts_init(&ctx.alerts);
    for (uint8_t i = 0U; i < ALERT_COUNT; i++) {
        uint16_t v = user_settings_get_alert(settings, i);

        alerts_set(&ctx.alerts, (enum alert_id)i, v, v > 0U);
    }
    ctx.pm_last_s = 0U;
    suffer_score_init(&ctx.suffer);
    rr_zone_init(&ctx.rr);
}

void model_svc_init(void)
{
    ctx.route_sel = -1;
    ctx.zoom = 3U;
    session_start();
    /* attitude restores the activity a crash interrupted (FDIR) */
    if (attitude_init() != APP_OK) {
        LOG_ERR("attitude init failed");
    }
    /* before the first reading of the card reaches this thread */
    (void)segment_init();
    (void)segment_register_callback(on_segment);
    (void)parcours_init();
}

void model_svc_start(void)
{
    k_thread_name_set(model_tid, "model");
    k_thread_start(model_tid);
}
