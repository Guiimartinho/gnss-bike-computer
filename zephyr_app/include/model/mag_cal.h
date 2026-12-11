/**
 * @file mag_cal.h
 * @brief The field of the device itself, measured by turning it around
 *
 * Iron near the magnetometer (the battery, the screws, the buzzer) adds a
 * field that turns with the device and pulls the heading toward it: the
 * hard-iron offset. The legacy measures it the plain way
 * (`legacy/source/sensors/fxos.cpp:245-341`): while the rider turns the
 * device in every direction, it keeps the smallest and the largest reading
 * of each axis, and the middle of the two is the offset. The run ends at
 * the 61st reading (`FXOS_MEAS_CAL_LIM_IDX`, 60, `parameters.h:31`, and the
 * test `> 60`, `fxos.cpp:279`); it passes when every axis swept more than
 * 100 counts of 0.1 µT, 10 µT (`fxos.cpp:280`), and the offsets are then
 * stored in the settings (`fxos.cpp:293-300`).
 *
 * Differences from the legacy, each on purpose:
 *
 * | Legacy | Here | Why |
 * |---|---|---|
 * | the smallest and the largest start at 0 when the run starts at boot (`fxos.cpp:105-115`) | they start at the last reading, or at the first one | from 0, an axis that stays positive gets half its own field as offset, and its sweep can pass with no turn at all |
 * | runs by itself at boot when nothing is stored (`fxos.cpp:694-700`) | only when asked: the menu or `$DWN,18` | a device left on the table fails, or, starting from 0, may pass and store a wrong offset |
 * | the offsets move during the run, and a run that fails leaves them moved (`fxos.cpp:273-275`, `307-321`) | the heading keeps the offsets in force until a run passes | a run that fails changes nothing |
 * | subtracts X and Y only (`fxos.cpp:776-778`) | subtracts all three | the heading here is tilt-compensated and uses Z (`model/tilt.h`) |
 * | integer division of the counts | rounded to the nearest count | the Zephyr driver gives gauss in floating point |
 *
 * The offsets keep the legacy's unit, counts of 0.1 µT (the FXOS8700
 * count), in the same field of the settings (`mag_cal_t`); one gauss, the
 * unit of the Zephyr sensor API, is 1000 of them. They belong to the
 * sensor's own axes, before the board's mounting map. Soft iron, which
 * changes the scale of the axes, is not measured, as in the legacy.
 *
 * Not tested on the board.
 */

#ifndef MODEL_MAG_CAL_H
#define MODEL_MAG_CAL_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** The run ends at the reading after this many (`FXOS_MEAS_CAL_LIM_IDX`) */
#define MAG_CAL_LIMIT               60U

/** The sweep each axis must pass, in counts of 0.1 µT (`fxos.cpp:280`) */
#define MAG_CAL_MIN_SPAN            100

/** Counts of 0.1 µT in one gauss */
#define MAG_CAL_COUNTS_PER_GAUSS    1000.0f

/** Where a run stands after a reading */
enum mag_cal_state {
    MAG_CAL_IDLE = 0,           /**< no run */
    MAG_CAL_RUNNING,            /**< the reading was taken, the run goes on */
    MAG_CAL_PASSED,             /**< the run ended and every axis swept enough */
    MAG_CAL_FAILED              /**< the run ended and an axis did not */
};

/** One run */
struct mag_cal {
    float min[3];               /**< gauss, sensor axes */
    float max[3];
    uint16_t steps;
    bool running;
    bool seeded;                /**< min and max hold a reading */
};

/**
 * @brief Start a run, or start it again
 *
 * @param last_gauss the last reading before the request, which seeds the
 * smallest and the largest as in the legacy (`fxos.cpp:330-336`), or NULL
 * to seed them with the first reading of the run
 */
void mag_cal_start(struct mag_cal *c, const float *last_gauss);

/**
 * @brief One reading of the run, once a second
 *
 * A reading that is not a finite number is not counted. On
 * `MAG_CAL_PASSED` and `MAG_CAL_FAILED` the run is over, and @p offset
 * and @p span hold its offsets and its sweeps, in counts of 0.1 µT.
 */
enum mag_cal_state mag_cal_step(struct mag_cal *c, const float gauss[3], int16_t offset[3],
                                int16_t span[3]);

/** @brief Gauss to counts of 0.1 µT, rounded, inside an int16 */
int16_t mag_cal_counts(float gauss);

/** @brief A reading less the offsets, in gauss */
void mag_cal_apply(const int16_t offset[3], const float gauss[3], float out[3]);

#ifdef __cplusplus
}
#endif

#endif /* MODEL_MAG_CAL_H */
