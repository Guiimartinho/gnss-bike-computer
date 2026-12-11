/**
 * @file fit_session.c
 * @brief The FIT file of one ride, written as the ride goes
 *
 * Rules and sources in model/fit_session.h.
 */

#include <string.h>

#include "model/fit_session.h"

/** Send what the encoder built; a refused block or a short write ends the file */
static bool push(struct fit_session *s, size_t n)
{
    if (!s->open) {
        return false;
    }
    if ((n == 0U) || !s->sink->append(s->ctx, s->block, n)) {
        s->open = false;
        return false;
    }

    return true;
}

/**
 * Ask the sink to make the file survive a power cut. A failed sync is the
 * sink's to report; the period starts again either way, so a sink that keeps
 * failing is asked once a period and not at every point.
 *
 * @return false only when the sink has a sync and it failed
 */
static bool sync_now(struct fit_session *s, uint32_t time)
{
    s->synced_at = time;

    return (s->sink->sync == NULL) || s->sink->sync(s->ctx);
}

/**
 * The lap the model closed since the file last took one, if it closed one.
 *
 * @param wrote set when a lap went into the file
 */
static bool take_lap(struct fit_session *s, const struct fit_session_ride *r, bool *wrote)
{
    if (r->laps < s->laps_out) {
        /* the model started a ride over while the file was open */
        s->laps_out = r->laps;
        return true;
    }
    if (r->laps == s->laps_out) {
        return true;
    }
    s->laps_out = r->laps;
    *wrote = true;

    return push(s, fit_enc_lap(&s->enc, s->block, sizeof(s->block), &r->lap));
}

void fit_session_init(struct fit_session *s, const struct fit_sink *sink, void *ctx)
{
    if (s == NULL) {
        return;
    }
    (void)memset(s, 0, sizeof(*s));
    s->sink = sink;
    s->ctx = ctx;
}

bool fit_session_begin(struct fit_session *s, uint32_t created, uint16_t laps)
{
    if ((s == NULL) || (s->sink == NULL) || (s->sink->append == NULL) ||
        (s->sink->overwrite_head == NULL) || (created == 0U)) {
        return false;
    }

    s->open = true;
    s->running = true;
    s->laps_out = laps;
    s->synced_at = created;

    return push(s, fit_enc_begin(&s->enc, s->block, sizeof(s->block))) &&
           push(s, fit_enc_file_id(&s->enc, s->block, sizeof(s->block), 0U, created)) &&
           push(s, fit_enc_timer(&s->enc, s->block, sizeof(s->block), created, true));
}

bool fit_session_point(struct fit_session *s, const struct fit_record *r)
{
    if ((s == NULL) || (r == NULL)) {
        return false;
    }
    if (!push(s, fit_enc_record(&s->enc, s->block, sizeof(s->block), r))) {
        return false;
    }

    if (r->time == 0U) {
        /* no date: nothing to measure the period with */
    } else if (r->time < s->synced_at) {
        /* the clock went back: the period starts again from here */
        s->synced_at = r->time;
    } else if ((r->time - s->synced_at) >= FIT_SYNC_PERIOD_S) {
        (void)sync_now(s, r->time);
    } else {
        /* not yet */
    }

    return true;
}

bool fit_session_update(struct fit_session *s, const struct fit_session_ride *r)
{
    if ((s == NULL) || (r == NULL) || !s->open) {
        return false;
    }

    /*
     * A pause is a timer event in the file, so a reader knows the gap in
     * the records is a stop and not a receiver that went quiet.
     */
    if (r->running != s->running) {
        s->running = r->running;
        if (!push(s, fit_enc_timer(&s->enc, s->block, sizeof(s->block), r->ride.end_time,
                                   r->running))) {
            return false;
        }
    }

    bool wrote = false;

    if (!take_lap(s, r, &wrote)) {
        return false;
    }
    if (wrote) {
        /* a lap is a natural point to make the file safe */
        (void)sync_now(s, r->ride.end_time);
    }

    return true;
}

bool fit_session_end(struct fit_session *s, const struct fit_session_ride *r)
{
    if ((s == NULL) || (r == NULL) || !s->open) {
        return false;
    }

    bool ok = push(s, fit_enc_timer(&s->enc, s->block, sizeof(s->block), r->ride.end_time, false));

    /* the lap of the end syncs with the rest of the end, below */
    bool wrote = false;

    s->running = false;
    ok = ok && take_lap(s, r, &wrote);
    /*
     * An activity file has one lap at least, and the session says so
     * (num_laps). The finish of the model always closes one, but the card
     * gate closes on the last totals when the ride does not finish in time
     * (`svc/card_gate.h`), and those may count none: the whole ride is the
     * lap then, as activity_finish() would make it and as the repair
     * writes it (`model/fit_repair.h`). Until 2026-12-11 that file had no
     * lap and a session of one.
     */
    if (ok && (s->enc.laps == 0U)) {
        ok = push(s, fit_enc_lap(&s->enc, s->block, sizeof(s->block), &r->ride));
    }
    ok = ok && push(s, fit_enc_session(&s->enc, s->block, sizeof(s->block), &r->ride));
    ok = ok && push(s, fit_enc_end(&s->enc, s->block, sizeof(s->block), &r->ride));

    /*
     * The end reaches the directory before the header changes. The header
     * first would leave, for the few milliseconds the flash takes, a header
     * that counts bytes the directory does not have, and the next mount
     * leaves a closed header alone (`model/fit_repair.h`).
     */
    ok = ok && sync_now(s, r->ride.end_time);

    /*
     * The header went out with the size still zero; now that the size is
     * known it is written over the first fourteen bytes. The file CRC the
     * encoder just wrote already takes this header into account.
     */
    if (ok) {
        size_t n = fit_enc_header(&s->enc, s->block, sizeof(s->block));

        ok = (n != 0U) && s->sink->overwrite_head(s->ctx, s->block, n);
    }
    s->open = false;

    return ok;
}

bool fit_session_is_open(const struct fit_session *s)
{
    return (s != NULL) && s->open;
}
