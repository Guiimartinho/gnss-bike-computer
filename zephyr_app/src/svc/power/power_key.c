/**
 * @file power_key.c
 * @brief The power key held down (power_key.h, docs/16 Botão de ligar)
 */

#include "svc/power_key.h"

void power_key_init(power_key_t *k, bool down)
{
    k->down = down;
    k->armed = false;
    k->since_ms = 0U;
}

void power_key_set(power_key_t *k, bool down, uint32_t now_ms)
{
    if (down && !k->down) {
        k->armed = true;
        k->since_ms = now_ms;
    } else if (!down) {
        k->armed = false;
    } else {
        /* still down: a second press event keeps the time of the first */
    }
    k->down = down;
}

bool power_key_due(power_key_t *k, uint32_t now_ms)
{
    if (k->armed && ((now_ms - k->since_ms) >= POWER_KEY_OFF_MS)) {
        k->armed = false;
        return true;
    }
    return false;
}

uint32_t power_key_wait_ms(const power_key_t *k, uint32_t now_ms)
{
    uint32_t held;

    if (!k->armed) {
        return UINT32_MAX;
    }
    held = now_ms - k->since_ms;
    return (held >= POWER_KEY_OFF_MS) ? 0U : (POWER_KEY_OFF_MS - held);
}

bool power_key_stays_off(bool charging_off, bool vbus, bool key_down)
{
    /* the cable woke it: with the cable still in or the key down, someone wants it on */
    return charging_off && !vbus && !key_down;
}
