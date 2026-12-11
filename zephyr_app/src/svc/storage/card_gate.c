/**
 * @file card_gate.c
 * @brief When the storage lets the card go (card_gate.h)
 */
#include "svc/card_gate.h"

void card_gate_init(struct card_gate *g)
{
    g->state = CARD_GATE_IN;
    g->since_ms = 0U;
}

uint8_t card_gate_leave(struct card_gate *g, bool fit_open, uint32_t now_ms)
{
    if (g->state != CARD_GATE_IN) {
        return 0U;      /* already going: a second order changes nothing */
    }
    if (fit_open) {
        g->state = CARD_GATE_CLOSING;
        g->since_ms = now_ms;
        return 0U;
    }
    g->state = CARD_GATE_OUT;
    return CARD_GATE_RELEASE;
}

uint8_t card_gate_ride_closed(struct card_gate *g)
{
    if (g->state != CARD_GATE_CLOSING) {
        return 0U;
    }
    g->state = CARD_GATE_OUT;
    return CARD_GATE_RELEASE;
}

uint8_t card_gate_tick(struct card_gate *g, uint32_t now_ms)
{
    if ((g->state != CARD_GATE_CLOSING) || ((now_ms - g->since_ms) < CARD_GATE_WAIT_MS)) {
        return 0U;
    }
    g->state = CARD_GATE_OUT;
    return CARD_GATE_CLOSE_FIT | CARD_GATE_RELEASE;
}

uint8_t card_gate_back(struct card_gate *g)
{
    enum card_gate_state was = g->state;

    g->state = CARD_GATE_IN;
    /* still CLOSING: the card never left, and the FIT closes as it comes */
    return (was == CARD_GATE_OUT) ? CARD_GATE_MOUNT : 0U;
}

enum card_gate_state card_gate_state(const struct card_gate *g)
{
    return g->state;
}
