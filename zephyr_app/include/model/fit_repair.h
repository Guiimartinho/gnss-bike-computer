/**
 * @file fit_repair.h
 * @brief Close, at the next mount, the FIT file a power cut left open
 *
 * The session (`model/fit_session.h`) syncs the file every five minutes and
 * at each lap, so after a power cut the file holds the points up to the last
 * sync. It still lacks what only the end writes: the size in the header,
 * which stays zero until then, the lap and the session, the activity and the
 * file CRC. A file in that state is not a valid FIT, and the storage service
 * hands every ride file whose header says zero to this module each time the
 * card mounts: at the boot, and when it comes back from the PC.
 *
 * The module reads the file as a reader does, from the first byte, and keeps
 * what it can prove: the header, then every whole message, and stops at the
 * first byte that is not one of this device's messages, or at the first
 * message that cannot follow the ones before in one ride: a point whose
 * distance goes down, or a time more than an hour before the last or a day
 * after it. A card that loses a write at a power cut can hand back the old
 * content of a sector, a deleted ride of this device made of the same
 * messages; until 2026-12-11 it went into the totals. The verdict:
 *
 * | The file | Verdict |
 * |---|---|
 * | empty | delete: an open that never reached a sync |
 * | not a FIT header, a size that is not zero, or a file_id of another maker | leave it untouched |
 * | this device's, without a single point | delete |
 * | this device's, with points | close: cut after the last whole message and write the end |
 *
 * The end is the one `fit_session_end()` writes: the timer stops if it was
 * running, the open lap if it holds points (or the only lap, if the file has
 * none), the session, the activity and the CRC, and then the header with the
 * size. A file cut after its session or its activity gets only what is
 * missing. The totals are counted again from the points of the file, as the
 * model counts them (`model/activity.c`): distance, climb and descent with
 * the 2 m dead band of `attitude.c` and `activity.c` over every point; time
 * from the timer events; speed, heart rate, cadence and power only while
 * the timer runs, and a cadence of zero, which the point stores as absent,
 * counts as a zero, as in the model. One difference, of the format: the
 * totals cover the points of the file, which starts later than the ride
 * when it was opened in the middle of one.
 *
 * Only this device's files are touched: the name the storage service gives
 * a ride (`fit_repair_is_ride_name()`), and a file_id that says
 * manufacturer 255, "development", as `fit_encode.c` writes it.
 *
 * The caller closes a file in this order: cut it at fit_repair_keep(), add
 * the blocks of fit_repair_next(), sync, and only then write
 * fit_repair_header() over the first bytes. A power cut before the sync
 * leaves the same file, and the next mount does it all again; after the
 * sync, the end is whole and only the header is missing, which the next
 * mount writes with the same bytes; after the header, the file is done.
 */

#ifndef MODEL_FIT_REPAIR_H_
#define MODEL_FIT_REPAIR_H_

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "model/fit_encode.h"

/** Local message types a file of this device uses (0 to 5) and a few more */
#define FIT_REPAIR_LOCALS       8U
/** Fields of the longest definition of this device, the session's 21, and room */
#define FIT_REPAIR_FIELDS       32U
/** The longest message read whole: a definition with FIT_REPAIR_FIELDS fields */
#define FIT_REPAIR_MSG_MAX      (6U + (3U * FIT_REPAIR_FIELDS))

/** What to do with the file */
enum fit_repair_action {
    FIT_REPAIR_LEAVE,       /**< not this device's file, or not open: untouched */
    FIT_REPAIR_DELETE,      /**< this device's, without a point to keep */
    FIT_REPAIR_CLOSE,       /**< cut at fit_repair_keep() and write the end */
};

/** One local message type as its definition said */
struct fit_repair_def {
    uint16_t global;
    uint16_t size;                          /**< bytes after the header byte */
    uint8_t n;
    uint8_t num[FIT_REPAIR_FIELDS];
    uint8_t len[FIT_REPAIR_FIELDS];
    bool defined;
};

