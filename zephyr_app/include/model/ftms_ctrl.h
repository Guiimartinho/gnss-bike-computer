/**
 * @file ftms_ctrl.h
 * @brief The control of a trainer through the FTMS control point
 *
 * Every procedure of the control point but Request Control needs the
 * control of the trainer (FTMS 1.0, 4.16.2), which holds until the link
 * ends, the trainer reports it lost or the client sends Reset (4.16.2.1).
 * A write while the indications of the control point are off fails with
 * ATT 0xFD, and one while a procedure runs with "Procedure Already In
 * Progress" (4.16.3). A procedure starts with the Write Response and ends
 * with the indication of its Response Code: 0x80, the op code and the
 * result (4.16.4, 4.16.2.22).
 *
 * Until 2026-12-11 the client did none of it: it wrote each command as it
 * came, without the indications and without the control, so a trainer
 * that follows the specification refused every target power.
 *
 * This machine says what the client does next: turn the indications on,
 * ask for the control while it is missing, then one procedure at a time,
 * the next once the trainer answers the last or FTMS_CTRL_ANSWER_MS go by.
 * After a refusal the next try waits FTMS_CTRL_REFUSED_MS. Only the newest
 * command waits to go. The last setting of the trainer (target power,
 * simulation, resistance) goes again on a new link, since the model sends
 * a target only when it changes; a target of 0 W lets the trainer go and
 * asks for no control.
 *
 * It is pure: the BLE client (`rf/ble_fec_client.c`) holds it under its
 * lock, makes the GATT calls it asks for and reports what came back, and
 * the PC tests it (`tests/host/test_ftms_ctrl.c`).
 */

#ifndef MODEL_FTMS_CTRL_H
#define MODEL_FTMS_CTRL_H

#include <stdbool.h>
#include <stdint.h>

/** Op codes of the control point (FTMS 1.0, Table 4.15) */
#define FTMS_OP_REQUEST_CONTROL         0x00U
#define FTMS_OP_RESET                   0x01U
#define FTMS_OP_SET_TARGET_RESISTANCE   0x04U
#define FTMS_OP_SET_TARGET_POWER        0x05U
#define FTMS_OP_START                   0x07U
#define FTMS_OP_STOP                    0x08U
#define FTMS_OP_SET_SIMULATION          0x11U
#define FTMS_OP_RESPONSE                0x80U

/** Results of a procedure that the machine acts on (Table 4.24) */
#define FTMS_RESULT_SUCCESS             0x01U
#define FTMS_RESULT_NOT_PERMITTED       0x05U

/** No procedure running */
#define FTMS_CTRL_OP_NONE               0xFFU
/** The longest command: the simulation, an op code and six octets */
#define FTMS_CTRL_CMD_MAX               7U
/** Wait for the Response Code of a procedure the trainer started */
#define FTMS_CTRL_ANSWER_MS             3000U
/** Wait after a refusal: of the control, of a write, or of a procedure for want of control */
#define FTMS_CTRL_REFUSED_MS            5000U

/** What the client does now */
enum ftms_ctrl_act {
    FTMS_CTRL_IDLE = 0,     /**< nothing; a wait, when given, says when to ask again */
    FTMS_CTRL_SUBSCRIBE,    /**< turn the indications of the control point on */
    FTMS_CTRL_WRITE,        /**< write wire[0..wire_len) to the control point */
};

struct ftms_ctrl {
    uint8_t next[FTMS_CTRL_CMD_MAX];    /**< the newest command not sent yet */
    uint8_t keep[FTMS_CTRL_CMD_MAX];    /**< the last setting, sent again on a new link */
    uint8_t wire[FTMS_CTRL_CMD_MAX];    /**< the write in the air, kept until its callback */
    uint8_t next_len;                   /**< 0: nothing to send */
    uint8_t keep_len;                   /**< 0: the trainer is let go */
    uint8_t wire_len;
    uint8_t running;                    /**< started at running_ms, not answered yet */
    bool linked;
    bool sub_owed;                      /**< the indications are to be turned on */
    bool ready;                         /**< they are on */
    bool granted;                       /**< Request Control answered Success */
    bool backoff;                       /**< a refusal came at backoff_ms */
    bool wire_busy;                     /**< a write waits for its callback */
    uint32_t running_ms;
    uint32_t backoff_ms;
    uint32_t gen;                       /**< counts the links: an old link's callback is ignored */
    uint32_t wire_gen;                  /**< the link of the write in the air */
    uint32_t sub_gen;                   /**< the link of the subscription asked for */
};

/** A machine with no link and nothing to send; a zeroed one must set running to FTMS_CTRL_OP_NONE */
void ftms_ctrl_init(struct ftms_ctrl *c);

/** A trainer linked */
void ftms_ctrl_link_up(struct ftms_ctrl *c);

/** The link ended: the control with it; the last setting waits for the next link */
void ftms_ctrl_link_down(struct ftms_ctrl *c);

/** The bike data is subscribed: the indications of the control point go next */
void ftms_ctrl_data_subscribed(struct ftms_ctrl *c);

/** The indications of the control point turned on or off */
void ftms_ctrl_indications(struct ftms_ctrl *c, bool on);

/**
 * Leave a command to send, over any older one. A setting (keep) also goes
 * again on the next link, and waits for one when there is none; a command
 * of a moment goes only on the link up now.
 *
 * @return whether a trainer is linked
 */
bool ftms_ctrl_put(struct ftms_ctrl *c, const uint8_t *cmd, uint8_t len, bool keep);

/**
 * The target power of ERG, in watts, sent as a sint16 (Table 4.15) and so
 * held to 32767 W. 0 W lets the trainer go: it is no setting for the next
 * link and asks for no control; with the control held it goes at once, and
 * without it a target not sent yet is dropped.
 *
 * @return whether a trainer is linked
 */
bool ftms_ctrl_target(struct ftms_ctrl *c, uint16_t watts);

/**
 * What to do now. A write fills wire and wire_len, which stay until
 * ftms_ctrl_written() or ftms_ctrl_not_sent().
 *
 * @param wait_ms  out: when nothing is to be done yet, how long until
 *                 asking again makes sense; 0 when another event will ask
 * @param late_op  out: a procedure whose Response Code never came, or
 *                 FTMS_CTRL_OP_NONE
 */
enum ftms_ctrl_act ftms_ctrl_next(struct ftms_ctrl *c, uint32_t now_ms, uint32_t *wait_ms,
                                  uint8_t *late_op);

/**
 * The callback of the write came: 0, the trainer started the procedure;
 * else it refused the write, which goes again after the wait unless a
 * newer command came.
 *
 * @return whether the trainer of this link refused it
 */
bool ftms_ctrl_written(struct ftms_ctrl *c, uint8_t att_err, uint32_t now_ms);

/** The write did not go out; without a buffer it goes again at once */
void ftms_ctrl_not_sent(struct ftms_ctrl *c, bool no_buf, uint32_t now_ms);

/** The subscription did not go out for want of a buffer: it is asked for again */
void ftms_ctrl_sub_no_buf(struct ftms_ctrl *c);

/**
 * An indication of the control point.
 *
 * @return the result of the Response Code, or -1 for anything else
 */
int ftms_ctrl_answer(struct ftms_ctrl *c, const uint8_t *data, uint16_t len, uint32_t now_ms);

#endif /* MODEL_FTMS_CTRL_H */
