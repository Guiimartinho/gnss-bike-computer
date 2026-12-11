/**
 * @file fit_repair.c
 * @brief Close, at the next boot, the FIT file a power cut left open
 *
 * Rules and sources in model/fit_repair.h.
 */

#include <math.h>
#include <string.h>

#include "model/fit_repair.h"

/* The messages and fields read here, as `fit_encode.c` writes them */
#define MSG_FILE_ID         0U
#define MSG_SESSION         18U
#define MSG_LAP             19U
#define MSG_RECORD          20U
#define MSG_EVENT           21U
#define MSG_ACTIVITY        34U

#define F_TIMESTAMP         253U
#define F_MANUFACTURER      1U      /* file_id */
#define F_ALTITUDE          2U      /* record: scale 5, offset 500 */
#define F_HEART_RATE        3U
#define F_CADENCE           4U
#define F_DISTANCE          5U      /* scale 100 */
#define F_SPEED             6U      /* scale 1000, m/s */
#define F_POWER             7U
#define F_EVENT             0U      /* event */
#define F_EVENT_TYPE        1U

#define EVENT_TIMER         0U
#define EVENT_TYPE_START    0U
#define EVENT_TYPE_STOP_ALL 4U

/** The dead band of the climb in `attitude.c` and of the descent in `activity.c` */
#define REPAIR_HYST_M       2.0f
/** The most a clock of the ride steps back: GNSS, phone and PC give the time in turn */
#define REPAIR_BACK_S       3600U
/** The most a ride stays silent: a longer gap is no stop of the same ride */
#define REPAIR_GAP_S        86400U

/* Bits of a record header byte */
#define HDR_COMPRESSED      0x80U
#define HDR_DEFINITION      0x40U
#define HDR_DEV_DATA        0x20U
#define HDR_RESERVED        0x10U
#define HDR_LOCAL           0x0FU

/** Bytes of a definition before its fields */
#define DEF_FIXED           6U

enum {
    STEP_START = 0,
    STEP_TIMER,
    STEP_LAP,
    STEP_SESSION,
    STEP_END,
    STEP_DONE,
};

bool fit_repair_is_ride_name(const char *name)
{
    size_t len = 0U;

    if (name == NULL) {
        return false;
    }
    /* the length, up to one past the longest name of a ride */
    while ((len < 12U) && (name[len] != '\0')) {
        len++;
    }
    if ((len != 10U) && (len != 11U)) {
        return false;
    }
    for (size_t i = 0U; i < 6U; i++) {
        if ((name[i] < '0') || (name[i] > '9')) {
            return false;
        }
    }
    if ((len == 11U) && ((name[6] < 'A') || (name[6] > 'Z'))) {
        return false;
    }

    return strcmp(&name[len - 4U], ".FIT") == 0;
}

void fit_repair_init(struct fit_repair *r)
{
    if (r != NULL) {
        (void)memset(r, 0, sizeof(*r));
    }
}

/** A field read as unsigned, little endian; false if the message lacks it or it is absent */
static bool field(const struct fit_repair_def *d, const uint8_t *data, uint8_t num, uint32_t *out)
{
    uint16_t at = 0U;

    for (uint8_t i = 0U; i < d->n; i++) {
        uint8_t len = d->len[i];

        if (d->num[i] == num) {
            uint32_t v = 0U;
            uint32_t absent = 0U;

            if ((len == 0U) || (len > 4U)) {
                return false;
            }
            for (uint8_t b = 0U; b < len; b++) {
                v |= (uint32_t)data[at + b] << (8U * b);
                absent |= 0xFFUL << (8U * b);
            }
            if (v == absent) {
                /* all ones: the format's "no value" for an unsigned field */
                return false;
            }
            *out = v;
            return true;
        }
        at = (uint16_t)(at + len);
    }

    return false;
}

/** The timer of the file at time t */
static uint32_t timer_at(const struct fit_repair *r, uint32_t t)
{
    uint32_t ms = r->timer_ms;

    if (r->running && (t > r->run_from)) {
        ms += (t - r->run_from) * 1000U;
    }

    return ms;
}

static void note_time(struct fit_repair *r, uint32_t t)
{
    if (!r->timed) {
        r->timed = true;
        r->first_time = t;
        r->last_time = t;
    }
    if (t > r->last_time) {
        r->last_time = t;
    }
}

