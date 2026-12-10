/**
 * @file storage_svc.c
 * @brief Storage service: the card, the activity log, segments and routes
 *
 * docs/16-arquitetura-firmware.md (Serviços, Armazenamento). The thread owns
 * the FatFs volume: it mounts the card (disk SD of the devicetree), lists
 * the routes and the workouts and writes the activity log from the points
 * the model publishes, so no other thread waits on the card. Each reading
 * of the card bumps `info.gen`, and the model reads the segment list again
 * in its own thread, where the segments live. The card leaves the firmware
 * to the PC (MSC) and at the shutdown only through `svc/card_gate.h`: the
 * FIT of the ride first, then the unmount, then the word to the others. The
 * log keeps the legacy rhythm through sd_logger: one entry each 15 m, five
 * entries per write. Beside it, and only when CONFIG_GNSS_FIT is on, the
 * same points go into one **FIT** file per ride, which Strava, Garmin
 * Connect and Komoot read without a converter (`model/fit_encode.h`).
 */

#include <stdio.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/zbus/zbus.h>

#if defined(CONFIG_FAT_FILESYSTEM_ELM)
#include <ff.h>
#include <zephyr/fs/fs.h>
#include <zephyr/storage/disk_access.h>
#endif

#include "app/app_channels.h"
#include "app/app_services.h"
#include "app/app_svc.h"
#include "svc/card_gate.h"
#include "model/activity.h"
#include "model/fit_encode.h"
#include "model/sd_logger.h"

LOG_MODULE_REGISTER(storage_svc, CONFIG_LOG_DEFAULT_LEVEL);

/*
 * Deepest chain: the start of the text log (sd_logger_start(),
 * ensure_directory()) through FatFs to the flash, about 2.0 KB, with the
 * mount close behind (CONFIG_STACK_USAGE on the board, docs/05,
 * 2026-12-10); 1.5 KB margin.
 */
#define STORAGE_STACK_SIZE  3584
#define STORAGE_INBOX_LEN   16

#define DISK_NAME           "SD"
#define MOUNT_POINT         "/" DISK_NAME ":"

struct storage_msg {
    const struct zbus_channel *chan;
    union {
        struct app_system_state sys;
        struct app_system_cmd cmd;
        struct app_log_point point;
        struct app_activity act;
    } u;
};

K_MSGQ_DEFINE(storage_inbox, sizeof(struct storage_msg), STORAGE_INBOX_LEN, 4);

static void storage_listener(const struct zbus_channel *chan)
{
    struct storage_msg msg = {.chan = chan};

    if (chan == &chan_system_cmd) {
        const struct app_system_cmd *cmd = zbus_chan_const_msg(chan);

        /* MSC comes as the system state, once the machine took it */
        if ((cmd->id != APP_CMD_FORMAT) && (cmd->id != APP_CMD_STORAGE_RESCAN)) {
            return;
        }
    }
    if (zbus_chan_msg_size(chan) > sizeof(msg.u)) {
        return;
    }
    (void)memcpy(&msg.u, zbus_chan_const_msg(chan), zbus_chan_msg_size(chan));
    app_inbox_put(&storage_inbox, &msg, "storage");
}

ZBUS_LISTENER_DEFINE(storage_lis, storage_listener);
ZBUS_CHAN_ADD_OBS(chan_system_state, storage_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_system_cmd, storage_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_log_point, storage_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_activity, storage_lis, 3);

static sd_logger_t logger;
static struct app_storage_info info;
static struct card_gate gate;
static struct app_activity last_act;    /**< the last totals the model sent */
static bool shutting_down;
static bool acked;

/*
 * The card held through a write of more than one call (app_services.h).
 * The unmount tells the holder the card is leaving and waits for it: the
 * holder stops at its next block, one sector and a close away, about a
 * second when the flash has to erase. The wait stays under the four
 * seconds of this thread's watchdog. No card until the first mount.
 */
#define CARD_HOLD_WAIT_MS   2000

K_MUTEX_DEFINE(card_hold);
static atomic_t card_going = ATOMIC_INIT(1);

bool storage_card_take(void)
{
    if (atomic_get(&card_going) != 0) {
        return false;
    }
    if (k_mutex_lock(&card_hold, K_NO_WAIT) != 0) {
        return false;
    }
    if (atomic_get(&card_going) != 0) {
        /* the storage began to let go in between */
        (void)k_mutex_unlock(&card_hold);
        return false;
    }

    return true;
}

