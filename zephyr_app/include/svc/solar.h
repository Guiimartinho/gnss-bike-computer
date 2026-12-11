/**
 * @file solar.h
 * @brief Whether the panels charge the cell, from the current of the gauge
 *
 * Plain C, no Zephyr (host test test_solar). The solar harvester of the
 * project board, an ADP5091, has no bus and no line to the MCU: its PGOOD
 * and LLD are left open (hardware_gnssbike/03). It charges the cell through
 * VBAT_SYS, past the sense of the MAX17262, so the only sign of the sun is
 * the average current that enters the cell without VBUS. That current is
 * net, what the panels give minus what the device draws: "solar" here means
 * the panels give more than the device uses, and the power is what is left
 * over for the cell, not what the panels give.
 *
 * The rule (docs/16, Carga):
 *
 * | Reading | Result |
 * |---|---|
 * | no gauge, or VBUS (the hardware blocks the harvester) | off at once |
 * | off, SOLAR_CONFIRM readings in a row at SOLAR_ENTER_UA or more | on |
 * | on, SOLAR_CONFIRM readings in a row below SOLAR_LEAVE_UA | off |
 * | anything else | the state stays, and the count starts over |
 *
 * The gauge counts in steps of 156.25 uA (max17262_regs.h): 1 mA is 6.4
 * steps, about 4 mW into a cell at 3.8 V, well clear of the last step. The
 * gap down to 0.5 mA keeps a surplus at the edge from blinking the sun on
 * the screens, and two readings, 20 s at the 10 s of the power service,
 * keep a passing shadow from doing it.
 */

#ifndef SVC_SOLAR_H
#define SVC_SOLAR_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Average current into the cell that counts for turning on, uA */
#define SOLAR_ENTER_UA          1000
/** Below this the reading counts for turning off, uA */
#define SOLAR_LEAVE_UA          500
/** Readings in a row it takes to change */
#define SOLAR_CONFIRM           2U

typedef struct {
    bool on;                /**< the panels charge the cell */
    uint8_t streak;         /**< readings in a row that ask for the other state */
    uint16_t mw;            /**< power left over for the cell while on, else 0 */
} solar_t;

/** One reading of the gauge, with the USB */
typedef struct {
    bool gauge;             /**< the gauge answered */
    bool vbus;              /**< the USB is in */
    int32_t avg_ua;         /**< average current of the cell, positive into it */
    uint16_t mv;            /**< voltage of the cell */
} solar_reading_t;

void solar_init(solar_t *s);

/** A new reading: whether the panels charge the cell now; also sets s->mw */
bool solar_update(solar_t *s, const solar_reading_t *r);

#ifdef __cplusplus
}
#endif

#endif /* SVC_SOLAR_H */