/** A stretch that starts now: the whole ride, or the lap after a lap message */
static void part_begin(const struct fit_repair *r, struct fit_repair_part *p, uint32_t t)
{
    (void)memset(p, 0, sizeof(*p));
    p->start_time = t;
    p->timer0_ms = timer_at(r, t);
    p->dist0_m = r->dist_m;
    p->dist0_valid = r->dist_valid;
    p->ascent0_m = r->ascent_m;
    p->descent0_m = r->descent_m;
}

/** Climb and descent over every point, with the dead band of the model */
static void climb(struct fit_repair *r, float alt)
{
    if (!r->alt_valid) {
        r->alt_valid = true;
        r->up_ref_m = alt;
        r->down_ref_m = alt;
        return;
    }
    if (alt > (r->up_ref_m + REPAIR_HYST_M)) {
        r->ascent_m += alt - r->up_ref_m;
        r->up_ref_m = alt;
    } else if ((alt + REPAIR_HYST_M) < r->up_ref_m) {
        r->up_ref_m = alt;
    } else {
        /* inside the band: noise */
    }
    if ((alt + REPAIR_HYST_M) < r->down_ref_m) {
        r->descent_m += r->down_ref_m - alt;
        r->down_ref_m = alt;
    } else if (alt > (r->down_ref_m + REPAIR_HYST_M)) {
        r->down_ref_m = alt;
    } else {
        /* inside the band: noise */
    }
}

/** What a point running adds to a stretch: speed, heart rate, cadence, power */
static void part_add(struct fit_repair_part *p, const struct fit_repair_def *d, const uint8_t *data)
{
    uint32_t v;

    if (field(d, data, F_SPEED, &v)) {
        float kmh = ((float)v / 1000.0f) * 3.6f;

        if (kmh > p->max_speed_kmh) {
            p->max_speed_kmh = kmh;
        }
    }
    if (field(d, data, F_HEART_RATE, &v) && (v != 0U)) {
        p->hr_sum += v;
        p->hr_n++;
        if (v > p->hr_max) {
            p->hr_max = (uint8_t)v;
        }
    }
    /*
     * Every point counts, as activity_avg_cadence() counts every sample: the
     * point stores a cadence of zero as absent, and the coasting is a zero of
     * the average there too.
     */
    if (field(d, data, F_CADENCE, &v)) {
        p->cad_sum += v;
    }
    p->cad_n++;
    if (field(d, data, F_POWER, &v)) {
        p->pow_sum += v;
        p->pow_n++;
        if (v > p->pow_max) {
            p->pow_max = (uint16_t)v;
        }
    }
}

static void take_record(struct fit_repair *r, const struct fit_repair_def *d, const uint8_t *data)
{
    uint32_t v;

    r->records++;
    r->ride.records++;
    r->lap.records++;
    if (field(d, data, F_TIMESTAMP, &v) && (v != 0U)) {
        note_time(r, v);
    }
    if (field(d, data, F_DISTANCE, &v)) {
        float m = (float)v / 100.0f;

        if (!r->dist_valid) {
            r->dist_valid = true;
            r->first_dist_m = m;
        }
        r->dist_m = m;
        r->dist_raw = v;
    }
    if (field(d, data, F_ALTITUDE, &v)) {
        climb(r, ((float)v / 5.0f) - 500.0f);
    }
    if (r->running) {
        part_add(&r->ride, d, data);
        part_add(&r->lap, d, data);
    }
}

static void take_event(struct fit_repair *r, const struct fit_repair_def *d, const uint8_t *data)
{
    uint32_t ev;
    uint32_t type;
    uint32_t t;

    if (!field(d, data, F_EVENT, &ev) || (ev != EVENT_TIMER) ||
        !field(d, data, F_EVENT_TYPE, &type) || !field(d, data, F_TIMESTAMP, &t)) {
        return;
    }
    note_time(r, t);
    if ((type == EVENT_TYPE_START) && !r->running) {
        r->running = true;
        r->run_from = t;
    } else if ((type == EVENT_TYPE_STOP_ALL) && r->running) {
        r->timer_ms = timer_at(r, t);
        r->running = false;
    } else {
        /* a second start or stop changes nothing */
    }
}

