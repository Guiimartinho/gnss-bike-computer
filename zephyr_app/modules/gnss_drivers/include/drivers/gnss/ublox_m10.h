/**
 * @file ublox_m10.h
 * @brief What the u-blox M10 driver offers beyond the Zephyr GNSS API
 *
 * The receiver of the new board is a u-blox MAX-M10N-10B on a UART
 * (docs/14-hardware-placa-nova.md, GNSS). The Zephyr GNSS API gives the fix,
 * the satellites, the fix rate and the dynamic model; the power states of the
 * GNSS service (docs/16-arquitetura-firmware.md, GNSS) need what is here.
 */

#ifndef DRIVERS_GNSS_UBLOX_M10_H
#define DRIVERS_GNSS_UBLOX_M10_H

#include <stdint.h>

#include <zephyr/device.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Power mode of the receiver, CFG-PM-OPERATEMODE */
enum ublox_m10_power_mode {
    UBLOX_M10_POWER_FULL = 0,   /**< full power: acquisition and tracking */
    UBLOX_M10_POWER_LEAP = 2    /**< low energy accurate positioning */
};

/** Restart of the receiver, UBX-CFG-RST */
enum ublox_m10_restart {
    UBLOX_M10_RESTART_HOT = 0,  /**< keeps everything */
    UBLOX_M10_RESTART_WARM,     /**< drops the ephemerides */
    UBLOX_M10_RESTART_COLD      /**< drops everything, as PMTK_COLD in the legacy */
};

/**
 * Apply the whole configuration of the devicetree: protocols of the UART,
 * NMEA off, UBX-NAV-PVT (and UBX-NAV-SAT) on, rate, dynamic model, time pulse
 * and power mode. The values go to the RAM and BBR layers.
 *
 * Idempotent: the GNSS service calls it at start-up and after every wake-up,
 * because the software standby clears the RAM of the receiver.
 *
 * @retval 0 on success
 * @retval -EIO if the receiver did not acknowledge a message
 */
int ublox_m10_configure(const struct device *dev);

/** Change the power mode (LEAP or full power) */
int ublox_m10_set_power_mode(const struct device *dev, enum ublox_m10_power_mode mode);

/** Power mode the driver last applied */
enum ublox_m10_power_mode ublox_m10_get_power_mode(const struct device *dev);

/**
 * psmState of the last UBX-NAV-PVT: 0 power save off, 2 acquisition,
 * 3 tracking, 4 power optimized tracking, 5 inactive (interface description
 * 3.15.11). Without a message yet, 0.
 */
uint8_t ublox_m10_psm_state(const struct device *dev);

/**
 * Put the receiver in software standby (UBX-RXM-PMREQ with backup and force),
 * waking on the UART RX line. The rail stays up: vcc-supply is only turned on
 * at start, and on the project board it is the rail of the MCU. The MAX-F10S
 * draws 46 uA on V_IO like this.
 *
 * The receiver stops answering: ublox_m10_wake() brings it back.
 */
int ublox_m10_standby(const struct device *dev);

/**
 * @brief Whether AssistNow Autonomous is working (UBX-NAV-AOPSTATUS)
 *
 * The host should power the receiver off only when the subsystem shows a
 * steady idle: a standby in the middle of a calculation loses it (MAX-F10S
 * integration manual UBXDOC-963802114-12892, 3.12.4.2).
 *
 * @param busy set when the subsystem generates data or orbits
 * @retval 0 the receiver answered
 * @retval -ENOTSUP AssistNow Autonomous is off on this receiver
 * @retval -EAGAIN the receiver is in standby
 * @retval other the receiver did not answer
 */
int ublox_m10_aop_busy(const struct device *dev, bool *busy);

/**
 * @brief Give the receiver a position to start from (UBX-MGA-INI-POS_LLH)
 *
 * The host aiding of the legacy, which sent the phone's position to its
 * receiver (`legacy/source/sensors/GPSMGMT.cpp:441-479`). A position helps
 * the receiver find its satellites when it wakes far from its last fix
 * (MAX-F10S integration manual UBXDOC-963802114-12892, 3.12.3.2). The
 * receiver answers with UBX-MGA-ACK-DATA0, which ublox_m10_configure()
 * turns on.
 *
 * @param alt_cm WGS84 altitude
 * @param acc_cm accuracy, standard deviation: a position off by more makes
 * the receiver do worse than without it
 * @retval 0 the receiver took the position
 * @retval -ENOTSUP this receiver gets no aiding from the driver
 * @retval -EINVAL the position is not on the Earth
 * @retval -EAGAIN the receiver is in standby
 * @retval -EIO the receiver did not use it, or answered something else
 * @retval other the receiver did not answer
 */
int ublox_m10_aid_position(const struct device *dev, int32_t lat_e7, int32_t lon_e7,
                           int32_t alt_cm, uint32_t acc_cm);

/**
 * Wake the receiver from the software standby: sends two bytes whose start
 * bits are the wake-up edge on its RX, and waits for it to boot. The caller
 * configures it again.
 *
 * @retval -EIO, or the error of the pipe, when nothing went out: the receiver
 *         is still asleep, and another call tries again.
 */
int ublox_m10_wake(const struct device *dev);

/** true between ublox_m10_standby() and ublox_m10_wake() */
bool ublox_m10_is_standby(const struct device *dev);

/** Restart the receiver (UBX-CFG-RST); the receiver does not acknowledge it */
int ublox_m10_restart(const struct device *dev, enum ublox_m10_restart kind);

/**
 * Pull RESET_N for the 1 ms the receiver asks for (integration manual 4.2)
 * and wait for it to boot. This clears the backup memory, so the next fix
 * comes from a cold start: only for a receiver that stopped answering.
 *
 * @retval -ENOTSUP when the node has no reset-gpios
 */
int ublox_m10_hw_reset(const struct device *dev);

#ifdef __cplusplus
}
#endif

#endif /* DRIVERS_GNSS_UBLOX_M10_H */
