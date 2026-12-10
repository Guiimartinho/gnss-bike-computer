/**
 * @file app_services.h
 * @brief Start of each service thread, in the order main() calls them
 *
 * The threads are defined statically and start stopped; main() starts them
 * once the settings and the watchdog are ready.
 */

#ifndef APP_SERVICES_H
#define APP_SERVICES_H

/** Model modules (attitude, segments, route, zones), before any thread starts */
void model_svc_init(void);

void signal_svc_start(void);
void storage_svc_start(void);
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
