/**
 * @file power_key.h
 * @brief The power key held down: shut down from any screen (docs/16, Botão de ligar)
 *
 * Plain C, no Zephyr (host test test_power_key). On the project board the
 * centre key also reaches the SHPHLD of the nPM1300 (hardware_gnssbike/03,
 * Interface), which reports each press and release as an event; the power
 * service reads the pin after each one and passes it here. The interface
 * keeps its own reading of the key by GPIO for the short and the 1 s long
 * press; this one only answers how long the key has been down.
 *
 * | Case | Result |
 * |---|---|
 * | the key that turned the device on, still down at boot | never counts |
 * | a press, held POWER_KEY_OFF_MS | due once: the service asks for the shutdown |
 * | released before that | nothing |
 * | another press | counts from its own start |
 *
 * POWER_KEY_OFF_MS sits above the 1 s long press of the interface, so its
 * own actions come first and the hold is deliberate, and below the 10 s
 * after which the nPM1300 power-cycles by itself (tRESETBUT, datasheet
 * 7.4.1), so the orderly shutdown (5 s at most) ends before that.
 */

#ifndef SVC_POWER_KEY_H
#define SVC_POWER_KEY_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Hold that shuts the device down */
#define POWER_KEY_OFF_MS        3000U

typedef struct {
    bool down;              /**< the pin is low now */
    bool armed;             /**< a press seen since boot, still counting */
    uint32_t since_ms;      /**< when that press began */
} power_key_t;

/** At boot, the pin as it is: a key already down is the one that turned the device on */
void power_key_init(power_key_t *k, bool down);

/** A new reading of the pin, after a press or a release */
void power_key_set(power_key_t *k, bool down, uint32_t now_ms);

/** Whether the hold has just reached POWER_KEY_OFF_MS: true once per press */
bool power_key_due(power_key_t *k, uint32_t now_ms);

/** Time until it is due, for the wait of the thread; UINT32_MAX when nothing counts */
uint32_t power_key_wait_ms(const power_key_t *k, uint32_t now_ms);

#ifdef __cplusplus
}
#endif

#endif /* SVC_POWER_KEY_H */
