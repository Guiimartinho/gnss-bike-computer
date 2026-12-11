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
#include <errno.h>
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
#include "svc/sys_fsm.h"
#include "model/activity.h"
#include "model/fit_encode.h"
#include "model/fit_repair.h"
#include "model/fit_session.h"
#include "model/sd_logger.h"

LOG_MODULE_REGISTER(storage_svc, CONFIG_LOG_DEFAULT_LEVEL);

/*
 * Deepest chain: mounting the volume (card_read(), fs_mount() and FatFs
 * down to the flash), 1.7 KB of frames and about 2.1 KB with a log call
 * and the exception frame; the repair of a FIT file left open comes next
 * (fit_repair_scan() reading the directory) and the start of the text log,
 * 1.6 KB of frames each, then the end of the FIT 1.3 KB (CONFIG_STACK_USAGE,
 * docs/05, 2026-12-10); 1.5 KB margin.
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
static int storage_wdt = -1;            /**< the watchdog channel, once the loop runs */

/*
 * The card held through a write of more than one call (app_services.h).
 * The unmount tells the holder the card is leaving and waits for it: the
 * holder stops at its next block, one sector and a close away, about a
 * second when the flash has to erase. The wait stays under the four
 * seconds of this thread's watchdog. No card until the first mount.
 */
#define CARD_HOLD_WAIT_MS   2000

/**
 * The writes of letting the card go: the end of the FIT and the last sync
 * of the unmount, each of which may erase sectors of the flash, about a
 * second each. With the two waits, the storage's whole part of the
 * shutdown, which must end before the system stops waiting for it.
 */
#define CARD_WRITES_MS      2000

BUILD_ASSERT((CARD_GATE_WAIT_MS + CARD_HOLD_WAIT_MS + CARD_WRITES_MS) < SYS_SHUTDOWN_TIMEOUT_MS,
             "the shutdown must outwait the storage letting the card go");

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
 * One FIT file per ride, written as the points come in. What goes in the
 * file and when is the session's (`model/fit_session.h`, tested on the
 * host); everything here is the file around it: the name, the open, the
 * writes the session asks for and the close.
 */

static struct fs_file_t fit_file;
static struct fit_session fit;

/** The session's bytes at the end of the file; a short write stops the file */
static bool fit_file_append(void *ctx, const uint8_t *buf, size_t n)
{
    ARG_UNUSED(ctx);
    if (fs_write(&fit_file, buf, n) != (ssize_t)n) {
        LOG_ERR("FIT: write failed, the file stops here");
        return false;
    }

    return true;
}

/** The header the session rebuilt at the end, over the first bytes */
static bool fit_file_overwrite_head(void *ctx, const uint8_t *buf, size_t n)
{
    ARG_UNUSED(ctx);
    if ((fs_seek(&fit_file, 0, FS_SEEK_SET) != 0) || (fs_write(&fit_file, buf, n) != (ssize_t)n)) {
        LOG_ERR("FIT: the header did not reach the file");
        return false;
    }

    return true;
}

/**
 * The size into the directory entry, so what was written survives a power
 * cut; a failure leaves the file open, and the session asks again a period
 * later
 */
static bool fit_file_sync(void *ctx)
{
    ARG_UNUSED(ctx);

    int rc = fs_sync(&fit_file);

    if (rc < 0) {
        LOG_WRN("FIT: sync failed (%d), the next period tries again", rc);
        return false;
    }

    return true;
}

static const struct fit_sink fit_sink = {
    .append = fit_file_append,
    .overwrite_head = fit_file_overwrite_head,
    .sync = fit_file_sync,
};

/**
 * This ride's FIT gave up (fit_give_up()): no other file opens for it until
 * the model says the ride finished, which every way out of a ride does
 * (the card going to the PC, ZWIFT, the power-off)
 */
static bool fit_gave_up;

/**
 * No other FIT for this ride; the text log goes on.
 *
 * Until 2026-12-11 the next point opened another file. On a full card that
 * was an empty file a second, the card taking the name and not the bytes,
 * up to the letter Z, and then 27 lookups of the directory at every point.
 * After an error of writing in the middle of a ride, it was a second file
 * whose session carried the totals of the whole ride over the points of
 * its part only: the first part counted twice once both reached Garmin.
 * The first file keeps its points and is closed at the next mount
 * (`model/fit_repair.h`).
 */
