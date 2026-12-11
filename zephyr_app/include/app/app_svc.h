/**
 * @file app_svc.h
 * @brief Threads of the services, their watchdog channels and inboxes
 *
 * docs/16-arquitetura-firmware.md, Threads: one thread per service, each
 * with its own 4 s channel on the task watchdog. A service sleeps on its
 * inbox, a k_msgq that zbus listeners fill with copies of the messages it
 * needs, so no event is lost and no buffer is allocated after boot. The
 * wait has a timeout below the watchdog limit, which also gives each service
 * its periodic work.
 *
 * Priorities: a lower number wins. Stack sizes were measured with
 * CONFIG_STACK_USAGE (see the note next to each in docs/05).
 */

#ifndef APP_SVC_H
#define APP_SVC_H

#include <zephyr/kernel.h>

/* Priorities (docs/16, Threads); the GNSS service joins them with its own thread */
#define APP_PRIO_SENSORS    4
#define APP_PRIO_MODEL      5
#define APP_PRIO_GNSS       6
#define APP_PRIO_RADIO      6
/* above the interface, so the drawing of the LVGL never stretches a beep */
#define APP_PRIO_SIGNAL     6
#define APP_PRIO_UI         7
#define APP_PRIO_STORAGE    8
#define APP_PRIO_POWER      9

/** Task watchdog timeout of every thread: the legacy WDT (4 s) */
#define APP_WDT_TIMEOUT_MS  4000U

/** Longest wait of a service before it feeds its watchdog channel again */
#define APP_SVC_TICK_MS     1000U

/**
 * @brief Give the calling thread its task watchdog channel
 * @param name Thread name, printed when the channel expires
 * @return Channel id, or a negative error code (the thread runs unwatched)
 */
int app_wdt_add(const char *name);

/**
 * @brief Feed a channel from app_wdt_add(); a negative id does nothing
 */
void app_wdt_feed(int channel);

/**
 * @brief Feed the channel of the calling thread, whatever it is
 *
 * For a wait deep in a call chain that does not know the channel of the
 * thread it runs in, such as an answer over NUS waiting for the phone to
 * take the previous ones (`rf/ble_tx.h`). A thread without a channel of
 * its own feeds nothing.
 */
void app_wdt_feed_self(void);

/**
 * @brief Start the task watchdog over the hardware watchdog (alias watchdog0)
 *
 * Call once from main() before the services start.
 */
void app_wdt_init(void);

/**
 * @brief Feed the nRF WDT if it survived a soft reset
 *
 * Only pin, power-on, brownout and watchdog resets stop the nRF52 WDT: after
 * sys_reboot() it keeps counting, and the boot feeds it until the services
 * add their channels.
 */
void app_wdt_feed_if_running(void);

/**
 * @brief Wait for the next message of a service inbox
 *
 * Feeds the watchdog channel before waiting.
 *
 * @param q Inbox
 * @param msg Buffer of the inbox item size
 * @param wdt_channel Watchdog channel of the calling thread
 * @param timeout_ms Longest wait, capped to APP_SVC_TICK_MS
 * @return 0 with a message, -EAGAIN on timeout
 */
int app_inbox_get(struct k_msgq *q, void *msg, int wdt_channel, uint32_t timeout_ms);

/**
 * @brief Put a message in an inbox from a zbus listener
 *
 * Never waits: a full inbox drops the message and counts the drop.
 */
void app_inbox_put(struct k_msgq *q, const void *msg, const char *svc);

/** @brief Start the USB service (serial of the commands and disk) */
void usb_svc_start(void);

/**
 * @brief Keep the device on: something runs that the power-off must not cut
 *
 * The automatic power-off counts 15 minutes from the last motion
 * (`model/power_scheduler.h`). What the rider started and runs without
 * motion calls this while it runs: the bike alarm armed or ringing and the
 * countdown of a crash (the model, once a second), each block of an update
 * or of a file over Bluetooth (`rf/dfu.c`, `rf/file_xfer.c`), a question
 * about the files (`$QRY`). The power thread takes it at its next pass as
 * a ping, so the 15 minutes start again when the calls stop.
 *
 * Any thread may call it: it only sets an atomic mark.
 */
void power_svc_hold(void);

#endif /* APP_SVC_H */
