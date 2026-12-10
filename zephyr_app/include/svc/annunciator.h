/**
 * @file annunciator.h
 * @brief What the buzzer and the RGB LED tell the rider (docs/16, Sinais)
 *
 * Plain C, no Zephyr (host test test_annunciator). The service in
 * src/svc/signal/signal_svc.c feeds it and drives the PWM with what it asks.
 *
 * The LED keeps the behaviour of the legacy NeoPixel
 * (legacy/source/display/notifications.c), one step every ANN_TICK_MS:
 *
 *  - a pulse that climbs, holds and falls in about 0.7 s, red at boot
 *    (legacy/main.cpp:506-508), green or red when a segment ends ahead or
 *    behind the record (legacy/source/model/BoucleCRS.cpp:140-149; the legacy
 *    macro called SET_NEO_EVENT_BLUE lights green). The end of a segment is a
 *    weak pulse: dropped while another pulse runs;
 *  - while no pulse runs, the blink of the segment pace
 *    (legacy/source/display/SegmentManager.cpp:43-99): red when behind, blue
 *    when ahead, faster near the record, only after 7 s and within 10 % of it.
 *
 * The new board adds, with no legacy behind them: the red flash of the
 * incident alarms, over everything, and a slow blue blink while a sensor is
 * searched for pairing, under everything.
 *
 * The buzzer (the legacy had none) plays a short tune per enum app_signal,
 * with priorities: a tune starts when nothing plays or when it matters at
 * least as much as the one playing; a less important one is dropped. The
 * alarms of the incident loop until the model clears them, over every other
 * sound and whatever the rider chose in the menu: a countdown beep each
 * second while a crash is counted down, a two-note siren while the bike moved
 * or a crash went unanswered.
 */

#ifndef SVC_ANNUNCIATOR_H
#define SVC_ANNUNCIATOR_H

#include <stdbool.h>
#include <stdint.h>

#include "app/app_events.h"
#include "ui/ui_model.h"

/** One step of the LED: the 50 ms of the legacy peripherals_task (Model.cpp:356-405) */
#define ANN_TICK_MS         50U

/** The notes of the piezo: its resonance (CPT-12123, 81 dB at 4 kHz) and a fifth below */
#define ANN_HZ_HIGH         4000U
#define ANN_HZ_LOW          2667U

/** Largest LED level, and the one of the alarm flash */
#define ANN_LED_FULL        255U

/** What the incident asks for */
typedef enum {
    ANN_ALARM_NONE = 0,
    ANN_ALARM_COUNTDOWN,    /**< a crash is being counted down */
    ANN_ALARM_SIREN         /**< the bike moved, or a crash went unanswered */
} ann_alarm_t;

/** The part of a model snapshot the annunciator follows */
typedef struct {
    uint8_t alarm;          /**< ann_alarm_t */
    bool pairing;           /**< a sensor is being searched for */
    bool pace;              /**< a segment is on: advance_s and cur_s are its own */
    float advance_s;        /**< ahead (+) or behind (-) the record */
    float cur_s;            /**< time on the segment */
} ann_view_t;

/** What the buzzer and the LED show */
typedef struct {
    uint16_t hz;            /**< 0: silent */
    uint8_t rgb[3];         /**< red, green, blue, 0 to ANN_LED_FULL */
} ann_out_t;

/** One note of a tune; a note of 0 Hz is a rest */
typedef struct {
    uint16_t hz;
    uint16_t ms;
} ann_note_t;

typedef struct {
    /* the tune playing */
    const ann_note_t *notes;    /**< NULL: silent */
    uint8_t len;
    uint8_t idx;
    uint8_t prio;
    bool loop;
    uint32_t note_ms;           /**< when the current note started */

    /* the pulse of the legacy (notifications.c: leds_is_on and the rest) */
    bool pulse;
    bool up;
    uint8_t ratio;
    int8_t pause;
    uint8_t hold;
    uint8_t rgb[3];

    /* the blink of the segment pace (neo_sb_seg_params and its counters) */
    bool seg_active;
    uint8_t seg_on;
    uint8_t seg_off;
    uint8_t seg_rgb[3];
    int16_t on_left;            /**< -1: the blink starts over */
    int16_t off_left;

    uint8_t led[3];             /**< colour after the last step */
    uint8_t pair_step;          /**< step of the pairing blink, 0 to 19, on below 2 */
    bool stepping;              /**< the LED takes steps */
    uint32_t step_ms;           /**< when the next step is due */

    ann_view_t view;
    bool muted;
    bool off;                   /**< shut down: nothing more */
} annunciator_t;

/**
 * @brief Start silent and dark, sound on
 */
void ann_init(annunciator_t *a);

/**
 * @brief The red pulse of the boot (legacy main.cpp:506-508)
 */
void ann_boot(annunciator_t *a, uint32_t now_ms);

/**
 * @brief The rider's choice in the menu: sounds on or off
 *
 * Off silences a tune that plays, unless it is an alarm of the incident.
 */
void ann_sound(annunciator_t *a, bool on);

/**
 * @brief A signal of a notification or of chan_signal (enum app_signal)
 */
void ann_signal(annunciator_t *a, uint8_t sig, uint32_t now_ms);

/**
 * @brief A new model snapshot: incident, pairing and segment pace
 */
void ann_view(annunciator_t *a, const ann_view_t *v, uint32_t now_ms);

/**
 * @brief Shut down: silent and dark from now on, whatever comes
 */
void ann_off(annunciator_t *a);

/**
 * @brief Advance to now and say what the buzzer and the LED show
 */
void ann_tick(annunciator_t *a, uint32_t now_ms, ann_out_t *out);

/**
 * @brief Time until something changes, for the wait of the thread
 *
 * @return 0 if a change is due, UINT32_MAX if nothing will change by itself
 */
uint32_t ann_wait_ms(const annunciator_t *a, uint32_t now_ms);

/**
 * @brief The part of a model snapshot the annunciator follows
 *
 * The pace is the one of the first segment on the screen, the one with the
 * best score, as the legacy took the first of its sorted list.
 */
void ann_view_from_model(const ui_model_t *m, ann_view_t *v);

#endif /* SVC_ANNUNCIATOR_H */