static void fit_give_up(const char *why)
{
    fit_gave_up = true;
    LOG_WRN("FIT: %s; no other file for this ride", why);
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
        int rc = fs_stat(name, &ent);

        if (rc == -ENOENT) {
            break;      /* free */
        }
        if (rc != 0) {
            /*
             * Not "free": opened without truncating, a file of an earlier
             * ride with this name would be written over from its start.
             */
            fit_give_up("the directory cannot be read");
            return false;
        }
        if (i == 26U) {
            fit_give_up("no free name for today");
            return false;
        }
    }

    fs_file_t_init(&fit_file);
    if (fs_open(&fit_file, name, FS_O_CREATE | FS_O_WRITE) != 0) {
        LOG_ERR("FIT: cannot open %s", name);
        fit_give_up("cannot open the file");
        return false;
    }

    /*
     * The model's lap count of this moment: a file that opens after the
     * ride began, the date of the receiver coming late, takes only the
     * laps that close from now on (`model/fit_session.h`).
     */
    fit_session_init(&fit, &fit_sink, NULL);
    if (!fit_session_begin(&fit, created, last_act.laps)) {
        (void)fs_close(&fit_file);
        /* the card took the name and not the bytes (full): no empty file stays */
        (void)fs_unlink(name);
        fit_give_up("the card took no bytes");
        return false;
    }
    LOG_INF("FIT: %s", name);

    return true;
}

/** One point of the ride */
static void fit_point(const struct app_log_point *p)
{
    if (!fit_session_is_open(&fit)) {
        if (fit_gave_up) {
            return;     /* this ride has no FIT any more */
        }
        if (!fit_start(p)) {
            return;
        }
    }

    struct fit_record r = {
        .time = p->fit_time,
        .lat_semi = fit_semicircles(p->loc.lat),
        .lon_semi = fit_semicircles(p->loc.lon),
        .alt_m = p->filt_alt,
        .dist_m = p->ride_dist_m,       /* the ride's, which a crash restore does not move */
        .speed_kmh = p->loc.speed,
        .power_w = p->power_w,
        .hr_bpm = p->hr_bpm,
        .cadence_rpm = p->cadence_rpm,
        .temp_c = INT8_MIN,
    };

    if (!fit_session_point(&fit, &r)) {
        (void)fs_close(&fit_file);
        fit_give_up("a point was not written");
    }
}

