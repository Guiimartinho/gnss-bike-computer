/**
 * @file usb_svc.c
 * @brief USB service: the serial of the commands and the disk on the PC
 *
 * Two things ride on the USB, as in the legacy: a serial port that takes
 * the command sentences (`$LOC`, `$QRY`, ...) and hands the same answers as
 * the radio, and the mass storage that gives the card to the PC
 * (`docs/09-armazenamento-usb.md`).
 *
 * The PC and the firmware never hold the card at the same time. While the
 * device is riding, the file system belongs to the firmware and the PC only
 * gets the serial; the mass storage comes up when the rider asks for it in
 * the menu or a `$DWN,16` arrives, and by then the storage service has
 * already unmounted. Leaving it takes the cable out (`svc/power/sys_fsm.c`);
 * the legacy took a reset.
 */

#include <zephyr/device.h>
#include <zephyr/drivers/uart.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/ring_buffer.h>
/*
 * usbd_msg.h, which usbd.h pulls in, has a static inline that compares an
 * enum with zero (`type >= 0`, NCS v3.3.0, line 107); with the -Wextra of
 * this firmware that is a warning of the SDK, not of the port, and the SDK
 * is not ours to change.
 */
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wtype-limits"
#include <zephyr/usb/usbd.h>
#pragma GCC diagnostic pop
#include <zephyr/usb/class/usbd_msc.h>
#include <zephyr/zbus/zbus.h>

#include "app/app_channels.h"
#include "app/app_cmd.h"
#include "app/app_svc.h"
#include "model/cmd_parser.h"

LOG_MODULE_REGISTER(usb_svc, CONFIG_LOG_DEFAULT_LEVEL);

/*
 * The deepest chain is a $QRY listing the card from here: app_cmd_handle()
 * walks the root through FatFs down to the SPI of the flash, about 1.2 KB
 * measured on 2026-12-10 (docs/05). 2048 B left 0.8 KB, under the 1 KB of
 * the project; the parser and the zbus are shallower.
 */
#define USB_STACK_SIZE      2560
#define USB_INBOX_LEN       8

/*
 * Identifiers of the device. 0x1209 is the vendor of open hardware
 * (pid.codes) and 0x0001 the number they keep for tests: a product number
 * of our own has to be asked for there before any of this is sold.
 */
#define USB_VID             0x1209
#define USB_PID             0x0001

struct usb_msg {
    const struct zbus_channel *chan;
    union {
        struct app_system_state sys;
        struct app_power_status power;
        bool card_out;          /**< chan_storage_info: the storage let the card go */
    } u;
};

K_MSGQ_DEFINE(usb_inbox, sizeof(struct usb_msg), USB_INBOX_LEN, 4);

static void usb_listener(const struct zbus_channel *chan)
{
    struct usb_msg msg = {.chan = chan};

    if (chan == &chan_storage_info) {
        /* the lists of the card are not ours: only whether it is out */
        const struct app_storage_info *info = zbus_chan_const_msg(chan);

        msg.u.card_out = !info->mounted;
    } else if (zbus_chan_msg_size(chan) > sizeof(msg.u)) {
        return;
    } else {
        (void)memcpy(&msg.u, zbus_chan_const_msg(chan), zbus_chan_msg_size(chan));
    }
    app_inbox_put(&usb_inbox, &msg, "usb");
}

ZBUS_LISTENER_DEFINE(usb_lis, usb_listener);
ZBUS_CHAN_ADD_OBS(chan_system_state, usb_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_power_status, usb_lis, 3);
ZBUS_CHAN_ADD_OBS(chan_storage_info, usb_lis, 3);

USBD_DEVICE_DEFINE(gnss_usbd, DEVICE_DT_GET(DT_NODELABEL(usbhs)), USB_VID, USB_PID);

USBD_DESC_LANG_DEFINE(usb_lang);
USBD_DESC_MANUFACTURER_DEFINE(usb_mfr, "gnss-bike-computer");
USBD_DESC_PRODUCT_DEFINE(usb_product, "GNSS Bike Computer");
USBD_DESC_SERIAL_NUMBER_DEFINE(usb_sn);

USBD_DESC_CONFIG_DEFINE(usb_fs_desc, "Serial and disk");
USBD_DESC_CONFIG_DEFINE(usb_hs_desc, "Serial and disk");
USBD_CONFIGURATION_DEFINE(usb_fs_config, USB_SCD_SELF_POWERED, 250, &usb_fs_desc);
USBD_CONFIGURATION_DEFINE(usb_hs_config, USB_SCD_SELF_POWERED, 250, &usb_hs_desc);

/** The storage of the rider, as the PC sees it */
USBD_DEFINE_MSC_LUN(sd, "SD", "GNSS", "Rides", "1.00");