/**
 * Whether a message can follow the ones kept, in one ride. A card that loses
 * a write at a power cut can hand back the old content of a sector, and the
 * old content of a deleted ride of this device is made of the same messages:
 * it passes every check of the form. It fails these. The distance of a point
 * is the ride's, which never goes down (`storage_svc.c` writes
 * `ride_dist_m`, and every ride has a file of its own); the clock steps back
 * a little when its source changes (`fit_session.c` allows for it), but not
 * an hour, and a ride does not stop for a day.
 */
static bool fits_the_ride(const struct fit_repair *r, const struct fit_repair_def *d,
                          const uint8_t *data)
{
    uint32_t v;

    if (r->timed && field(d, data, F_TIMESTAMP, &v) && (v != 0U)) {
        if ((v < r->last_time) && ((r->last_time - v) > REPAIR_BACK_S)) {
            return false;
        }
        if ((v > r->last_time) && ((v - r->last_time) > REPAIR_GAP_S)) {
            return false;
        }
    }
    if ((d->global == MSG_RECORD) && r->dist_valid && field(d, data, F_DISTANCE, &v) &&
        (v < r->dist_raw)) {
        return false;
    }

    return true;
}

/** A data message went by whole; false if it shows the file is not this device's */
static bool take_data(struct fit_repair *r, const struct fit_repair_def *d, const uint8_t *data)
{
    uint32_t v;

    if (!r->seen_data) {
        /* the first data message is the file_id, and it says who wrote the file */
        r->seen_data = true;
        if ((d->global != MSG_FILE_ID) || !field(d, data, F_MANUFACTURER, &v) ||
            (v != FIT_MANUFACTURER_DEV)) {
            return false;
        }
        r->ours = true;
        return true;
    }
    if (!fits_the_ride(r, d, data)) {
        /* not this ride's: what is kept ends before it */
        return false;
    }

    switch (d->global) {
    case MSG_RECORD:
        take_record(r, d, data);
        break;
    case MSG_EVENT:
        take_event(r, d, data);
        break;
    case MSG_LAP:
        r->laps++;
        if (field(d, data, F_TIMESTAMP, &v)) {
            note_time(r, v);
        } else {
            v = r->last_time;
        }
        /* the points after a lap belong to the next one */
        part_begin(r, &r->lap, v);
        break;
    case MSG_SESSION:
        r->session_seen = true;
        break;
    case MSG_ACTIVITY:
        /* what follows is the CRC: the reading is over */
        r->ended = true;
        break;
    default:
        break;
    }

    return true;
}

/** A definition went by whole; false if it is not one this device writes */
static bool take_definition(struct fit_repair *r)
{
    struct fit_repair_def *d = &r->def[r->msg[0] & HDR_LOCAL];
    uint16_t size = 0U;

    d->global = (uint16_t)((uint16_t)r->msg[3] | ((uint16_t)r->msg[4] << 8));
    d->n = r->msg[5];
    for (uint8_t i = 0U; i < d->n; i++) {
        d->num[i] = r->msg[DEF_FIXED + (3U * i)];
        d->len[i] = r->msg[DEF_FIXED + (3U * i) + 1U];
        if (d->len[i] == 0U) {
            return false;
        }
        size = (uint16_t)(size + d->len[i]);
    }
    if ((1U + (uint32_t)size) > FIT_REPAIR_MSG_MAX) {
        /* longer than any message of this device */
        return false;
    }
    d->size = size;
    d->defined = true;

    return true;
}

/** The header of the file, its first fourteen bytes */
static void take_header(struct fit_repair *r)
{
    const uint8_t *h = r->msg;
    uint16_t crc = (uint16_t)((uint16_t)h[12] | ((uint16_t)h[13] << 8));
    uint32_t size = (uint32_t)h[4] | ((uint32_t)h[5] << 8) | ((uint32_t)h[6] << 16) |
                    ((uint32_t)h[7] << 24);

    if ((h[0] != FIT_HEADER_LEN) || (h[8] != (uint8_t)'.') || (h[9] != (uint8_t)'F') ||
        (h[10] != (uint8_t)'I') || (h[11] != (uint8_t)'T') || (fit_crc(0U, h, 12U) != crc)) {
        r->stopped = true;
        return;
    }
    r->header_ok = true;
    r->zero_size = (size == 0U);
    if (!r->zero_size) {
        /* the end came: the file is closed and nothing else matters */
        r->stopped = true;
        return;
    }
    r->crc = fit_crc(0U, h, FIT_HEADER_LEN);
    r->keep = FIT_HEADER_LEN;
}

