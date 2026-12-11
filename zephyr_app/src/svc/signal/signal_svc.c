/**
 * @file signal_svc.c
 * @brief Service of the buzzer and the RGB LED (signal_svc.h, docs/16 Sinais)
 *
 * One thread, above the interface so that the drawing of the LVGL never
 * stretches a beep. It sleeps on its inbox until the next change the
 * annunciator asks for (annunciator.h) and drives the PWM with it:
 *
 *  - chan_notif and chan_signal bring the signals;
 *  - chan_model_state brings the incident, the pairing search and the segment
 *    pace, which the listener takes from the snapshot in place (the snapshot
 *    is too big to copy);
 *  - chan_system_state brings the shutdown: silent and dark at once. The
 *    service takes no part in the acknowledgement of the shutdown: it runs
 *    above the services that do, and the shutdown waits for them;
 *  - the interface gives the rider's choice of sound (signal_svc_sound()).
 *
 * The buzzer (LS601, a passive piezo on two pins through R607 and R608)
 * plays on pwm21 in antiphase: OUT0 with normal polarity and OUT1 inverted,
 * which doubles the swing. Silent is both pins low: OUT1 goes to 0 % with
 * normal polarity. A 0 % inverted channel would park the pin high
 * (pwm_nrfx.c writes the GPIO that way) and leave 3 V DC across the piezo.
 * The RGB LED (D601, common anode on VSYS) lights a colour while its pin of
 * pwm22 is high.
 */

#include <string.h>

#include <zephyr/devicetree.h>
#include <zephyr/drivers/pwm.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/sys/util.h>
#include <zephyr/zbus/zbus.h>

#include "app/app_channels.h"
#include "app/app_services.h"
#include "app/app_svc.h"
#include "svc/annunciator.h"
#include "svc/signal_svc.h"

LOG_MODULE_REGISTER(signal_svc, CONFIG_LOG_DEFAULT_LEVEL);

#define SIGNAL_BUZZER                                                                              \
    (DT_NODE_EXISTS(DT_ALIAS(buzzer_a)) && DT_NODE_EXISTS(DT_ALIAS(buzzer_b)))
#define SIGNAL_RGB                                                                                 \
    (DT_NODE_EXISTS(DT_ALIAS(rgb_red)) && DT_NODE_EXISTS(DT_ALIAS(rgb_green)) &&                  \
     DT_NODE_EXISTS(DT_ALIAS(rgb_blue)))

#if (SIGNAL_BUZZER || SIGNAL_RGB) && defined(CONFIG_PWM)

/*
 * Measured with CONFIG_STACK_USAGE on 2026-12-10 (docs/05, Pilhas): the
 * deepest chain is the warning of a refused PWM, z_thread_entry 8 +
 * signal_thread 48 + apply 56 + deferred LOG_WRN 240 B, about 0.35 KB, plus
 * 0.1 KB for the exception frame with the FPU: 1792 B leave 1.3 KB.
 */
#define SIGNAL_STACK_SIZE   1792
#define SIGNAL_INBOX_LEN    8

enum signal_kind {
    SIGNAL_MSG_SIGNAL = 0,  /* a signal of chan_notif or chan_signal */
    SIGNAL_MSG_VIEW,        /* the part of a snapshot the annunciator follows */
    SIGNAL_MSG_SOUND,       /* the rider's choice */
    SIGNAL_MSG_SHUTDOWN
};

struct signal_msg {
    uint8_t kind;           /* enum signal_kind */
    uint8_t sig;            /* enum app_signal */
    bool sound;
    ann_view_t view;
};

K_MSGQ_DEFINE(signal_inbox, sizeof(struct signal_msg), SIGNAL_INBOX_LEN, 4);

/* Set by the listener, so a full inbox cannot keep the shutdown from the thread */
static atomic_t stopped;

static void signal_listener(const struct zbus_channel *chan)
{
    struct signal_msg msg;

    (void)memset(&msg, 0, sizeof(msg));
    if (chan == &chan_notif) {
        const struct app_notif *n = zbus_chan_const_msg(chan);

        if (n->sig == (uint8_t)APP_SIG_NONE) {
            return;
        }
        msg.kind = (uint8_t)SIGNAL_MSG_SIGNAL;
        msg.sig = n->sig;
    } else if (chan == &chan_signal) {
        const struct app_signal_msg *s = zbus_chan_const_msg(chan);

        msg.kind = (uint8_t)SIGNAL_MSG_SIGNAL;
        msg.sig = s->sig;
    } else if (chan == &chan_model_state) {
        msg.kind = (uint8_t)SIGNAL_MSG_VIEW;
        ann_view_from_model(zbus_chan_const_msg(chan), &msg.view);
    } else if (chan == &chan_system_state) {
        const struct app_system_state *s = zbus_chan_const_msg(chan);

        if (s->state != (uint8_t)APP_SYS_SHUTDOWN) {
            return;
        }
        (void)atomic_set(&stopped, 1);
        msg.kind = (uint8_t)SIGNAL_MSG_SHUTDOWN;
    } else {
        return;
    }
    app_inbox_put(&signal_inbox, &msg, "signal");
}

ZBUS_LISTENER_DEFINE(signal_lis, signal_listener);
ZBUS_CHAN_ADD_OBS(chan_notif, signal_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_signal, signal_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_model_state, signal_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_system_state, signal_lis, 3);