void storage_card_give(void)
{
    (void)k_mutex_unlock(&card_hold);
}

bool storage_card_leaving(void)
{
    return atomic_get(&card_going) != 0;
}

/** Tell the holder the card is leaving, and wait for it to give it back */
static void card_wait_for_holder(void)
{
    atomic_set(&card_going, 1);
    if (k_mutex_lock(&card_hold, K_MSEC(CARD_HOLD_WAIT_MS)) == 0) {
        (void)k_mutex_unlock(&card_hold);
    } else {
        LOG_ERR("the card goes while a writer still holds it");
    }
}

#if defined(CONFIG_FAT_FILESYSTEM_ELM)

static FATFS fat_fs;
static struct fs_mount_t fat_mount = {
    .type = FS_FATFS,
    .fs_data = &fat_fs,
    .mnt_point = MOUNT_POINT,
};

static bool card_mount(void)
{
    if (disk_access_init(DISK_NAME) != 0) {
        LOG_WRN("no card");
        return false;
    }
    int err = fs_mount(&fat_mount);

    if (err != 0) {
        LOG_WRN("card not mounted: %d", err);
        return false;
    }
    LOG_INF("card mounted on %s", MOUNT_POINT);
    return true;
}

static void card_unmount(void)
{
    (void)fs_unmount(&fat_mount);
}

/** Routes on the root of the card: *.PAR of the legacy and *.CRS of the port */
static void list_routes(void)
{
    struct fs_dir_t dir;
    struct fs_dirent entry;

    info.nroutes = 0U;
    info.nworkouts = 0U;
    fs_dir_t_init(&dir);
    if (fs_opendir(&dir, MOUNT_POINT "/") != 0) {
        return;
    }
    while (((info.nroutes < APP_ROUTE_LIST_MAX) || (info.nworkouts < APP_ROUTE_LIST_MAX)) &&
           (fs_readdir(&dir, &entry) == 0) && (entry.name[0] != '\0')) {
        size_t len = strlen(entry.name);

        if ((entry.type != FS_DIR_ENTRY_FILE) || (len < 5U)) {
            continue;
        }
        const char *ext = &entry.name[len - 4U];

        if ((info.nroutes < APP_ROUTE_LIST_MAX) &&
            ((strcmp(ext, ".RTE") == 0) || (strcmp(ext, ".rte") == 0) ||
             (strcmp(ext, ".GPX") == 0) || (strcmp(ext, ".gpx") == 0) ||
             (strcmp(ext, ".PAR") == 0) || (strcmp(ext, ".par") == 0) ||
             (strcmp(ext, ".CRS") == 0) || (strcmp(ext, ".crs") == 0))) {
            /* the whole name, extension and all: it is what opens the file */
            (void)snprintf(info.route[info.nroutes], sizeof(info.route[0]), "%.*s",
                           (int)(sizeof(info.route[0]) - 1U), entry.name);
            info.nroutes++;
        } else if ((info.nworkouts < APP_ROUTE_LIST_MAX) &&
                   ((strcmp(ext, ".WKT") == 0) || (strcmp(ext, ".wkt") == 0))) {
            /* a structured session (`model/workout.h`) */
            (void)snprintf(info.workout[info.nworkouts], sizeof(info.workout[0]), "%.*s",
                           (int)(sizeof(info.workout[0]) - 1U), entry.name);
            info.nworkouts++;
        } else {
            /* anything else on the card is not ours */
        }
    }
    (void)fs_closedir(&dir);
}

#else

static bool card_mount(void)
{
    LOG_WRN("built without the FAT file system");
    return false;
}

static void card_unmount(void)
{
}

static void list_routes(void)
{
}

#endif /* CONFIG_FAT_FILESYSTEM_ELM */

#if defined(CONFIG_GNSS_FIT) && defined(CONFIG_FAT_FILESYSTEM_ELM)

/*
 * One FIT file per ride, written as the points come in
 * (`model/fit_encode.h`). Everything here is the shell around the pure
 * encoder: open the file, push the blocks it builds, and at the end seek
 * back to write the header with the size the file ended up with.
 */