static const struct device *const cdc_dev = DEVICE_DT_GET(DT_NODELABEL(cdc_acm_uart0));

/* one sentence of the legacy is at most 150 bytes; this holds two */
RING_BUF_DECLARE(cdc_rx, 320);

static struct cmd_parser usb_parser;
static bool usb_ready;          /**< the stack took a description of the device */
static bool usb_msc_described;  /**< the disk is in that description */
static bool usb_running;
static bool msc_on;
static bool want_msc;           /**< the system is in MSC */
static bool card_out;           /**< the storage unmounted the card */
static atomic_t cdc_wake;       /**< a wake of the serial is in the inbox */

/* ---- the serial of the commands ------------------------------------------ */

/**
 * The interrupt only moves the bytes out of the controller and wakes the
 * thread, as every other interrupt of this firmware does: reading the
 * sentences and publishing what they ask for happens in the thread below.
 * Until 2026-12-11 it did not wake it, and a command waited for the tick
 * of the inbox, up to a second, with the ring filling meanwhile.
 *
 * One wake at a time: the thread clears the mark before it reads the ring,
 * so bytes that come in while it reads wake it again.
 */
static void cdc_irq(const struct device *dev, void *user_data)
{
    uint8_t buf[32];
    bool got = false;

    ARG_UNUSED(user_data);

    if (!uart_irq_update(dev)) {
        return;
    }

    while (uart_irq_rx_ready(dev)) {
        int n = uart_fifo_read(dev, buf, sizeof(buf));

        if (n <= 0) {
            break;
        }
        (void)ring_buf_put(&cdc_rx, buf, (uint32_t)n);
        got = true;
    }

    if (got && atomic_cas(&cdc_wake, 0, 1)) {
        struct usb_msg wake = {.chan = NULL};

        if (k_msgq_put(&usb_inbox, &wake, K_NO_WAIT) != 0) {
            /* the inbox is full: the thread is awake for it and reads the ring too */
            atomic_clear(&cdc_wake);
        }
    }
}

/** Read what the interrupt left, in the thread */
static void cdc_process(void)
{
    uint8_t buf[32];
    uint32_t n;

    while ((n = ring_buf_get(&cdc_rx, buf, sizeof(buf))) > 0U) {
        for (uint32_t i = 0U; i < n; i++) {
            if (cmd_parser_feed(&usb_parser, (char)buf[i]) != CMD_NONE) {
                app_cmd_handle(cmd_parser_data(&usb_parser));
            }
        }
    }
}

/* ---- the device ---------------------------------------------------------- */

/**
 * @brief Describe the device to the stack, with or without the disk
 *
 * The stack takes classes only before usbd_init(): after it,
 * usbd_register_class() refuses with -EBUSY (NCS v3.3.0,
 * `subsys/usb/device_next/usbd_class.c:311`). Until 2026-12-11 the device
 * was initialised with no class and the classes were registered later, so
 * the PC saw a device with no interface at all: no serial, no disk.
 *
 * To change the classes, the stack goes down with usbd_shutdown(), which
 * removes the classes and every descriptor but keeps the configurations,
 * and the whole description is given again: the configurations are
 * re-inserted, as the stack allows (`usbd_config.c`, with a warning in the
 * log), and their text descriptors with them. The shutdown turns the
 * regulator of the USB off and usbd_init() turns it back on (the quirks of
 * the nRF USBHS, `udc_dwc2_vendor_quirks.h`), both here in the same call.
 */
static int usb_describe(bool with_msc)
{
    const char *blocked[] = {with_msc ? NULL : "msc_0", NULL};
    int err;

    if (usb_ready) {
        (void)usbd_shutdown(&gnss_usbd);
        usb_ready = false;
    }

    err = usbd_add_descriptor(&gnss_usbd, &usb_lang);
    if (err == 0) {
        err = usbd_add_descriptor(&gnss_usbd, &usb_mfr);
    }
    if (err == 0) {
        err = usbd_add_descriptor(&gnss_usbd, &usb_product);
    }
    if (err == 0) {
        err = usbd_add_descriptor(&gnss_usbd, &usb_sn);
    }
    if (err == 0) {
        err = usbd_add_configuration(&gnss_usbd, USBD_SPEED_FS, &usb_fs_config);
    }
    if (err == 0) {
        err = usbd_add_configuration(&gnss_usbd, USBD_SPEED_HS, &usb_hs_config);
    }
    if (err == 0) {
        err = usbd_register_all_classes(&gnss_usbd, USBD_SPEED_FS, 1U, blocked);
    }
    if (err == 0) {
        err = usbd_register_all_classes(&gnss_usbd, USBD_SPEED_HS, 1U, blocked);
    }
    if (err != 0) {
        LOG_ERR("cannot describe the device: %d", err);
        return err;
    }

    /* a serial port and a disk are two interfaces of one device */
    usbd_device_set_code_triple(&gnss_usbd, USBD_SPEED_FS, USB_BCC_MISCELLANEOUS, 0x02, 0x01);
    usbd_device_set_code_triple(&gnss_usbd, USBD_SPEED_HS, USB_BCC_MISCELLANEOUS, 0x02, 0x01);

    err = usbd_init(&gnss_usbd);
    if (err != 0) {
        LOG_ERR("cannot start the USB: %d", err);
        return err;
    }

    usb_ready = true;
    usb_msc_described = with_msc;

    return 0;
}

