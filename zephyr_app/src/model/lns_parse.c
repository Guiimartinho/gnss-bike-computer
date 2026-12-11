/**
 * @file lns_parse.c
 * @brief Where the phone says it is, read field by field
 *
 * The field table, the units and the rule about the position status are in
 * model/lns_parse.h.
 */

#include <math.h>
#include <string.h>

#include "model/lns_parse.h"

/** Widths of every optional field, in wire order, for the walk */
struct lns_field {
    uint16_t flag;
    uint8_t bytes;
};

static const struct lns_field lns_fields[] = {
    {LNS_F_SPEED, 2U},
    {LNS_F_DISTANCE, 3U},
    {LNS_F_LOCATION, 8U},       /* two sint32 */
    {LNS_F_ELEVATION, 3U},      /* sint24 */
    {LNS_F_HEADING, 2U},
    {LNS_F_ROLLING_TIME, 1U},
    {LNS_F_UTC_TIME, 7U},
};

static uint16_t rd16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static int32_t rd32(const uint8_t *p)
{
    uint32_t v = (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
                 ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);

    return (int32_t)v;
}

/** A signed 24-bit value, sign extended into 32 bits */
static int32_t rd24s(const uint8_t *p)
{
    uint32_t v = (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16);

    if ((v & 0x00800000UL) != 0U) {
        v |= 0xFF000000UL;
    }

    return (int32_t)v;
}

bool lns_parse_location(const uint8_t *data, uint16_t len, struct lns_location *out)
{
    if ((data == NULL) || (out == NULL) || (len < 2U)) {
        return false;
    }

    (void)memset(out, 0, sizeof(*out));

    uint16_t flags = rd16(data);
    uint16_t pos = 2U;

    out->status = (uint8_t)((flags & LNS_F_POS_STATUS_MASK) >> LNS_F_POS_STATUS_SHIFT);

    for (unsigned int i = 0U; i < (sizeof(lns_fields) / sizeof(lns_fields[0])); i++) {
        const struct lns_field *f = &lns_fields[i];

        if ((flags & f->flag) == 0U) {
            continue;
        }

        if ((uint32_t)pos + f->bytes > len) {
            /* the flags promise more than the payload holds */
            (void)memset(out, 0, sizeof(*out));

            return false;
        }

        switch (f->flag) {
        case LNS_F_SPEED:
            out->speed_cms = rd16(&data[pos]);
            out->have_speed = true;
            break;
        case LNS_F_LOCATION:
            out->lat_e7 = rd32(&data[pos]);
            out->lon_e7 = rd32(&data[pos + 4U]);
            out->have_location = true;
            break;
        case LNS_F_ELEVATION:
            out->elevation_cm = rd24s(&data[pos]);
            out->have_elevation = true;
            break;
        case LNS_F_HEADING:
            out->heading_cdeg = rd16(&data[pos]);
            out->have_heading = true;
            break;
        default:
            /*
             * The total distance, the rolling time and the clock. They are
             * walked past so that everything after them lands on the right
             * bytes, and not kept: the device measures its own distance
             * and keeps its own time.
             */
            break;
        }

        pos += f->bytes;
    }

    return true;
}

bool lns_position_is_usable(const struct lns_location *loc)
{
    if ((loc == NULL) || !loc->have_location) {
        return false;
    }

    /*
     * Only a real position. A phone with no fix still sends the field, and
     * an estimated or last-known one would put the rider where the phone
     * last thought it was — which is worse than showing nothing, because
     * it looks like an answer.
     */
    return loc->status == (uint8_t)LNS_POS_OK;
}

void lns_track_init(struct lns_track *t)
{
    if (t != NULL) {
        (void)memset(t, 0, sizeof(*t));
    }
}

int32_t lns_track_speed(struct lns_track *t, int32_t lat_e7, int32_t lon_e7, uint32_t now_ms)
{
    /* metres of one 1e-7 degree of latitude, the radius of distance_between() (vecteur.c) */
    const float m_per_e7 = 6371008.0f * 0.017453292519943295f * 1e-7f;
    int32_t speed = -1;
    uint32_t best_age = 0U;
    uint8_t best = 0U;

    if (t == NULL) {
        return -1;
    }

    /* the oldest position kept at the right age */
    for (uint8_t i = 0U; i < t->n; i++) {
        uint32_t age = now_ms - t->at_ms[i];

        if ((age >= LNS_TRACK_BASE_MIN_MS) && (age <= LNS_TRACK_BASE_MAX_MS) && (age > best_age)) {
            best_age = age;
            best = i;
        }
    }
    if (best_age > 0U) {
        float coslat = cosf((float)lat_e7 * 1e-7f * 0.017453292519943295f);
        float dy = (float)((int64_t)lat_e7 - (int64_t)t->lat_e7[best]) * m_per_e7;
        float dx = (float)((int64_t)lon_e7 - (int64_t)t->lon_e7[best]) * m_per_e7 * coslat;
        float cms = (sqrtf((dx * dx) + (dy * dy)) * 100000.0f) / (float)best_age;

        if (cms <= (float)LNS_TRACK_MAX_CMS) {
            speed = (int32_t)(cms + 0.5f);
        }
    }

    t->lat_e7[t->head] = lat_e7;
    t->lon_e7[t->head] = lon_e7;
    t->at_ms[t->head] = now_ms;
    t->head = (uint8_t)((t->head + 1U) % LNS_TRACK_LEN);
    if (t->n < LNS_TRACK_LEN) {
        t->n++;
    }

    return speed;
}
