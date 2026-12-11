/**
 * @file fit_session.h
 * @brief The FIT file of one ride, written as the ride goes
 *
 * The rules of the file, apart from the file system: what goes in when the
 * file opens, at each point, when the timer stops or starts again, when a
 * lap closes and when the ride ends. The storage service owns the file
 * (`svc/storage/storage_svc.c`) and gives the session a sink to write
 * through; a host test gives it a buffer. The bytes themselves come from
 * `model/fit_encode.h`.
 *
 * **A lap goes into the file once.** The model closes a lap and sends the
 * totals of the last lap it closed with every message, beside the number of
 * laps closed so far (`app_activity`). The session keeps the model's count
 * as it was when the file last took a lap, and writes the lap only when the
 * count passes it. That covers the three ways the file ends:
 *
 * | End | What the model sent | What the file gets |
 * |---|---|---|
 * | The ride closes with something in the open lap | `activity_finish()` closed it: the count went up | that lap |
 * | The ride closes right after a lap closed | the open lap was empty and stayed open: same count | no lap, where the file used to repeat the last one |
 * | The card leaves before the ride closes | the last totals, the count of laps already written | no lap |
 *
 * A file that opens in the middle of a ride (after the card came back from
 * the PC) starts from the model's count of that moment, so a lap that
 * closed before the file existed is not written into it. A count that goes
 * down means the model started a ride over while the file was open: the
 * session counts from there and writes nothing.
 *
 * If two laps closed between two messages, only the last one reaches the
 * file: the message carries the totals of one lap. The model sends a message
 * every epoch and a lap takes at least one, so it does not happen in the
 * firmware.
 *
 * **What was written survives a power cut.** The file system writes the size
 * of a file into its directory entry only when the file is synced or
 * closed, so a file that is never synced comes back empty after a reset. The
 * session asks the sink for a sync every FIT_SYNC_PERIOD_S of ride time and
 * after each lap, which starts the period again; a power cut loses at most
 * the last five minutes. The end asks for one more, after its last byte and
 * before the header: a power cut while the file closes then leaves either
 * the header of the start over a whole file, which the next mount closes
 * (`model/fit_repair.h`), or the finished file, never a header that counts
 * bytes the directory does not have.
 * Each sync costs one erase of the 4 KB page that holds the directory entry
 * on the soldered NOR flash, which has no wear levelling under FatFs: about
 * 15 an hour, where the text log of the legacy costs 13 a kilometre
 * (`docs/09-armazenamento-usb.md`).
 */

#ifndef MODEL_FIT_SESSION_H_
#define MODEL_FIT_SESSION_H_

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "model/fit_encode.h"

/** Ride time between two syncs of the file, in seconds */
#define FIT_SYNC_PERIOD_S       300U

/** Where the bytes go: the file on the card, or a buffer in a test */
struct fit_sink {
    /** Add n bytes at the end; false means the file stops there */
    bool (*append)(void *ctx, const uint8_t *buf, size_t n);
    /** Write n bytes over the first ones of the file: the header, at the end */
    bool (*overwrite_head)(void *ctx, const uint8_t *buf, size_t n);
    /**
     * Make what was written survive a power cut; NULL when the medium needs
     * nothing. A failed sync is the sink's to report: the file goes on, since
     * nothing is missing from it, and the next period tries again.
     */
    bool (*sync)(void *ctx);
};

/** What the model says of the ride, in the shape the session needs */
struct fit_session_ride {
    struct fit_totals ride;     /**< the totals so far */
    struct fit_totals lap;      /**< the last lap the model closed */
    uint16_t laps;              /**< laps the model closed so far */
    bool running;               /**< the timer counts */
};

/** One file being written */
struct fit_session {
    struct fit_enc enc;
    uint8_t block[FIT_BLOCK_MAX];   /**< one message at a time */
    const struct fit_sink *sink;
    void *ctx;
    uint32_t synced_at;         /**< FIT time of the last sync, or of the start */
    uint16_t laps_out;          /**< the model's count when the file last took a lap */
    bool open;                  /**< bytes still go to the sink */
    bool running;               /**< the timer as the file last said it */
};

/**
 * Tie the session to its sink. No file is open after this.
 *
 * @param ctx handed back to every call of the sink
 */
void fit_session_init(struct fit_session *s, const struct fit_sink *sink, void *ctx);

/**
 * Start a file: the header with the size still zero, the file_id and the
 * start of the timer.
 *
 * @param created FIT time of the first point; 0 (no date yet) opens nothing
 * @param laps the model's count of closed laps now
 * @return true with the file open; false if a write failed or an argument
 *         is wrong, and the file is then closed for the session
 */
bool fit_session_begin(struct fit_session *s, uint32_t created, uint16_t laps);

/**
 * One point of the ride, and a sync of the file when FIT_SYNC_PERIOD_S went
 * by since the last one. A point without a date leaves the period alone; a
 * clock that went back starts it again from that point.
 *
 * @return false if no file is open or the write failed (the file stops)
 */
bool fit_session_point(struct fit_session *s, const struct fit_record *r);

/**
 * Follow the ride: a timer event when the timer stopped or started again,
 * then the lap that closed since the last call, if one did, and a sync after
 * that lap.
 *
 * @return false if no file is open or a write failed (the file stops)
 */
bool fit_session_update(struct fit_session *s, const struct fit_session_ride *r);

/**
 * End the file: the timer stops, the lap the end of the ride closed (if it
 * closed one), the session, the activity, a sync, and the header written
 * again with the size the file ended up with. A failed sync keeps the
 * header of the start, for the next mount to close. The file is closed for
 * the session whatever happens.
 *
 * @return true if every byte and the sync reached the sink
 */
bool fit_session_end(struct fit_session *s, const struct fit_session_ride *r);

/** Whether a file is open */
bool fit_session_is_open(const struct fit_session *s);

#endif /* MODEL_FIT_SESSION_H_ */
