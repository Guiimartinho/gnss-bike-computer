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
 */

#ifndef MODEL_FIT_SESSION_H_
#define MODEL_FIT_SESSION_H_

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "model/fit_encode.h"

/** Where the bytes go: the file on the card, or a buffer in a test */
struct fit_sink {
    /** Add n bytes at the end; false means the file stops there */
    bool (*append)(void *ctx, const uint8_t *buf, size_t n);
    /** Write n bytes over the first ones of the file: the header, at the end */
    bool (*overwrite_head)(void *ctx, const uint8_t *buf, size_t n);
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
 * One point of the ride.
 *
 * @return false if no file is open or the write failed (the file stops)
 */
bool fit_session_point(struct fit_session *s, const struct fit_record *r);

/**
 * Follow the ride: a timer event when the timer stopped or started again,
 * then the lap that closed since the last call, if one did.
 *
 * @return false if no file is open or a write failed (the file stops)
 */
bool fit_session_update(struct fit_session *s, const struct fit_session_ride *r);

/**
 * End the file: the timer stops, the lap the end of the ride closed (if it
 * closed one), the session, the activity, and the header written again
 * with the size the file ended up with. The file is closed for the session
 * whatever happens.
 *
 * @return true if every byte reached the sink
 */
bool fit_session_end(struct fit_session *s, const struct fit_session_ride *r);

/** Whether a file is open */
bool fit_session_is_open(const struct fit_session *s);

#endif /* MODEL_FIT_SESSION_H_ */