#if SIGNAL_BUZZER
static const struct pwm_dt_spec buzz_a = PWM_DT_SPEC_GET(DT_ALIAS(buzzer_a));
static const struct pwm_dt_spec buzz_b = PWM_DT_SPEC_GET(DT_ALIAS(buzzer_b));
#endif
#if SIGNAL_RGB
static const struct pwm_dt_spec rgb_pwm[3] = {
    PWM_DT_SPEC_GET(DT_ALIAS(rgb_red)),
    PWM_DT_SPEC_GET(DT_ALIAS(rgb_green)),
    PWM_DT_SPEC_GET(DT_ALIAS(rgb_blue)),
};
#endif

static annunciator_t ann;
static ann_out_t shown;
static bool buzz_ready;
static bool rgb_ready;
static bool failed;

/** Both sides low, then each side at half the period, in antiphase */
static int buzz(uint16_t hz)
{
#if SIGNAL_BUZZER
    /* silent first: this also frees the period of pwm21 to change */
    int err = pwm_set(buzz_a.dev, buzz_a.channel, buzz_a.period, 0U, PWM_POLARITY_NORMAL);

    if (err == 0) {
        err = pwm_set(buzz_b.dev, buzz_b.channel, buzz_b.period, 0U, PWM_POLARITY_NORMAL);
    }
    if ((err == 0) && (hz != 0U)) {
        uint32_t period = (uint32_t)NSEC_PER_SEC / hz;

        err = pwm_set(buzz_a.dev, buzz_a.channel, period, period / 2U, buzz_a.flags);
        if (err == 0) {
            err = pwm_set(buzz_b.dev, buzz_b.channel, period, period / 2U, buzz_b.flags);
        }
    }
    return err;
#else
    ARG_UNUSED(hz);
    return 0;
#endif
}

static int light(uint8_t colour, uint8_t level)
{
#if SIGNAL_RGB
    const struct pwm_dt_spec *spec = &rgb_pwm[colour];

    return pwm_set_pulse_dt(spec, (uint32_t)(((uint64_t)spec->period * level) / ANN_LED_FULL));
#else
    ARG_UNUSED(colour);
    ARG_UNUSED(level);
    return 0;
#endif
}

/** Write only what changed; log the first failure and the recovery */
static void apply(const ann_out_t *out, bool force)
{
    int err = 0;

    if (buzz_ready && (force || (out->hz != shown.hz))) {
        err = buzz(out->hz);
    }
    for (uint8_t i = 0U; rgb_ready && (i < 3U); i++) {
        if (force || (out->rgb[i] != shown.rgb[i])) {
            int e = light(i, out->rgb[i]);

            if (e != 0) {
                err = e;
            }
        }
    }
    if ((err != 0) && !failed) {
        LOG_WRN("PWM refused a signal: %d", err);
    } else if ((err == 0) && failed) {
        LOG_INF("PWM back");
    } else {
        /* nothing new to say */
    }
    failed = (err != 0);
    shown = *out;
}

static void handle(const struct signal_msg *msg, uint32_t now)
{
    switch (msg->kind) {
    case SIGNAL_MSG_SIGNAL:
        ann_signal(&ann, msg->sig, now);
        break;
    case SIGNAL_MSG_VIEW:
        ann_view(&ann, &msg->view, now);
        break;
    case SIGNAL_MSG_SOUND:
        ann_sound(&ann, msg->sound);
        break;
    case SIGNAL_MSG_SHUTDOWN:
        ann_off(&ann);
        break;
    default:
        break;
    }
}

static void signal_thread(void *p1, void *p2, void *p3)
{
    ARG_UNUSED(p1);
    ARG_UNUSED(p2);
    ARG_UNUSED(p3);

    struct signal_msg msg;
    ann_out_t out;
    int wdt = app_wdt_add("signal");

#if SIGNAL_BUZZER
    buzz_ready = pwm_is_ready_dt(&buzz_a) && pwm_is_ready_dt(&buzz_b);
#endif
#if SIGNAL_RGB
    rgb_ready = pwm_is_ready_dt(&rgb_pwm[0]) && pwm_is_ready_dt(&rgb_pwm[1]) &&
                pwm_is_ready_dt(&rgb_pwm[2]);
#endif
    if (!buzz_ready && !rgb_ready) {
        LOG_ERR("no PWM ready: no buzzer and no RGB LED");
    }

    ann_init(&ann);
    (void)memset(&out, 0, sizeof(out));
    apply(&out, true);      /* both buzzer pins low, the LED dark */
    ann_boot(&ann, k_uptime_get_32());

    for (;;) {
        uint32_t now = k_uptime_get_32();

        if (atomic_get(&stopped) != 0) {
            ann_off(&ann);
        }
        ann_tick(&ann, now, &out);
        apply(&out, false);
        if (app_inbox_get(&signal_inbox, &msg, wdt, ann_wait_ms(&ann, now)) == 0) {
            handle(&msg, k_uptime_get_32());
        }
    }
}

K_THREAD_DEFINE(signal_tid, SIGNAL_STACK_SIZE, signal_thread, NULL, NULL, NULL, APP_PRIO_SIGNAL,
                0, SYS_FOREVER_MS);

void signal_svc_start(void)
{
    k_thread_name_set(signal_tid, "signal");
    k_thread_start(signal_tid);
}

void signal_svc_sound(bool on)
{
    struct signal_msg msg;

    (void)memset(&msg, 0, sizeof(msg));
    msg.kind = (uint8_t)SIGNAL_MSG_SOUND;
    msg.sound = on;
    app_inbox_put(&signal_inbox, &msg, "signal");
}

#else /* no buzzer and no RGB LED on this board */

void signal_svc_start(void)
{
}

void signal_svc_sound(bool on)
{
    ARG_UNUSED(on);
}

#endif