/** What the points say over a stretch of the file: the ride, or the open lap */
struct fit_repair_part {
    uint32_t start_time;
    uint32_t timer0_ms;     /**< the timer of the file when the stretch began */
    float dist0_m;          /**< the distance when the stretch began */
    bool dist0_valid;       /**< false: the stretch began before the first distance */
    float ascent0_m;
    float descent0_m;
    uint32_t records;       /**< points in the stretch, the timer running or not */
    float max_speed_kmh;
    uint32_t hr_sum;
    uint32_t hr_n;
    uint8_t hr_max;
    uint32_t cad_sum;
    uint32_t cad_n;
    uint32_t pow_sum;       /**< watts summed over points a second apart */
    uint32_t pow_n;
    uint16_t pow_max;
};

/** The reading of one file */
struct fit_repair {
    uint8_t msg[FIT_REPAIR_MSG_MAX];    /**< the message being put together */
    uint16_t have;
    uint16_t need;
    struct fit_repair_def def[FIT_REPAIR_LOCALS];
    uint32_t fed;           /**< bytes of the file read so far */
    uint32_t keep;          /**< end of the last whole message */
    uint16_t crc;           /**< file CRC over [0, keep) */
    bool header_ok;
    bool zero_size;         /**< the header says zero: the end never came */
    bool ours;
    bool stopped;           /**< a byte that is not this device's: nothing after counts */
    bool session_seen;
    bool ended;             /**< the activity is there: only the CRC and the header are missing */
    bool seen_data;         /**< a data message went by: the first one decides `ours` */
    /* the ride as the points tell it */
    bool running;
    bool timed;             /**< a timer event or a point gave a time */
    uint32_t run_from;
    uint32_t timer_ms;
    uint32_t first_time;
    uint32_t last_time;
    bool dist_valid;
    float first_dist_m;
    float dist_m;
    uint32_t dist_raw;      /**< the distance of the last point as the file has it, in cm */
    bool alt_valid;
    float up_ref_m;
    float down_ref_m;
    float ascent_m;
    float descent_m;
    uint32_t records;
    uint16_t laps;
    struct fit_repair_part ride;
    struct fit_repair_part lap;
    /* the end being written */
    struct fit_enc enc;
    struct fit_totals ride_out;
    struct fit_totals lap_out;
    uint8_t step;
};

/**
 * Whether a name is one the storage service gives a ride: `DDMMYY.FIT`, or
 * `DDMMYYA.FIT` to `DDMMYYZ.FIT` for the next rides of the day (`fit_start()`
 * in `svc/storage/storage_svc.c`). Nothing else on the card is read.
 */
bool fit_repair_is_ride_name(const char *name);

/** Start reading a file */
void fit_repair_init(struct fit_repair *r);

/** The next bytes of the file, in order, from the first */
void fit_repair_feed(struct fit_repair *r, const uint8_t *buf, size_t n);

/**
 * Whether the rest of the file can still change anything: false once the
 * header showed a file that is not open, once a byte that is not this
 * device's stopped the reading, or once the activity went by. The caller
 * may stop reading there.
 */
bool fit_repair_wants_more(const struct fit_repair *r);

/**
 * Whether the file read so far can still be one to close or delete: the
 * reading met this device's file_id, or has not stopped before it. A header
 * that is not open stops it, as the bytes of another writer do. The storage
 * asks it after the first sector of each
 * ride file, so that a file it would read whole only to leave alone, another
 * maker's or one torn before its file_id, never takes the place of one to
 * close.
 */
bool fit_repair_may_close(const struct fit_repair *r);

/** What to do with the file, once it was read to its end */
enum fit_repair_action fit_repair_verdict(const struct fit_repair *r);

/** Bytes to keep from the start of the file: the rest is cut */
uint32_t fit_repair_keep(const struct fit_repair *r);

/**
 * The next block to add after the kept bytes; call until it gives 0. Only
 * for a file whose verdict is FIT_REPAIR_CLOSE.
 *
 * @return bytes put in buf, 0 when the end is complete (or cap too small)
 */
size_t fit_repair_next(struct fit_repair *r, uint8_t *buf, size_t cap);

/** The header with the final size, to write over the first bytes */
size_t fit_repair_header(const struct fit_repair *r, uint8_t *buf, size_t cap);

#endif /* MODEL_FIT_REPAIR_H_ */
