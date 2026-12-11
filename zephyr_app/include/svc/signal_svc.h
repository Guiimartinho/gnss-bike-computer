/**
 * @file signal_svc.h
 * @brief Service of the buzzer and the RGB LED (docs/16, Sinais)
 *
 * The thread starts with signal_svc_start() (app/app_services.h). On a board
 * without the aliases buzzer-a, buzzer-b, rgb-red, rgb-green and rgb-blue
 * (the nRF54LM20 DK) the service is not built, and its calls do nothing.
 */

#ifndef SVC_SIGNAL_SVC_H
#define SVC_SIGNAL_SVC_H

#include <stdbool.h>

/**
 * @brief The rider's choice of the menu Tela, luz e som
 *
 * @param on Sounds on; off leaves the lights and the alarms of the incident
 */
void signal_svc_sound(bool on);

#endif /* SVC_SIGNAL_SVC_H */
