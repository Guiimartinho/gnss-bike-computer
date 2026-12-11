/**
 * @file segment_record.h
 * @brief The rider's effort on a segment, point by point, to keep a record
 *
 * The legacy only reads segments (`legacy/source/routes/Segment.cpp`): the
 * file holds the reference, and the rider is compared with it. The port
 * keeps the rider's effort as well, so a faster ride becomes the reference
 * the next one races against, in the same file and format.
 *
 * Each epoch the legacy works out, on the segment, the reference time at
 * the rider's position and the rider's time since the start, and the
 * advance is their difference (`Segment.cpp:418-419`). The same two
 * numbers, kept as a pair, say when the rider went by each point of the
 * reference: a point whose reference time lies between two pairs gets the
 * rider's time interpolated between them, so the record needs no track of
 * its own and keeps the geometry of the segment. At the end, the rider's
 * time on the last point is the legacy's (`Segment.cpp:445-447`), and the
 * points the pairs did not reach are interpolated up to it.
 *
 * A record replaces the reference only when it is faster and not less than
 * half of it (seg_record_worth_keeping()): a GPS jump that cuts a stretch
 * gives a time far below the reference, and a wrong one would stay there as
 * the target of every ride after it.
 *
 * Plain C, without Zephyr, for the host tests.
 */

#ifndef MODEL_SEGMENT_RECORD_H
#define MODEL_SEGMENT_RECORD_H

#include <stdbool.h>
#include <stdint.h>

#include "model/liste_points.h"

#ifdef __cplusplus
extern "C" {
#endif

/** A record is kept only at this share of the reference time or above */
#define SEG_RECORD_MIN_RATIO    0.5f

/** The rider's effort on one segment */
struct seg_record {
    float *t;           /**< rider's time at each point, s since the start; the caller's */
    uint16_t cap;       /**< points t holds */
    uint16_t next;      /**< first point without a time */
    float ref_last;     /**< reference time of the last pair, s from the first point */
    float ride_last;    /**< rider's time of the last pair, s since the start */
};

/**
 * The rider passed the first point: the effort starts at 0 there.
 *
 * @param r the record
 * @param t storage for the times, one per point of the segment
 * @param cap points @p t holds
 */
void seg_record_start(struct seg_record *r, float *t, uint16_t cap);

/**
 * One epoch on the segment.
 *
 * Gives a time to every point whose reference time the rider has reached.
 * A pair that goes back on either clock, as a GPS step back does, is left
 * out: the next one that goes forward covers the same points. The last
 * point waits for seg_record_finish().
 *
 * @param r the record
 * @param ref the points of the reference, `rtime` from the first point
 * @param ref_now reference time at the rider's position, s from the first point
 * @param ride_now rider's time since the start, s
 */
void seg_record_step(struct seg_record *r, const liste_points_t *ref, float ref_now,
                     float ride_now);

/**
 * The rider went by the last point at @p ride_end.
 *
 * Gives a time to the points no pair reached, up to the finish, and keeps
 * the times from going back: the legacy finds the finish on the rider's own
 * track, a little before the last pair at times.
 *
 * @return false when there is no effort to keep: fewer than two points or a
 *         finish time that is not a number above zero
 */
bool seg_record_finish(struct seg_record *r, const liste_points_t *ref, float ride_end);

/**
 * Is an effort of @p ride_end seconds a record to keep over a reference of
 * @p ref_total seconds?
 *
 * Faster than the reference, and not less than SEG_RECORD_MIN_RATIO of it.
 */
bool seg_record_worth_keeping(float ride_end, float ref_total);

#ifdef __cplusplus
}
#endif

#endif /* MODEL_SEGMENT_RECORD_H */