/** Go on the bus with the classes the mode asks for */
static void usb_go(bool with_msc)
{
    if (!usb_ready) {
        return;     /* the description failed at the boot: the log said why */
    }
    if (usb_running) {
        if (msc_on == with_msc) {
            return;
        }
        (void)usbd_disable(&gnss_usbd);
        usb_running = false;
    }
    if ((usb_msc_described != with_msc) && (usb_describe(with_msc) != 0)) {
        return;
    }

    int err = usbd_enable(&gnss_usbd);

    if (err != 0) {
        LOG_ERR("cannot go on the bus: %d", err);
        return;
    }

    usb_running = true;
    msc_on = with_msc;
    LOG_INF("USB on, %s", with_msc ? "serial and disk" : "serial only");
}

static void usb_stop(void)
{
    if (!usb_running) {
        return;
    }
    (void)usbd_disable(&gnss_usbd);
    usb_running = false;
    LOG_INF("USB off");
}

/* ---- thread -------------------------------------------------------------- */

static void usb_thread(void *p1, void *p2, void *p3)
{
    struct usb_msg msg;
    bool done = false;

    ARG_UNUSED(p1);
    ARG_UNUSED(p2);
    ARG_UNUSED(p3);

    cmd_parser_init(&usb_parser);

    if (device_is_ready(cdc_dev)) {
        (void)uart_irq_callback_user_data_set(cdc_dev, cdc_irq, NULL);
        uart_irq_rx_enable(cdc_dev);
    } else {
        LOG_ERR("no USB serial");
    }

    /* the serial alone until the system asks for the disk */
    (void)usb_describe(false);

    int wdt = app_wdt_add("usb");

    for (;;) {
        int got = app_inbox_get(&usb_inbox, &msg, wdt, APP_SVC_TICK_MS);

        /* bytes that come in after this wake the thread again */
        atomic_clear(&cdc_wake);
        cdc_process();

        if (got != 0) {
            continue;
        }
        if (done) {
            /*
             * The bus is down for the shutdown: a cable event of the charger
             * must not bring it back, with the disk, while the device goes off.
             */
            continue;
        }

        if (msg.chan == &chan_power_status) {
            /* the bus only exists while the cable is in */
            if (msg.u.power.vbus && !usb_running) {
                usb_go(want_msc && card_out);
            } else if (!msg.u.power.vbus && usb_running) {
                usb_stop();
                msc_on = false;
            } else {
                /* nothing changed */
            }
        } else if (msg.chan == &chan_storage_info) {
            card_out = msg.u.card_out;
            /*
             * The PC gets the disk only once the storage let it go, with the
             * FIT of the ride whole (`svc/card_gate.h`): until 2026-12-10 it
             * went on the bus with the volume still mounted and written to.
             */
            if (want_msc && card_out && !msc_on) {
                usb_go(true);
            }
        } else if (msg.chan == &chan_system_state) {
            if (msg.u.sys.state == APP_SYS_MSC) {
                want_msc = true;
                if (card_out && !msc_on) {
                    usb_go(true);
                }
            } else if (msg.u.sys.state == APP_SYS_ON) {
                /*
                 * Back from MSC only when the cable left (sys_fsm.c): its
                 * own message takes the bus down, and the next cable brings
                 * the serial alone. The storage mounts the card again: the
                 * next MSC waits for its word that the card is out, not for
                 * the one of this time, or the PC would get a volume the
                 * firmware is still mounting.
                 */
                want_msc = false;
                card_out = false;
            } else if ((msg.u.sys.state == APP_SYS_SHUTDOWN) && !done) {
                done = true;
                usb_stop();

                struct app_shutdown_ack ack = {.svc = APP_SVC_USB};

                (void)app_publish(&chan_shutdown_ack, &ack);
            } else {
                /* nothing to do in the other states */
            }
        } else {
            /* the wake of the serial (cdc_irq()), read above */
        }
    }
}

K_THREAD_DEFINE(usb_tid, USB_STACK_SIZE, usb_thread, NULL, NULL, NULL, APP_PRIO_STORAGE, 0,
                SYS_FOREVER_MS);

void usb_svc_start(void)
{
    k_thread_name_set(usb_tid, "usb");
    k_thread_start(usb_tid);
}
