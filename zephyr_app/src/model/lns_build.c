/**
 * @file lns_build.c
 * @brief Where the device says it is, field by field (lns_build.h)
 */

#include <string.h>

#include "model/lns_build.h"

/** The range of a sint24, in hundredths of a metre */
#define ELEVATION_CM_MAX    8388607L
#define ELEVATION_CM_MIN    (-8388608L)

/** The largest speed that still rounds into a uint16 of 1/100 m/s */
#define SPEED_MMS_MAX       655354UL

/** A full turn, in thousandths and in hundredths of a degree */
#define TURN_MDEG           360000UL
#define TURN_CDEG           36000UL

/** The largest HDOP that still rounds into a byte of steps of 0.2 */
#define HDOP_MILLI_MAX      51099UL

static void put_le16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)(v & 0xFFU);
    p[1] = (uint8_t)(v >> 8);
}

static void put_le24(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)(v & 0xFFUL);
    p[1] = (uint8_t)((v >> 8) & 0xFFUL);
    p[2] = (uint8_t)((v >> 16) & 0xFFUL);
}

static void put_le32(uint8_t *p, uint32_t v)
{
    put_le16(p, (uint16_t)(v & 0xFFFFUL));
    put_le16(&p[2], (uint16_t)(v >> 16));
}

/** Millimetres to the nearest centimetre, half away from zero, inside a sint24 */
static int32_t elevation_cm_of(int32_t alt_mm)
{
    int32_t cm;

    if (alt_mm >= 0) {
        cm = (alt_mm > (ELEVATION_CM_MAX * 10L)) ? (int32_t)ELEVATION_CM_MAX
                                                  : ((alt_mm + 5) / 10);
    } else {
        cm = (alt_mm < (ELEVATION_CM_MIN * 10L)) ? (int32_t)ELEVATION_CM_MIN
                                                  : -((-alt_mm + 5) / 10);
    }

    return cm;
}

static uint16_t status_bits(uint8_t status)
{
    return (uint16_t)(((uint16_t)status << LNS_F_POS_STATUS_SHIFT) & LNS_F_POS_STATUS_MASK);
}

bool lns_fix_is_own(const struct app_gnss_fix *fix)
{
    return (fix != NULL) && !fix->sim && !fix->phone;
}

bool lns_fix_is_current(const struct app_gnss_fix *fix, uint32_t now_ms)
{
    /* the subtraction of two uptimes stays right through the wrap */
    return lns_fix_is_own(fix) && ((uint32_t)(now_ms - fix->uptime_ms) <= LNS_FIX_MAX_AGE_MS);
}

void lns_location_of_fix(const struct app_gnss_fix *fix, struct lns_location *out)
{
    (void)memset(out, 0, sizeof(*out));
    out->status = (uint8_t)LNS_POS_NONE;
    if ((fix == NULL) || !fix->fix) {
        return;     /* the flags alone: the client learns there is no position */
    }

    out->status = (uint8_t)LNS_POS_OK;
    out->have_location = true;
    out->lat_e7 = fix->lat_e7;
    out->lon_e7 = fix->lon_e7;
    out->have_elevation = true;
    out->elevation_cm = elevation_cm_of(fix->alt_mm);
    out->have_speed = true;
    out->speed_cms = (fix->speed_mms > SPEED_MMS_MAX) ? 0xFFFFU
                                                      : (uint16_t)((fix->speed_mms + 5UL) / 10UL);
    out->have_heading = true;
    /* 359.995 degrees rounds to 360.00, which is 0 */
    out->heading_cdeg = (uint16_t)((((fix->course_mdeg % TURN_MDEG) + 5UL) / 10UL) % TURN_CDEG);
}

uint16_t lns_build_location(const struct lns_location *loc, uint8_t *buf, uint16_t size)
{
    uint16_t flags = status_bits(loc->status);
    uint16_t need = 2U;

    if (loc->have_speed) {
        flags |= LNS_F_SPEED;
        need += 2U;
    }
    if (loc->have_location) {
        flags |= LNS_F_LOCATION;
        need += 8U;
    }
    if (loc->have_elevation) {
        flags |= LNS_F_ELEVATION;
        need += 3U;
    }
    if (loc->have_heading) {
        flags |= LNS_F_HEADING;
        need += 2U;
    }
    if ((buf == NULL) || (size < need)) {
        return 0U;
    }

    /* the order of the fields is the order of their flags */
    uint16_t n = 0U;

    put_le16(&buf[n], flags);
    n += 2U;
    if (loc->have_speed) {
        put_le16(&buf[n], loc->speed_cms);
        n += 2U;
    }
    if (loc->have_location) {
        put_le32(&buf[n], (uint32_t)loc->lat_e7);
        put_le32(&buf[n + 4U], (uint32_t)loc->lon_e7);
        n += 8U;
    }
    if (loc->have_elevation) {
        int32_t cm = loc->elevation_cm;

        if (cm > ELEVATION_CM_MAX) {
            cm = (int32_t)ELEVATION_CM_MAX;
        } else if (cm < ELEVATION_CM_MIN) {
            cm = (int32_t)ELEVATION_CM_MIN;
        } else {
            /* inside the sint24 already */
        }
        put_le24(&buf[n], (uint32_t)cm);    /* two's complement, low 24 bits */
        n += 3U;
    }
    if (loc->have_heading) {
        put_le16(&buf[n], loc->heading_cdeg);
        n += 2U;
    }

    return n;
}

void lns_quality_of_fix(const struct app_gnss_fix *fix, uint32_t now_ms,
                        struct lns_quality *out)
{
    (void)memset(out, 0, sizeof(*out));
    out->status = (uint8_t)LNS_POS_NONE;
    if (!lns_fix_is_current(fix, now_ms)) {
        return;     /* no epoch yet, or the receiver went quiet */
    }

    out->have_beacons = true;
    out->beacons = fix->nsat;
    if (fix->fix) {
        out->status = (uint8_t)LNS_POS_OK;
        if (fix->hdop_milli != 0U) {
            out->have_hdop = true;
            out->hdop_code = (fix->hdop_milli > HDOP_MILLI_MAX)
                                 ? 0xFFU
                                 : (uint8_t)((fix->hdop_milli + 100UL) / 200UL);
        }
    }
}

uint16_t lns_build_quality(const struct lns_quality *q, uint8_t *buf, uint16_t size)
{
    uint16_t flags = status_bits(q->status);
    uint16_t need = 2U;

    if (q->have_beacons) {
        flags |= LNS_Q_BEACONS_IN_SOLUTION;
        need += 1U;
    }
    if (q->have_hdop) {
        flags |= LNS_Q_HDOP;
        need += 1U;
    }
    if ((buf == NULL) || (size < need)) {
        return 0U;
    }

    uint16_t n = 0U;

    put_le16(&buf[n], flags);
    n += 2U;
    if (q->have_beacons) {
        buf[n] = q->beacons;
        n += 1U;
    }
    if (q->have_hdop) {
        buf[n] = q->hdop_code;
        n += 1U;
    }

    return n;
}