static struct fit_enc fit;
static struct fs_file_t fit_file;
static uint8_t fit_block[FIT_BLOCK_MAX];
static bool fit_open;
static bool fit_running;        /**< the timer was running at the last epoch */

/** Push what the encoder built; a short write closes the file for good */
static bool fit_push(size_t n)
{
    if (n == 0U) {
        LOG_ERR("FIT: the encoder refused a block");
        return false;
    }
    if (fs_write(&fit_file, fit_block, n) != (ssize_t)n) {
        LOG_ERR("FIT: write failed, the file stops here");
        return false;
    }

    return true;
}

/**
 * Open `<DDMMYY>.FIT` in the root, as the legacy names its text log.
 *
 * A second ride on the same day takes a letter: `210926A.FIT`. Eight
 * characters and three of extension, which FAT takes without long names.
 */
static bool fit_start(const struct app_log_point *p)
{
    char name[32];
    uint32_t created = p->fit_time;

    if (created == 0U) {
        return false;   /* no date yet: the file would have no time base */
    }

    for (unsigned int i = 0U; i < 27U; i++) {
        struct fs_dirent ent;

        if (i == 0U) {
            (void)snprintf(name, sizeof(name), MOUNT_POINT "/%06u.FIT",
                           (unsigned int)p->date.date);
        } else {
            (void)snprintf(name, sizeof(name), MOUNT_POINT "/%06u%c.FIT",
                           (unsigned int)p->date.date, (char)('A' + (int)i - 1));
        }
        if (fs_stat(name, &ent) != 0) {
            break;      /* free */
        }
        if (i == 26U) {
            LOG_WRN("FIT: no free name for today");
            return false;
        }
    }

    fs_file_t_init(&fit_file);
    if (fs_open(&fit_file, name, FS_O_CREATE | FS_O_WRITE) != 0) {
        LOG_ERR("FIT: cannot open %s", name);
        return false;
    }

    fit_open = true;
    fit_running = true;
    if (!fit_push(fit_enc_begin(&fit, fit_block, sizeof(fit_block))) ||
        !fit_push(fit_enc_file_id(&fit, fit_block, sizeof(fit_block), 0U, created)) ||
        !fit_push(fit_enc_timer(&fit, fit_block, sizeof(fit_block), created, true))) {
        (void)fs_close(&fit_file);
        fit_open = false;
        return false;
    }
    LOG_INF("FIT: %s", name);

    return true;
}

/** One point of the ride */
static void fit_point(const struct app_log_point *p)
{
    if (!fit_open && !fit_start(p)) {
        return;
    }

    struct fit_record r = {
        .time = p->fit_time,
        .lat_semi = fit_semicircles(p->loc.lat),
        .lon_semi = fit_semicircles(p->loc.lon),
        .alt_m = p->filt_alt,
        .dist_m = p->dist_m,
        .speed_kmh = p->loc.speed,
        .power_w = p->power_w,
        .hr_bpm = p->hr_bpm,
        .cadence_rpm = p->cadence_rpm,
        .temp_c = INT8_MIN,
    };

    if (!fit_push(fit_enc_record(&fit, fit_block, sizeof(fit_block), &r))) {
        (void)fs_close(&fit_file);
        fit_open = false;
    }
}

/** The compact totals of the channel, as the encoder wants them */
static void fit_totals_from(struct fit_totals *out, const struct app_totals *t)
{
    out->start_time = t->start_time;
    out->end_time = t->end_time;
    out->elapsed_ms = t->elapsed_ms;
    out->timer_ms = t->timer_ms;
    out->dist_m = t->dist_m;
    out->ascent_m = t->ascent_m;
    out->descent_m = t->descent_m;
    out->avg_speed_kmh = t->avg_speed_kmh;
    out->max_speed_kmh = t->max_speed_kmh;
    out->avg_power_w = t->avg_power_w;
    out->max_power_w = t->max_power_w;
    out->calories_kcal = t->calories_kcal;
    out->avg_hr_bpm = t->avg_hr_bpm;
    out->max_hr_bpm = t->max_hr_bpm;
    out->avg_cadence_rpm = t->avg_cadence_rpm;
}