/** The bytes the message that starts with h takes before more is known; 0 stops */
static uint16_t first_need(const struct fit_repair *r, uint8_t h)
{
    uint8_t local = (uint8_t)(h & HDR_LOCAL);

    if ((h & HDR_COMPRESSED) != 0U) {
        /* a compressed timestamp header: this device never writes one */
        return 0U;
    }
    if (local >= FIT_REPAIR_LOCALS) {
        return 0U;
    }
    if ((h & HDR_DEFINITION) != 0U) {
        return ((h & HDR_DEV_DATA) != 0U) ? 0U : DEF_FIXED;
    }
    if (((h & (HDR_DEV_DATA | HDR_RESERVED)) != 0U) || !r->def[local].defined) {
        return 0U;
    }

    return (uint16_t)(1U + r->def[local].size);
}

/** The message in msg[] is whole: read it, and keep it if it is this device's */
static void take_message(struct fit_repair *r)
{
    bool ok;

    if ((r->msg[0] & HDR_DEFINITION) != 0U) {
        ok = take_definition(r);
    } else {
        ok = take_data(r, &r->def[r->msg[0] & HDR_LOCAL], &r->msg[1]);
    }
    if (!ok) {
        r->stopped = true;
        return;
    }
    r->crc = fit_crc(r->crc, r->msg, r->have);
    r->keep += r->have;
    if (r->ended) {
        r->stopped = true;
    }
}

void fit_repair_feed(struct fit_repair *r, const uint8_t *buf, size_t n)
{
    if ((r == NULL) || (buf == NULL)) {
        return;
    }

    for (size_t i = 0U; i < n; i++) {
        uint8_t b = buf[i];

        r->fed++;
        if (r->stopped) {
            continue;
        }
        if (!r->header_ok) {
            r->msg[r->have] = b;
            r->have++;
            if (r->have == FIT_HEADER_LEN) {
                take_header(r);
                r->have = 0U;
            }
            continue;
        }
        if (r->have == 0U) {
            r->need = first_need(r, b);
            if (r->need == 0U) {
                r->stopped = true;
                continue;
            }
        }
        r->msg[r->have] = b;
        r->have++;
        if ((r->have == DEF_FIXED) && ((r->msg[0] & HDR_DEFINITION) != 0U)) {
            /* the fixed part of a definition: little endian, and not too many fields */
            if ((r->msg[2] != 0U) || (r->msg[5] > FIT_REPAIR_FIELDS)) {
                r->stopped = true;
                continue;
            }
            r->need = (uint16_t)(DEF_FIXED + (3U * r->msg[5]));
        }
        if (r->have == r->need) {
            take_message(r);
            r->have = 0U;
        }
    }
}

bool fit_repair_wants_more(const struct fit_repair *r)
{
    return (r != NULL) && !r->stopped;
}

bool fit_repair_may_close(const struct fit_repair *r)
{
    /*
     * What the verdict leaves alone stops the reading before a file_id of
     * this device: a header that is not open, or the bytes of another writer.
     */
    return (r != NULL) && (r->ours || !r->stopped);
}

enum fit_repair_action fit_repair_verdict(const struct fit_repair *r)
{
    if (r == NULL) {
        return FIT_REPAIR_LEAVE;
    }
    if (r->fed == 0U) {
        /* created, and the power went before the first sync */
        return FIT_REPAIR_DELETE;
    }
    if (!r->header_ok || !r->zero_size || !r->ours) {
        return FIT_REPAIR_LEAVE;
    }

    return (r->records == 0U) ? FIT_REPAIR_DELETE : FIT_REPAIR_CLOSE;
}

uint32_t fit_repair_keep(const struct fit_repair *r)
{
    return (r != NULL) ? r->keep : 0U;
}

/** The totals of a stretch, as `fit_totals` carries them to the encoder */
static void totals_of(const struct fit_repair *r, const struct fit_repair_part *p,
                      struct fit_totals *t)
{
    uint32_t timer = timer_at(r, r->last_time);
    float dist0 = p->dist0_valid ? p->dist0_m : r->first_dist_m;

