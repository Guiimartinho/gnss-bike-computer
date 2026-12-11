/**
 * @file app_services.h
 * @brief Start of each service thread, in the order main() calls them
 *
 * The threads are defined statically and start stopped; main() starts them
 * once the settings and the watchdog are ready.
 */

#ifndef APP_SERVICES_H
#define APP_SERVICES_H

#include <stdbool.h>

/** Model modules (attitude, segments, route, zones), before any thread starts */
void model_svc_init(void);

void signal_svc_start(void);
void storage_svc_start(void);

/**
 * @brief Hold the card through a write of more than one call
 *
 * The storage unmounts the card when it goes to the PC and at the shutdown,
 * and Zephyr's fs_unmount() waits for no one: a file written from another
 * thread would lose its end, or be written while the PC has the disk. A
 * thread that writes a file in more than one call takes the card first;
 * the storage says the card is leaving (storage_card_leaving()), waits for
 * it to be given back, and only then unmounts. Taken without waiting,
 * never while the card is out or leaving.
 *
 * @return true when held: give it back with storage_card_give()
 */
bool storage_card_take(void);

/** @brief Give the card back to the storage */
void storage_card_give(void);

/** @brief The card is about to leave: a writer stops at its next block */
bool storage_card_leaving(void);
void power_svc_start(void);
void sensors_svc_start(void);
void gnss_svc_start(void);
void radio_svc_start(void);
void model_svc_start(void);
void ui_svc_start(void);

/** Tell the system machine that every service started (Partida -> Ligado) */
void power_svc_ready(void);

/**
 * First thing at boot: a device that went off with the cable in and woke
 * because the cable went goes back to ship mode (docs/16, CarregandoDesligado)
 */
void power_svc_boot_check(void);

#endif /* APP_SERVICES_H */