/** Close the file: the last lap, the session, the activity and the header */
static void fit_stop(const struct app_activity *a)
{
    if (!fit_open) {
        return;
    }
    fit_open = false;

    struct fit_totals ride;
    struct fit_totals lap;

    fit_totals_from(&ride, &a->ride);
    fit_totals_from(&lap, &a->lap);

    bool ok = fit_push(fit_enc_timer(&fit, fit_block, sizeof(fit_block), ride.end_time, false));

    /* activity_finish() closed the lap that was open, so it goes out here */
    ok = ok && fit_push(fit_enc_lap(&fit, fit_block, sizeof(fit_block), &lap));
    ok = ok && fit_push(fit_enc_session(&fit, fit_block, sizeof(fit_block), &ride));
    ok = ok && fit_push(fit_enc_end(&fit, fit_block, sizeof(fit_block), &ride));

    /*
     * The header went out with the size still zero; now that the size is
     * known it is written over the first fourteen bytes. The file CRC the
     * encoder just wrote already takes this header into account.
     */
    if (ok && (fs_seek(&fit_file, 0, FS_SEEK_SET) == 0)) {
        size_t n = fit_enc_header(&fit, fit_block, sizeof(fit_block));

        if (fs_write(&fit_file, fit_block, n) != (ssize_t)n) {
            LOG_ERR("FIT: the header did not reach the file");
        }
    }
    (void)fs_close(&fit_file);
    LOG_INF("FIT: closed, %u bytes of data, %u laps",
            (unsigned int)fit.data_size, (unsigned int)a->laps);
}

/** What the ride is doing: laps, pauses and the end */
static bool fit_is_open(void)
{
    return fit_open;
}

static void fit_activity(const struct app_activity *a)
{
    if (a->finished) {
        fit_stop(a);
        return;
    }
    if (!fit_open) {
        return;
    }

    /*
     * A pause is a timer event in the file, so a reader knows the gap in
     * the records is a stop and not a receiver that went quiet.
     */
    if (a->running != fit_running) {
        fit_running = a->running;
        (void)fit_push(fit_enc_timer(&fit, fit_block, sizeof(fit_block), a->ride.end_time,
                                     a->running));
    }
    if (a->event == (uint8_t)ACTIVITY_EVENT_LAP) {
        struct fit_totals lap;

        fit_totals_from(&lap, &a->lap);
        (void)fit_push(fit_enc_lap(&fit, fit_block, sizeof(fit_block), &lap));
    }
}

#else

static void fit_point(const struct app_log_point *p) { ARG_UNUSED(p); }
static void fit_activity(const struct app_activity *a) { ARG_UNUSED(a); }
static void fit_stop(const struct app_activity *a) { ARG_UNUSED(a); }
static bool fit_is_open(void) { return false; }

#endif /* CONFIG_GNSS_FIT && CONFIG_FAT_FILESYSTEM_ELM */

static void on_point(const struct app_log_point *p)
{
    sd_log_entry_t entry;

    if (!info.mounted) {
        return;
    }
    if (!sd_logger_is_active(&logger)) {
        (void)sd_logger_start(&logger, &p->date);
    }
    sd_log_altitude_t alti = {
        .baro_alt = p->baro_alt,
        .baro_corr = p->baro_corr,
        .filt_alt = p->filt_alt,
        .gps_alt = p->loc.alt,
        .alpha_bar = p->alpha_bar,
        .alpha_zero = p->alpha_zero,
        .vit_asc = p->vit_asc,
        .b_rough = p->b_rough,
        .slope = p->slope_pct,
    };

    (void)memcpy(alti.rough, p->rough, sizeof(alti.rough));

    sd_logger_build_entry(&entry, &p->loc, &p->date, p->power_w, p->hr_bpm, p->cadence_rpm,
                          (uint16_t)(p->loc.speed * 100.0f), &alti, p->dist_m, p->climb_m);
    (void)sd_logger_add_entry(&logger, &entry, p->dist_m);

    /* the text log of the legacy keeps its 15 m; the FIT takes every epoch */
    fit_point(p);
}

/** Read the card again: the lists here, the segments in the model (info.gen) */
static void card_read(bool mount)
{
    if (mount) {
        info.mounted = card_mount();
    }
    info.nroutes = 0U;
    info.nworkouts = 0U;
    if (info.mounted) {
        atomic_set(&card_going, 0);     /* the card can be held again */
        list_routes();
        info.gen++;
    }
    (void)app_publish(&chan_storage_info, &info);
}