    (void)memset(t, 0, sizeof(*t));
    t->start_time = p->start_time;
    t->end_time = r->last_time;
    t->elapsed_ms = (r->last_time > p->start_time) ? ((r->last_time - p->start_time) * 1000U) : 0U;
    t->timer_ms = (timer > p->timer0_ms) ? (timer - p->timer0_ms) : 0U;
    t->dist_m = (r->dist_valid && (r->dist_m > dist0)) ? (r->dist_m - dist0) : 0.0f;
    t->ascent_m = r->ascent_m - p->ascent0_m;
    t->descent_m = r->descent_m - p->descent0_m;
    if (t->timer_ms != 0U) {
        t->avg_speed_kmh = (t->dist_m / ((float)t->timer_ms / 1000.0f)) * 3.6f;
    }
    t->max_speed_kmh = p->max_speed_kmh;
    if (p->pow_n != 0U) {
        t->avg_power_w = (uint16_t)(p->pow_sum / p->pow_n);
    }
    t->max_power_w = p->pow_max;
    /* watt-seconds to kilojoules, about a kilocalorie each (`activity_calories()`) */
    t->calories_kcal = (uint16_t)(((p->pow_sum / 1000U) > 65534U) ? 65534U : (p->pow_sum / 1000U));
    if (p->hr_n != 0U) {
        t->avg_hr_bpm = (uint8_t)(p->hr_sum / p->hr_n);
    }
    t->max_hr_bpm = p->hr_max;
    if (p->cad_n != 0U) {
        uint32_t cad = p->cad_sum / p->cad_n;

        t->avg_cadence_rpm = (uint8_t)((cad > 254U) ? 254U : cad);
    }
}

/** Count the stretches and take the encoder up where the file stops */
static void finish(struct fit_repair *r)
{
    r->ride.start_time = r->first_time;
    totals_of(r, &r->ride, &r->ride_out);
    if (r->laps == 0U) {
        /* no lap in the file: the only lap is the whole ride */
        r->lap = r->ride;
    }
    totals_of(r, &r->lap, &r->lap_out);

    r->enc.crc = r->crc;
    r->enc.data_size = r->keep - FIT_HEADER_LEN;
    r->enc.laps = r->laps;
    r->enc.defined = 0U;        /* the end defines what it writes again */
    r->enc.started = true;
}

size_t fit_repair_next(struct fit_repair *r, uint8_t *buf, size_t cap)
{
    if ((r == NULL) || (buf == NULL) || (cap < FIT_BLOCK_MAX) ||
        (fit_repair_verdict(r) != FIT_REPAIR_CLOSE)) {
        return 0U;
    }
    if (r->step == STEP_START) {
        finish(r);
        r->step = STEP_TIMER;
    }

    while (r->step != STEP_DONE) {
        size_t n = 0U;
        uint8_t step = r->step;

        r->step++;
        switch (step) {
        case STEP_TIMER:
            if (!r->session_seen && r->running) {
                n = fit_enc_timer(&r->enc, buf, cap, r->last_time, false);
            }
            break;
        case STEP_LAP:
            /* the open lap, if it holds points; a file without laps gets one */
            if (!r->session_seen && ((r->laps == 0U) || (r->lap.records != 0U))) {
                n = fit_enc_lap(&r->enc, buf, cap, &r->lap_out);
            }
            break;
        case STEP_SESSION:
            if (!r->session_seen) {
                n = fit_enc_session(&r->enc, buf, cap, &r->ride_out);
            }
            break;
        case STEP_END:
            if (!r->ended) {
                n = fit_enc_end(&r->enc, buf, cap, &r->ride_out);
            } else {
                /* the activity is there and only its CRC was missing */
                buf[0] = (uint8_t)(r->crc & 0xFFU);
                buf[1] = (uint8_t)((r->crc >> 8) & 0xFFU);
                n = 2U;
            }
            break;
        default:
            break;
        }
        if (n != 0U) {
            return n;
        }
    }

    return 0U;
}

size_t fit_repair_header(const struct fit_repair *r, uint8_t *buf, size_t cap)
{
    if ((r == NULL) || (r->step != STEP_DONE)) {
        return 0U;
    }

    return fit_enc_header(&r->enc, buf, cap);
}