/** The compact totals of the channel, as the encoder wants them */
static void fit_totals_from(struct fit_totals *out, const struct app_totals *t)
{
    (void)memset(out, 0, sizeof(*out));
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

/** The ride as the session reads it, from the message of the model */
static void fit_ride_from(struct fit_session_ride *out, const struct app_activity *a)
{
    fit_totals_from(&out->ride, &a->ride);
    fit_totals_from(&out->lap, &a->lap);
    out->laps = a->laps;
    out->running = a->running;
}

/**
 * Close the file: the session writes its end and the header, and the file
 * is closed whatever happened. Called with the message that finished the
 * ride, or with the last one when the card gate cannot wait any longer.
 */
static void fit_stop(const struct app_activity *a)
{
    if (!fit_session_is_open(&fit)) {
        return;
    }

    struct fit_session_ride r;

    fit_ride_from(&r, a);

    bool ok = fit_session_end(&fit, &r);

    (void)fs_close(&fit_file);
    LOG_INF("FIT: closed%s, %u bytes of data, %u laps", ok ? "" : " short",
            (unsigned int)fit.enc.data_size, (unsigned int)fit.enc.laps);
}

static bool fit_is_open(void)
{
    return fit_session_is_open(&fit);
}

/** What the ride is doing: pauses, laps and the end */
static void fit_activity(const struct app_activity *a)
{
    if (a->finished) {
        fit_stop(a);
        fit_gave_up = false;    /* the next ride tries a file of its own */
        return;
    }
    if (!fit_session_is_open(&fit)) {
        return;
    }

    struct fit_session_ride r;

    fit_ride_from(&r, a);
    if (!fit_session_update(&fit, &r)) {
        (void)fs_close(&fit_file);
        fit_give_up("a pause or a lap was not written");
    }
}

/*
 * The ride files a power cut left open (`model/fit_repair.h`). Each mount,
 * before anyone else can hold the card, reads the header of each ride file;
 * the open ones are read whole and closed, or deleted when no point of the
 * ride reached the card. The close goes in the order that survives a cut in
 * its middle: the end, a sync, then the header.
 *
 * A file that cannot be closed stays open, and every mount finds it again:
 * a read or a write of the card that fails, or a delete. Until 2026-12-11
 * the mount took the first four open files of the directory and tried
 * those, so four such files ahead of the others kept every file after them
 * open for good, and so did another maker's file with an open header, read
 * whole each time only to be left alone. Now the first sector says whether
 * a file can be one to close (fit_repair_may_close()), and the mount tries
 * up to FIT_REPAIR_SEEN of them in the order of the directory until
 * FIT_REPAIR_PER_MOUNT are closed or deleted: one that fails takes no place.
 */
#define FIT_REPAIR_PER_MOUNT    4U      /* closed or deleted; more wait for the next mount */
#define FIT_REPAIR_SEEN         16U     /* open files tried per mount, those that fail included */
#define FIT_REPAIR_NAME_LEN     12U     /* "DDMMYYA.FIT" and the NUL */
#define FIT_REPAIR_CHUNK        512U    /* one sector of the card per read */
#define FIT_REPAIR_FEED_EVERY   32U     /* reads between two feeds of the watchdog, 16 KB */

BUILD_ASSERT(FIT_REPAIR_CHUNK >= FIT_BLOCK_MAX, "the end goes out through the same buffer");

/* static, not on the stack: under them the chain goes as deep as the mount */
static struct fit_repair fit_fix;
static uint8_t fit_fix_buf[FIT_REPAIR_CHUNK];
static char fit_fix_names[FIT_REPAIR_SEEN][FIT_REPAIR_NAME_LEN];
static char fit_fix_path[sizeof(MOUNT_POINT "/") + FIT_REPAIR_NAME_LEN];
static struct fs_dirent fit_fix_entry;

/* the names are a ride's (fit_repair_is_ride_name()); the precision tells the compiler */
static void fit_fix_path_of(const char *name)
{
    (void)snprintf(fit_fix_path, sizeof(fit_fix_path), MOUNT_POINT "/%.*s",
                   (int)(FIT_REPAIR_NAME_LEN - 1U), name);
}

/** Whether the first sector of the file at fit_fix_path shows one to close or delete */
static bool fit_head_is_open(void)
{
    struct fs_file_t f;
    bool open = false;

    fs_file_t_init(&f);
    if (fs_open(&f, fit_fix_path, FS_O_READ) != 0) {
        return false;
    }

    ssize_t got = fs_read(&f, fit_fix_buf, sizeof(fit_fix_buf));

    if (got == 0) {
        open = true;    /* created, and the power went before the first sync */
    } else if (got >= (ssize_t)FIT_HEADER_LEN) {
        /* the header and, in the same sector, the file_id that says who wrote it */
        fit_repair_init(&fit_fix);
        fit_repair_feed(&fit_fix, fit_fix_buf, (size_t)got);
        open = fit_repair_may_close(&fit_fix);
    } else {
        /* shorter than a header, or a read that failed: not a file to touch */
    }
    (void)fs_close(&f);

    return open;
}

/** Up to FIT_REPAIR_SEEN ride files that may be ones to close, in the order of the directory */
static unsigned int fit_find_open(void)
{
    struct fs_dir_t dir;
    unsigned int n = 0U;

    fs_dir_t_init(&dir);
    if (fs_opendir(&dir, MOUNT_POINT "/") != 0) {
        return 0U;
    }
    while ((n < FIT_REPAIR_SEEN) && (fs_readdir(&dir, &fit_fix_entry) == 0) &&
           (fit_fix_entry.name[0] != '\0')) {
        if ((fit_fix_entry.type != FS_DIR_ENTRY_FILE) ||
            !fit_repair_is_ride_name(fit_fix_entry.name)) {
            continue;
        }
        fit_fix_path_of(fit_fix_entry.name);
        if (fit_head_is_open()) {
            (void)snprintf(fit_fix_names[n], sizeof(fit_fix_names[0]), "%.*s",
                           (int)(sizeof(fit_fix_names[0]) - 1U), fit_fix_entry.name);
            n++;
        }
        app_wdt_feed(storage_wdt);
    }
    (void)fs_closedir(&dir);

    return n;
}

/** Cut, add the end, sync, write the header: a cut anywhere leaves a file to close again */
static bool fit_fix_close(struct fs_file_t *f)
{
    uint32_t keep = fit_repair_keep(&fit_fix);
    size_t n;

    if ((fs_truncate(f, (off_t)keep) != 0) || (fs_seek(f, (off_t)keep, FS_SEEK_SET) != 0)) {
        return false;
    }
    for (;;) {
        n = fit_repair_next(&fit_fix, fit_fix_buf, sizeof(fit_fix_buf));
        if (n == 0U) {
            break;
        }
        if (fs_write(f, fit_fix_buf, n) != (ssize_t)n) {
            return false;
        }
    }
    if (fs_sync(f) != 0) {
        return false;
    }
    n = fit_repair_header(&fit_fix, fit_fix_buf, sizeof(fit_fix_buf));

    return (n == FIT_HEADER_LEN) && (fs_seek(f, 0, FS_SEEK_SET) == 0) &&
           (fs_write(f, fit_fix_buf, n) == (ssize_t)n);
}

/** Read one open ride file through the repair, then close it or delete it; true if done */
static bool fit_fix_one(const char *name)
{
    struct fs_file_t f;
    bool read_ok = true;

    fit_fix_path_of(name);
    fs_file_t_init(&f);
    if (fs_open(&f, fit_fix_path, FS_O_READ | FS_O_WRITE) != 0) {
        LOG_WRN("FIT: cannot open %s to close it", name);
        return false;
    }
    fit_repair_init(&fit_fix);
    for (unsigned int i = 1U; fit_repair_wants_more(&fit_fix); i++) {
        ssize_t got = fs_read(&f, fit_fix_buf, sizeof(fit_fix_buf));

        if (got <= 0) {
            read_ok = (got == 0);   /* the end of the file, or a read that failed */
            break;
        }
        fit_repair_feed(&fit_fix, fit_fix_buf, (size_t)got);
        if ((i % FIT_REPAIR_FEED_EVERY) == 0U) {
            app_wdt_feed(storage_wdt);
        }
    }

    /* cutting after a failed read would lose the rest: the next mount tries again */
    enum fit_repair_action act = read_ok ? fit_repair_verdict(&fit_fix) : FIT_REPAIR_LEAVE;

    if (act == FIT_REPAIR_CLOSE) {
        bool ok = fit_fix_close(&f);

        (void)fs_close(&f);
        if (ok) {
            LOG_INF("FIT: %s closed after a power cut, %u bytes of the ride kept", name,
                    (unsigned int)fit_repair_keep(&fit_fix));
        } else {
            LOG_ERR("FIT: %s did not close, the next mount tries again", name);
        }
        return ok;
    }
    (void)fs_close(&f);

    bool done = false;

    if (act == FIT_REPAIR_DELETE) {
        done = (fs_unlink(fit_fix_path) == 0);
        if (done) {
            LOG_INF("FIT: %s held no point of the ride, deleted", name);
        } else {
            LOG_WRN("FIT: %s held no point, and the delete failed", name);
        }
    } else if (!read_ok) {
        LOG_WRN("FIT: %s could not be read, left for the next mount", name);
    } else {
        /* another maker's file, or one this device did not leave open */
    }

    return done;
}

/**
 * At a mount, before anything writes: the ride files a power cut left open.
 * Not inlined: in card_read() its locals would deepen the mount, the deepest
 * chain of this thread, by 200 bytes.
 */
static __noinline void fit_repair_scan(void)
{
    if (fit_is_open()) {
        return;     /* never the case at a mount: the file of the ride is not touched */
    }

    unsigned int n = fit_find_open();
    unsigned int done = 0U;

    /* one that fails takes no place: the next one in the directory goes */
    for (unsigned int i = 0U; (i < n) && (done < FIT_REPAIR_PER_MOUNT); i++) {
        if (fit_fix_one(fit_fix_names[i])) {
            done++;
        }
        app_wdt_feed(storage_wdt);
    }
}

#else

static void fit_point(const struct app_log_point *p) { ARG_UNUSED(p); }
static void fit_activity(const struct app_activity *a) { ARG_UNUSED(a); }
static void fit_stop(const struct app_activity *a) { ARG_UNUSED(a); }
static bool fit_is_open(void) { return false; }
static void fit_repair_scan(void) {}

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
        if (mount) {
            /* first, while no one else can hold the card */
            fit_repair_scan();
        }
        atomic_set(&card_going, 0);     /* the card can be held again */
        list_routes();
        info.gen++;
    }
    (void)app_publish(&chan_storage_info, &info);
}

/** The card goes: the last batch of the text log, the unmount, the word */
static void card_release(void)
{
    /*
     * The end of the FIT may come right before, and each step may take a
     * second or two: the watchdog of this thread is fed between them, so
     * no two together run into its 4 s.
     */
    app_wdt_feed(storage_wdt);
    /* a record being written stops at its next block and gives the card back */
    card_wait_for_holder();
    app_wdt_feed(storage_wdt);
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

    storage_wdt = app_wdt_add("storage");

    for (;;) {
        if (app_inbox_get(&storage_inbox, &msg, storage_wdt, APP_SVC_TICK_MS) == 0) {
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
