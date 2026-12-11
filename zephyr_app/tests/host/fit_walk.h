/**
 * @file fit_walk.h
 * @brief Walk a FIT file as a reader does, for the host tests
 *
 * Counts the data messages by the local type the encoder gives each kind
 * (`model/fit_encode.c`): 1 event, 2 record, 3 lap, 4 session. On the way it
 * checks that every data message comes after its definition, that no header
 * asks for anything the encoder never writes, and that the walk ends right
 * on the file CRC. It also keeps the total_distance of each lap, in
 * centimetres, so a test can tell one lap from another, and the distance of
 * the records: the first, the last and the largest step between two.
 */

#ifndef FIT_WALK_H_
#define FIT_WALK_H_

#include <stddef.h>
#include <stdint.h>

#include "unity.h"

#include "model/fit_encode.h"

#define FIT_WALK_LAPS_MAX   16U

struct fit_walk {
    unsigned int events;
    unsigned int records;
    unsigned int laps;
    unsigned int sessions;
    uint32_t lap_cm[FIT_WALK_LAPS_MAX];     /**< total_distance of each lap */
    size_t lap_at[FIT_WALK_LAPS_MAX];       /**< offset of each lap, read with the session's offsets */
    uint8_t event_type_last;                /**< of the last event: 0 start, 4 stop_all */
    uint32_t record_cm_first;               /**< distance of the first record */
    uint32_t record_cm_last;                /**< and of the last one */
    uint32_t record_cm_step;                /**< the largest step from one record to the next */
    size_t session_at;                      /**< offset of the session, 0 if none */
};

static inline uint16_t fit_walk_rd16(const uint8_t *file, size_t at)
{
    return (uint16_t)((uint16_t)file[at] | ((uint16_t)file[at + 1U] << 8));
}

static inline uint32_t fit_walk_rd32(const uint8_t *file, size_t at)
{
    return (uint32_t)file[at] | ((uint32_t)file[at + 1U] << 8) |
           ((uint32_t)file[at + 2U] << 16) | ((uint32_t)file[at + 3U] << 24);
}

static inline void fit_walk(const uint8_t *file, size_t len, struct fit_walk *w)
{
    uint8_t sizes[16] = {0};
    size_t at = FIT_HEADER_LEN;
    size_t end = len - 2U;

    *w = (struct fit_walk){0};
    TEST_ASSERT_TRUE_MESSAGE(len > (FIT_HEADER_LEN + 2U), "no data in the file");

    while (at < end) {
        uint8_t hdr = file[at];
        uint8_t local = (uint8_t)(hdr & 0x0FU);

        TEST_ASSERT_EQUAL_UINT8(0U, hdr & 0xB0U);   /* normal header, no dev data */
        if ((hdr & 0x40U) != 0U) {
            uint8_t nf = file[at + 5U];
            size_t bytes = 0U;

            for (uint8_t i = 0U; i < nf; i++) {
                bytes += file[at + 6U + (i * 3U) + 1U];
            }
            sizes[local] = (uint8_t)bytes;
            at += 6U + ((size_t)nf * 3U);
            continue;
        }
        TEST_ASSERT_TRUE_MESSAGE(sizes[local] != 0U, "data before its definition");
        switch (local) {
        case 1U:
            /* timestamp 4, event 1, event_type 1 */
            w->events++;
            w->event_type_last = file[at + 6U];
            break;
        case 2U: {
            /* timestamp 4, position_lat 4, position_long 4, altitude 2,
             * heart_rate 1, cadence 1, distance */
            uint32_t cm = fit_walk_rd32(file, at + 1U + 16U);

            if (w->records == 0U) {
                w->record_cm_first = cm;
            } else if ((cm > w->record_cm_last) && ((cm - w->record_cm_last) > w->record_cm_step)) {
                w->record_cm_step = cm - w->record_cm_last;
            }
            w->record_cm_last = cm;
            w->records++;
            break;
        }
        case 3U:
            /* message_index 2, timestamp 4, start 4, elapsed 4, timer 4, distance */
            if (w->laps < FIT_WALK_LAPS_MAX) {
                w->lap_cm[w->laps] = fit_walk_rd32(file, at + 1U + 18U);
                w->lap_at[w->laps] = at;
            }
            w->laps++;
            break;
        case 4U:
            w->sessions++;
            w->session_at = at;
            break;
        default:
            break;
        }
        at += 1U + sizes[local];
    }
    TEST_ASSERT_EQUAL_size_t(end, at);
}

#endif /* FIT_WALK_H_ */
