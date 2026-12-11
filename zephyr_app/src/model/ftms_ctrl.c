/**
 * @file ftms_ctrl.c
 * @brief The control of a trainer through the FTMS control point
 *
 * The rules and the reasons are in `model/ftms_ctrl.h`.
 */

#include <string.h>

#include "model/ftms_ctrl.h"

/** The sint16 of Set Target Power */
#define FTMS_TARGET_MAX_W   0x7FFFU

static void put(struct ftms_ctrl *c, const uint8_t *cmd, uint8_t len)
{
    (void)memcpy(c->next, cmd, len);
    c->next_len = len;
}

/** A write the trainer never started goes again, unless a newer command came */
static void put_back(struct ftms_ctrl *c)
{
    /* not started, so not queued in the trainer either (4.16.4) */
    if ((c->next_len == 0U) && (c->wire[0] != FTMS_OP_REQUEST_CONTROL)) {
        put(c, c->wire, c->wire_len);
    }
}

static void refused(struct ftms_ctrl *c, uint32_t now_ms)
{
    c->backoff = true;
    c->backoff_ms = now_ms;
}

void ftms_ctrl_init(struct ftms_ctrl *c)
{
    (void)memset(c, 0, sizeof(*c));
    c->running = FTMS_CTRL_OP_NONE;
}

void ftms_ctrl_link_up(struct ftms_ctrl *c)
{
    c->linked = true;
}

void ftms_ctrl_link_down(struct ftms_ctrl *c)
{
    /*
     * The control ends with the link (4.16.2.1). A write still in the air
     * is of the old link: its callback only frees its buffer.
     */
    c->linked = false;
    c->gen++;
    c->sub_owed = false;
    c->ready = false;
    c->granted = false;
    c->backoff = false;
    c->running = FTMS_CTRL_OP_NONE;
    c->next_len = 0U;
    if (c->keep_len != 0U) {
        put(c, c->keep, c->keep_len);
    }
}

void ftms_ctrl_data_subscribed(struct ftms_ctrl *c)
{
    if (c->linked) {
        c->sub_owed = true;
    }
}

void ftms_ctrl_indications(struct ftms_ctrl *c, bool on)
{
    c->ready = on && c->linked;
}

bool ftms_ctrl_put(struct ftms_ctrl *c, const uint8_t *cmd, uint8_t len, bool keep)
{
    if ((cmd == NULL) || (len == 0U) || (len > FTMS_CTRL_CMD_MAX)) {
        return c->linked;
    }
    if (keep) {
        (void)memcpy(c->keep, cmd, len);
        c->keep_len = len;
    }
    if (c->linked || keep) {
        put(c, cmd, len);
    }

    return c->linked;
}

bool ftms_ctrl_target(struct ftms_ctrl *c, uint16_t watts)
{
    uint16_t w = (watts > FTMS_TARGET_MAX_W) ? FTMS_TARGET_MAX_W : watts;
    const uint8_t cmd[] = {FTMS_OP_SET_TARGET_POWER, (uint8_t)(w & 0xFFU), (uint8_t)(w >> 8)};

    if (w != 0U) {
        return ftms_ctrl_put(c, cmd, (uint8_t)sizeof(cmd), true);
    }

    c->keep_len = 0U;
    if (c->granted) {
        put(c, cmd, (uint8_t)sizeof(cmd));
    } else if ((c->next_len != 0U) && (c->next[0] == FTMS_OP_SET_TARGET_POWER)) {
        c->next_len = 0U;
    } else {
        /* nothing waits for the trainer */
    }

    return c->linked;
}

enum ftms_ctrl_act ftms_ctrl_next(struct ftms_ctrl *c, uint32_t now_ms, uint32_t *wait_ms,
                                  uint8_t *late_op)
{
    enum ftms_ctrl_act act = FTMS_CTRL_IDLE;

    *wait_ms = 0U;
    *late_op = FTMS_CTRL_OP_NONE;
    if ((c->running != FTMS_CTRL_OP_NONE) && ((now_ms - c->running_ms) >= FTMS_CTRL_ANSWER_MS)) {
        /* its Response Code never came: the next procedure goes anyway */
        *late_op = c->running;
        c->running = FTMS_CTRL_OP_NONE;
    }
    if (c->backoff && ((now_ms - c->backoff_ms) >= FTMS_CTRL_REFUSED_MS)) {
        c->backoff = false;
    }

    if (!c->linked || c->wire_busy) {
        /* a new link, or the callback of the write, asks again */
    } else if (c->sub_owed) {
        c->sub_owed = false;
        c->sub_gen = c->gen;
        act = FTMS_CTRL_SUBSCRIBE;
    } else if (!c->ready || (c->next_len == 0U)) {
        /* the subscription, or a command, asks again */
    } else if (c->running != FTMS_CTRL_OP_NONE) {
        *wait_ms = FTMS_CTRL_ANSWER_MS - (now_ms - c->running_ms);
    } else if (c->backoff) {
        *wait_ms = FTMS_CTRL_REFUSED_MS - (now_ms - c->backoff_ms);
    } else if (!c->granted) {
        c->wire[0] = FTMS_OP_REQUEST_CONTROL;
        c->wire_len = 1U;
        act = FTMS_CTRL_WRITE;
    } else {
        (void)memcpy(c->wire, c->next, c->next_len);
        c->wire_len = c->next_len;
        c->next_len = 0U;
        act = FTMS_CTRL_WRITE;
    }
    if (act == FTMS_CTRL_WRITE) {
        c->wire_busy = true;
        c->wire_gen = c->gen;
    }

    return act;
}

bool ftms_ctrl_written(struct ftms_ctrl *c, uint8_t att_err, uint32_t now_ms)
{
    bool refusal = false;

    if (c->wire_gen != c->gen) {
        /* a write of a link that is gone: only its buffer is free again */
    } else if (att_err == 0U) {
        /* the procedure started: its Response Code ends it (4.16.4) */
        c->running = c->wire[0];
        c->running_ms = now_ms;
    } else {
        put_back(c);
        refused(c, now_ms);
        refusal = true;
    }
    c->wire_busy = false;

    return refusal;
}

void ftms_ctrl_not_sent(struct ftms_ctrl *c, bool no_buf, uint32_t now_ms)
{
    if (c->wire_gen == c->gen) {
        put_back(c);
        if (!no_buf) {
            refused(c, now_ms);
        }
    }
    c->wire_busy = false;
}

void ftms_ctrl_sub_no_buf(struct ftms_ctrl *c)
{
    if (c->linked && (c->sub_gen == c->gen)) {
        c->sub_owed = true;
    }
}

int ftms_ctrl_answer(struct ftms_ctrl *c, const uint8_t *data, uint16_t len, uint32_t now_ms)
{
    if ((data == NULL) || (len < 3U) || (data[0] != FTMS_OP_RESPONSE)) {
        return -1;
    }

    uint8_t op = data[1];
    uint8_t result = data[2];

    if (op == c->running) {
        c->running = FTMS_CTRL_OP_NONE;
    }
    if (op == FTMS_OP_REQUEST_CONTROL) {
        c->granted = (result == FTMS_RESULT_SUCCESS);
        if (!c->granted) {
            refused(c, now_ms);
        }
    } else if (result == FTMS_RESULT_NOT_PERMITTED) {
        /* the control was lost (4.17): asked again, for the setting the trainer should hold */
        c->granted = false;
        refused(c, now_ms);
        if ((c->next_len == 0U) && (c->keep_len != 0U)) {
            put(c, c->keep, c->keep_len);
        }
    } else {
        /* done, or refused for a reason that sending it again would not change */
    }

    return (int)result;
}