/** The card goes: the last batch of the text log, the unmount, the word */
static void card_release(void)
{
    /* a record being written stops at its next block and gives the card back */
    card_wait_for_holder();
    if (sd_logger_is_active(&logger)) {
        /* the last batch and the directory entry reach the card */
        (void)sd_logger_stop(&logger);
    }
    if (info.mounted) {
        card_unmount();
        info.mounted = false;
    }
    /* the lists named files the PC may now change: the menus show none */
    info.nroutes = 0U;
    info.nworkouts = 0U;
    (void)app_publish(&chan_storage_info, &info);
    LOG_INF("card let go");
}

/** What the gate asked for, in its order; at the shutdown, the answer after it */
static void run_gate(uint8_t acts)
{
    if ((acts & CARD_GATE_CLOSE_FIT) != 0U) {
        LOG_WRN("FIT: the ride did not close in time, closed with the last totals");
        fit_stop(&last_act);
    }
    if ((acts & CARD_GATE_RELEASE) != 0U) {
        card_release();
    }
    if ((acts & CARD_GATE_MOUNT) != 0U) {
        card_read(true);
        LOG_INF("card back: %u routes, %u workouts", (unsigned int)info.nroutes,
                (unsigned int)info.nworkouts);
    }
    if (shutting_down && !acked && (card_gate_state(&gate) == CARD_GATE_OUT)) {
        acked = true;
        struct app_shutdown_ack ack = {.svc = APP_SVC_STORAGE};

        (void)app_publish(&chan_shutdown_ack, &ack);
    }
}

static void on_system_state(uint8_t state)
{
    switch (state) {
    case APP_SYS_SHUTDOWN:
        shutting_down = true;
        run_gate(card_gate_leave(&gate, fit_is_open(), k_uptime_get_32()));
        break;
    case APP_SYS_MSC:
        /* the PC gets the card once the FIT of the ride is whole */
        run_gate(card_gate_leave(&gate, fit_is_open(), k_uptime_get_32()));
        break;
    case APP_SYS_ON:
        /* back from MSC: the cable left (sys_fsm.c) */
        run_gate(card_gate_back(&gate));
        break;
    default:
        break;
    }
}

static void storage_thread(void *p1, void *p2, void *p3)
{
    ARG_UNUSED(p1);
    ARG_UNUSED(p2);
    ARG_UNUSED(p3);

    struct storage_msg msg;

    (void)sd_logger_init(&logger);
    card_gate_init(&gate);
    card_read(true);

    int wdt = app_wdt_add("storage");

    for (;;) {
        if (app_inbox_get(&storage_inbox, &msg, wdt, APP_SVC_TICK_MS) == 0) {
            if (msg.chan == &chan_log_point) {
                /* nothing is written once the card is out (on_point) */
                on_point(&msg.u.point);
            } else if (msg.chan == &chan_activity) {
                last_act = msg.u.act;
                fit_activity(&msg.u.act);
                if (msg.u.act.finished) {
                    run_gate(card_gate_ride_closed(&gate));
                }
            } else if (msg.chan == &chan_system_state) {
                on_system_state(msg.u.sys.state);
            } else if (msg.chan == &chan_system_cmd) {
                if (msg.u.cmd.id == APP_CMD_STORAGE_RESCAN) {
                    /*
                     * A route or a segment arrived over Bluetooth
                     * (`rf/file_xfer.c`): read the card again so the rider
                     * finds it in the menu without a reset.
                     */
                    if (info.mounted) {
                        card_read(false);
                        LOG_INF("storage listed again: %u routes, %u workouts",
                                (unsigned int)info.nroutes, (unsigned int)info.nworkouts);
                    }
                } else {
                    /* the format of the menu: not done yet (docs/10) */
                    LOG_INF("storage command %u", msg.u.cmd.id);
                }
            } else {
                /* nothing else reaches this inbox */
            }
        }
        /*
         * After every message too, not only on an empty inbox: a stream of
         * points must not stretch the wait for the model.
         */
        run_gate(card_gate_tick(&gate, k_uptime_get_32()));
    }
}

K_THREAD_DEFINE(storage_tid, STORAGE_STACK_SIZE, storage_thread, NULL, NULL, NULL,
                APP_PRIO_STORAGE, 0, SYS_FOREVER_MS);

void storage_svc_start(void)
{
    k_thread_name_set(storage_tid, "storage");
    k_thread_start(storage_tid);
}
