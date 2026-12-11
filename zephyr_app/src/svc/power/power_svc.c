/**
 * @file power_svc.c
 * @brief Energy service: the system machine, the power-off and the battery
 *
 * docs/16-arquitetura-firmware.md (Serviços, Sistema e energia). The thread
 * runs the system machine (sys_fsm.c) on the events of its inbox: commands,
 * shutdown acknowledgements, positions and trainer data for the automatic
 * power-off, the mode in force. When the machine turns the device off, the
 * nPM1300 enters ship mode (alias pmic-regulators); with VBUS present, or on
 * a board without the PMIC, the MCU enters System OFF.
 *
 * Every POWER_GAUGE_PERIOD_MS it reads the fuel gauge of the alias
 * fuel-gauge0 (the MAX17262 of the new board) through the Zephyr fuel gauge
 * API: voltage, average current, charge, temperature and time to empty go
 * to power_status; battery.c turns the charge into the low-battery
 * notification and the critical event of the system machine.
 *
 * With the nPM1300 (aliases pmic and pmic-charger) it also reads the
 * charger: VBUS goes to the system machine (ship mode or System OFF), the
 * USB-C current of the source raises the VBUS limit, and charge.c turns
 * the charger registers into the charge state of the screens. The PMIC
 * events (VBUS in and out, charge done, charger error) arrive from its
 * work item as inbox messages and trigger a new reading. The press and the
 * release of the key on its SHPHLD, the centre key, arrive the same way:
 * held 3 s it shuts the device down from any screen (power_key.c), and the
 * power never goes while it is down, since a low SHPHLD wakes the nPM1300.
 *
 * The solar harvester (alias solar-harvester, an ADP5091 set by its
 * resistors) has no bus: solar.c finds the sun in the gauge, as current into
 * the cell without VBUS, and the node gives where the harvester stops.
 */

#include <string.h>

#include <zephyr/device.h>
#include <zephyr/drivers/fuel_gauge.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/mfd/npm13xx.h>
#include <zephyr/drivers/regulator.h>
#include <zephyr/drivers/retained_mem.h>
#include <zephyr/drivers/sensor.h>
#include <zephyr/drivers/sensor/npm13xx_charger.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/logging/log_ctrl.h>
#include <zephyr/sys/poweroff.h>
#include <zephyr/zbus/zbus.h>

#include "app/app_channels.h"
#include "app/app_svc.h"
#include "model/power_scheduler.h"
#include "svc/battery.h"
#include "svc/charge.h"
#include "svc/power_key.h"
#include "svc/solar.h"
#include "svc/sys_fsm.h"

LOG_MODULE_REGISTER(power_svc, CONFIG_LOG_DEFAULT_LEVEL);

/*
 * The critical battery runs the system machine from the gauge reading into a
 * zbus publication with a log (about 1.1 KB measured with CONFIG_STACK_USAGE);
 * the gauge read over I2C takes about 0.3 KB and the power-off flushes the
 * log with LOG_PANIC (about 0.75 KB). The power key read before the cut
 * (I2C through RTIO, and a log) stays near 0.8 KB with its callers
 * (measured 2026-12-10).
 */
#define POWER_STACK_SIZE        3072
#define POWER_INBOX_LEN         16
/** power_status is published at least this often (docs/16, Eventos) */
#define POWER_STATUS_PERIOD_MS  60000U
/** The fuel gauge is read this often; a change on screen publishes at once */
#define POWER_GAUGE_PERIOD_MS   10000U
/** Tenths of a kelvin at 0 degC, the fuel gauge API unit */
#define POWER_DECI_KELVIN_0C    2732

/** Services that take part in the shutdown: all of them */
#define POWER_ACK_MASK          ((1UL << APP_SVC_COUNT) - 1UL)

#define PMIC_REGULATORS         DT_ALIAS(pmic_regulators)
#define FUEL_GAUGE              DT_ALIAS(fuel_gauge0)

#if DT_NODE_HAS_STATUS_OKAY(FUEL_GAUGE) && defined(CONFIG_FUEL_GAUGE)
static const struct device *const gauge = DEVICE_DT_GET(FUEL_GAUGE);
#else
static const struct device *const gauge = NULL;
#endif

#define PMIC_NODE               DT_ALIAS(pmic)
#define CHARGER_NODE            DT_ALIAS(pmic_charger)

#if DT_NODE_HAS_STATUS_OKAY(PMIC_NODE) && DT_NODE_HAS_STATUS_OKAY(CHARGER_NODE) && \
    defined(CONFIG_MFD_NPM13XX) && defined(CONFIG_NPM13XX_CHARGER)
#define POWER_HAS_PMIC          1
static const struct device *const pmic = DEVICE_DT_GET(PMIC_NODE);
static const struct device *const charger = DEVICE_DT_GET(CHARGER_NODE);
#else
#define POWER_HAS_PMIC          0
#endif

#define SOLAR_NODE              DT_ALIAS(solar_harvester)

#if DT_NODE_HAS_STATUS_OKAY(SOLAR_NODE)
#define POWER_HAS_SOLAR         1
/** Where the harvester stops charging the cell: its resistors, not the MCU */
#define SOLAR_TERM_MV           (DT_PROP(SOLAR_NODE, term_microvolt) / 1000)
#else
#define POWER_HAS_SOLAR         0
#endif

/* nPM1300 datasheet 6.2.14: charger block, NTC comparator status */
#define NPM1300_CHARGER_BASE    0x03U
#define NPM1300_NTCSTATUS       0x32U
/* nPM1300 datasheet 6.1.8.6: VBUSIN block, VBUSINSTATUS.VBUSINPRESENT */
#define NPM1300_VBUSIN_BASE     0x02U
#define NPM1300_VBUSINSTATUS    0x07U
#define NPM1300_VBUS_PRESENT    0x01U
/* nPM1300 datasheet 7.4.2: SHIP block, SHPHLDSTATUS bit 0 high with the key up */
#define NPM1300_SHIP_BASE       0x0BU
#define NPM1300_SHPHLDSTATUS    0x05U
#define NPM1300_SHPHLD_HIGH     0x01U
/** The events of the key on SHPHLD */
#define PMIC_KEY_EVENTS \
    (BIT(NPM13XX_EVENT_SHIPHOLD_PRESS) | BIT(NPM13XX_EVENT_SHIPHOLD_RELEASE))

/** The centre key, armed to wake the MCU from System OFF */
#define POWER_KEY_NODE          DT_ALIAS(power_key)
/** One retained byte that survives System OFF (a GPREGRET) */
#define POWER_FLAGS_NODE        DT_ALIAS(power_flags)

#if DT_NODE_HAS_STATUS_OKAY(POWER_FLAGS_NODE) && defined(CONFIG_RETAINED_MEM)
#define POWER_HAS_FLAGS         1
static const struct device *const flags = DEVICE_DT_GET(POWER_FLAGS_NODE);
#else
#define POWER_HAS_FLAGS         0
#endif
/** In the retained byte: the device went to System OFF with the cable in */
#define POWER_FLAG_CHARGING_OFF 0xC5U
/** Busy wait after the ship mode asked at boot, with the MCU drawing its full current */
#define POWER_SHIP_WAIT_US      100000U
/** How often power_off() looks at the key while it waits for it to come up */
#define POWER_KEY_POLL_MS       20U
/** Longest wait for the key to come up: at 10 s held the nPM1300 power-cycles anyway */
#define POWER_KEY_UP_WAIT_MS    10000U

enum power_msg_kind {
    PM_CMD = 0,
    PM_ACK,
    PM_FIX,
    PM_TRAINER,
    PM_MODE,
    PM_READY,
    PM_PMIC                     /**< arg: the event bits of the nPM1300 */
};

struct power_msg {
    uint8_t kind;               /**< enum power_msg_kind */
    int32_t arg;
};

K_MSGQ_DEFINE(power_inbox, sizeof(struct power_msg), POWER_INBOX_LEN, 4);

static struct sys_fsm fsm;
static struct app_power_status status;
static struct app_power_status published;
static battery_t battery;

/* Only what the machine uses enters the inbox */
static void power_listener(const struct zbus_channel *chan)
{
    struct power_msg msg = {0};

    if (chan == &chan_system_cmd) {
        const struct app_system_cmd *cmd = zbus_chan_const_msg(chan);

        if ((cmd->id != APP_CMD_SHUTDOWN) && (cmd->id != APP_CMD_MSC)) {
            return;
        }
        msg.kind = PM_CMD;
        msg.arg = cmd->id;
    } else if (chan == &chan_shutdown_ack) {
        const struct app_shutdown_ack *ack = zbus_chan_const_msg(chan);

        msg.kind = PM_ACK;
        msg.arg = ack->svc;
    } else if (chan == &chan_gnss_fix) {
        const struct app_gnss_fix *fix = zbus_chan_const_msg(chan);

        /* only a bike that moves keeps the device on (model/power_scheduler.h) */
        if (!fix->fix || !power_scheduler_fix_moves(fix->speed_mms)) {
            return;
        }
        msg.kind = PM_FIX;
        msg.arg = fix->sim ? 1 : 0;
    } else if (chan == &chan_ext_sensor) {
        const struct app_ext_sensor *ext = zbus_chan_const_msg(chan);

        if ((ext->kind != APP_EXT_FEC) ||
            !power_scheduler_trainer_moves(ext->speed_kmh100, ext->cadence_rpm, ext->power_w)) {
            return;
        }
        msg.kind = PM_TRAINER;
    } else if (chan == &chan_mode) {
        const struct app_mode_state *mode = zbus_chan_const_msg(chan);

        msg.kind = PM_MODE;
        msg.arg = mode->mode;
    } else {
        return;
    }
    app_inbox_put(&power_inbox, &msg, "power");
}

ZBUS_LISTENER_DEFINE(power_lis, power_listener);
ZBUS_CHAN_ADD_OBS(chan_system_cmd, power_lis, 2);
ZBUS_CHAN_ADD_OBS(chan_shutdown_ack, power_lis, 2);
ZBUS_CHAN_ADD_OBS(chan_gnss_fix, power_lis, 2);
ZBUS_CHAN_ADD_OBS(chan_ext_sensor, power_lis, 2);
ZBUS_CHAN_ADD_OBS(chan_mode, power_lis, 2);

static void publish_state(enum app_sys_state state, void *user)
{
    struct app_system_state s = {.state = (uint8_t)state};

    ARG_UNUSED(user);
    LOG_INF("system state %u", (unsigned int)state);
    (void)app_publish(&chan_system_state, &s);
}

/** Set by power_svc_hold() from any thread, taken by the loop of the power thread */
static atomic_t hold_mark;

void power_svc_hold(void)
{
    atomic_set(&hold_mark, 1);
}

/** The power key on SHPHLD (power_key.c) */
static power_key_t key;
/** Watchdog channel of the thread, fed while power_off() waits for the key */
static int power_wdt = -1;

#if DT_NODE_HAS_STATUS_OKAY(POWER_KEY_NODE)
static const struct gpio_dt_spec wake_key = GPIO_DT_SPEC_GET(POWER_KEY_NODE, gpios);

/** Whether the key that wakes the MCU from System OFF is down now */
static bool wake_key_down(void)
{
    return gpio_is_ready_dt(&wake_key) && (gpio_pin_get_dt(&wake_key) > 0);
}
#else
static bool wake_key_down(void)
{
    return false;
}
#endif

#if POWER_HAS_PMIC
/** Whether the key on SHPHLD is down now; a failed read counts as up */
static bool key_down(void)
{
    uint8_t st = NPM1300_SHPHLD_HIGH;

    if (!device_is_ready(pmic) ||
        (mfd_npm13xx_reg_read(pmic, NPM1300_SHIP_BASE, NPM1300_SHPHLDSTATUS, &st) != 0)) {
        return false;
    }
    return (st & NPM1300_SHPHLD_HIGH) == 0U;
}

/** The cable now, from the nPM1300; without an answer, the value given */
static bool vbus_now(bool unknown)
{
    uint8_t st;

    if (!device_is_ready(pmic) ||
        (mfd_npm13xx_reg_read(pmic, NPM1300_VBUSIN_BASE, NPM1300_VBUSINSTATUS, &st) != 0)) {
        return unknown;
    }
    return (st & NPM1300_VBUS_PRESENT) != 0U;
}
#else
/* no nPM1300: no key on SHPHLD and no cable to read */
static bool key_down(void)
{
    return false;
}

static bool vbus_now(bool unknown)
{
    return unknown;
}
#endif

/**
 * Ship mode: everything down but the backup rails; returns only if the
 * power stays (refused, or a DK whose nPM1300 does not feed the MCU). No
 * LOG_PANIC here: the boot check goes on running when it returns.
 */
static int ship_mode(void)
{
#if DT_NODE_HAS_STATUS(PMIC_REGULATORS, okay)
    const struct device *regs = DEVICE_DT_GET(PMIC_REGULATORS);

    if (device_is_ready(regs)) {
        return regulator_parent_ship_mode(regs);
    }
#endif
    return -ENODEV;
}

/**
 * A low SHPHLD brings the nPM1300 out of ship mode after 96 ms (datasheet
 * 7.4.1, tshipToActive, the reset value the driver keeps), and a pin with
 * its SENSE armed at the active level wakes the MCU from System OFF at
 * once: entered with either key down, the device would come back at once.
 * On the board they are the same key, the centre one; on the DK the key
 * that wakes is a button of the DK and the SHPHLD one is on the nPM1300 EK,
 * and until 2026-12-11 only the second was waited for. Wait for both to
 * come up, feeding the watchdog, no longer than the nPM1300 takes to
 * power-cycle by itself on a held key (tRESETBUT, long-press reset on by
 * default).
 */
static void wait_key_up(void)
{
    uint32_t start = k_uptime_get_32();
    bool told = false;

    while ((k_uptime_get_32() - start) < POWER_KEY_UP_WAIT_MS) {
        /* either view of the key: its SHPHLD, or the pin that wakes the MCU */
        bool down = key_down();

        down = down || wake_key_down();
        if (!down) {
            return;
        }
        if (!told) {
            LOG_INF("waiting for the power key to come up");
            told = true;
        }
        app_wdt_feed(power_wdt);
        k_msleep(POWER_KEY_POLL_MS);
    }
}

#if DT_NODE_HAS_STATUS_OKAY(POWER_KEY_NODE)
/**
 * In System OFF only a pin with SENSE wakes the MCU (nRF54LM20A datasheet
 * 5.2), and the edge interrupt of gpio-keys runs on GPIOTE, which is off
 * there. A level interrupt arms the SENSE of the key, which wait_key_up()
 * has left up, as the pin must be before the SENSE is set.
 */
static void arm_key_wake(void)
{
    if (!gpio_is_ready_dt(&wake_key) ||
        (gpio_pin_interrupt_configure_dt(&wake_key, GPIO_INT_LEVEL_ACTIVE) != 0)) {
        LOG_WRN("the power key will not wake the device");
    }
}
#else
static void arm_key_wake(void)
{
}
#endif

/**
 * Cut the power. Ship mode takes everything down but the backup rails
 * (docs/14, Estados de energia); the nPM1300 refuses it with VBUS, and then
 * the MCU sleeps in System OFF (docs/16: CarregandoDesligado), from which
 * the key and the cable going away wake it. Never with the power key down:
 * it would wake the device again.
 */
static void power_off(bool vbus, void *user)
{
    ARG_UNUSED(user);

    wait_key_up();
    /* the reading of the machine may be old: the cable now decides */
    vbus = vbus_now(vbus);
    if (!vbus) {
        LOG_INF("ship mode");
        LOG_PANIC();
        int err = ship_mode();

        LOG_WRN("ship mode did not cut the power (%d): System OFF", err);
    }
#if POWER_HAS_FLAGS
    if (vbus && device_is_ready(flags)) {
        /* the next boot tells the cable going away from the key (power_svc_boot_check) */
        const uint8_t mark = POWER_FLAG_CHARGING_OFF;

        (void)retained_mem_write(flags, 0, &mark, 1U);
    }
#endif
    arm_key_wake();
    LOG_INF("System OFF");
    LOG_PANIC();
    sys_poweroff();
}

static const struct sys_fsm_ops fsm_ops = {
    .publish = publish_state,
    .power_off = power_off,
    .user = NULL,
};

static void publish_status(void)
{
    published = status;
    (void)app_publish(&chan_power_status, &status);
}

/** What the screens show changed since the last publication */
static bool status_changed(void)
{
    int32_t dmv = (int32_t)status.mv - (int32_t)published.mv;

    return (status.gauge != published.gauge) || (status.pct != published.pct) ||
           (status.charge != published.charge) || (status.vbus != published.vbus) ||
           (status.critical != published.critical) || (dmv > 20) || (dmv < -20);
}

/** Tenths of a kelvin to whole degrees Celsius, rounded */
static int8_t celsius(uint16_t deci_kelvin)
{
    int32_t tenths = (int32_t)deci_kelvin - POWER_DECI_KELVIN_0C;

    return (int8_t)((tenths >= 0) ? ((tenths + 5) / 10) : ((tenths - 5) / 10));
}

static void on_battery_event(battery_event_t ev)
{
    if (ev == BATTERY_EV_LOW) {
        LOG_WRN("battery low: %u %%", status.pct);
        app_notify("Bateria", "Carga baixa", "10%", false, 0U, APP_SIG_WARN);
    } else if (ev == BATTERY_EV_CRITICAL) {
        LOG_WRN("battery at its end");
        app_notify("Bateria", "No fim: desligando", "0%", false, 0U, APP_SIG_WARN);
        sys_fsm_event(&fsm, SYS_EV_BATT_CRITICAL, 0);
    } else {
        /* nothing to say */
    }
}

static charge_state_t charge = CHARGE_BATTERY;
/** The last readings of the USB charger and of the sun */
static charge_inputs_t charge_in;
/** The sun in the gauge readings (solar.c) */
static solar_t solar;
/** Average current of the last gauge reading, uA, positive into the cell */
static int32_t gauge_ua;

static void on_charge_change(charge_state_t now)
{
    if (now == CHARGE_THERMAL_PAUSE) {
        LOG_WRN("charging paused: cell or die temperature");
        app_notify("Carga", "Pausada: temperatura", NULL, false, 0U, APP_SIG_WARN);
    } else if (now == CHARGE_FAULT) {
        LOG_ERR("charger error");
        app_notify("Carga", "Erro no carregador", NULL, false, 0U, APP_SIG_WARN);
    } else {
        LOG_INF("charge state %u", (unsigned int)now);
    }
}

/** The charge state from the last readings of the two chargers */
static void update_charge(void)
{
    charge_state_t now = charge_state(&charge_in);

    if (now != charge) {
        charge = now;
        on_charge_change(now);
    }
    status.charge = charge_app(now);
}

#if POWER_HAS_PMIC
static struct gpio_callback pmic_cb;

/** PMIC event, from the work item of the MFD driver: only a message here */
static void pmic_event(const struct device *dev, struct gpio_callback *cb, uint32_t events)
{
    struct power_msg msg = {.kind = PM_PMIC, .arg = (int32_t)events};

    ARG_UNUSED(dev);
    ARG_UNUSED(cb);
    app_inbox_put(&power_inbox, &msg, "power");
}

/** A new VBUS: take what the USB-C source offers (500 mA or 1.5 A), reset on removal */
static void vbus_limit(void)
{
    struct sensor_value cap;

    if ((sensor_attr_get(charger, SENSOR_CHAN_CURRENT, SENSOR_ATTR_UPPER_THRESH, &cap) == 0) &&
        ((cap.val1 != 0) || (cap.val2 != 0))) {
        (void)sensor_attr_set(charger, SENSOR_CHAN_CURRENT, SENSOR_ATTR_CONFIGURATION, &cap);
        LOG_INF("VBUS limit %d mA", (int)((cap.val1 * 1000) + (cap.val2 / 1000)));
    }
}

/** Charger registers into VBUS and the charge state */
static void read_charger(void)
{
    struct sensor_value val = {0};
    charge_inputs_t in = {0};
    uint8_t ntc = 0U;

    if (!device_is_ready(charger) || (sensor_sample_fetch(charger) != 0)) {
        return;
    }
    (void)sensor_channel_get(charger, (enum sensor_channel)SENSOR_CHAN_NPM13XX_CHARGER_VBUS_STATUS,
                             &val);
    in.vbus = ((uint32_t)val.val1 & NPM1300_VBUS_PRESENT) != 0U;
    (void)sensor_channel_get(charger, (enum sensor_channel)SENSOR_CHAN_NPM13XX_CHARGER_STATUS, &val);
    in.status = (uint8_t)val.val1;
    (void)sensor_channel_get(charger, (enum sensor_channel)SENSOR_CHAN_NPM13XX_CHARGER_ERROR, &val);
    in.error = (uint8_t)val.val1;
    (void)mfd_npm13xx_reg_read(pmic, NPM1300_CHARGER_BASE, NPM1300_NTCSTATUS, &ntc);
    in.ntc = ntc;

    if (in.vbus != status.vbus) {
        LOG_INF("VBUS %s", in.vbus ? "in" : "out");
        status.vbus = in.vbus;
        sys_fsm_event(&fsm, SYS_EV_VBUS, in.vbus ? 1 : 0);
        if (in.vbus) {
            vbus_limit();
        }
    }
    in.solar = charge_in.solar;
    charge_in = in;
    update_charge();
}

static void pmic_init(void)
{
    if (!device_is_ready(pmic) || !device_is_ready(charger)) {
        LOG_WRN("nPM1300 not ready: no charger readings");
        return;
    }
    gpio_init_callback(&pmic_cb, pmic_event,
                       BIT(NPM13XX_EVENT_VBUS_DETECTED) | BIT(NPM13XX_EVENT_VBUS_REMOVED) |
                           BIT(NPM13XX_EVENT_CHG_COMPLETED) | BIT(NPM13XX_EVENT_CHG_ERROR) |
                           PMIC_KEY_EVENTS);
    if (mfd_npm13xx_add_callback(pmic, &pmic_cb) != 0) {
        LOG_WRN("nPM1300 events not enabled");
    }
    /* a key down now is the one that turned the device on: it does not count */
    power_key_init(&key, key_down());
}

/** Events of the nPM1300: the power key, then the charger */
static void pmic_events(uint32_t events)
{
    if ((events & PMIC_KEY_EVENTS) != 0U) {
        /* the pin as it is now: a press and a release in one batch end with the key up */
        power_key_set(&key, key_down(), k_uptime_get_32());
    }
    if ((events & ~PMIC_KEY_EVENTS) != 0U) {
        read_charger();
    }
}
#else
static void read_charger(void)
{
    update_charge();
}

static void pmic_init(void)
{
    LOG_INF("no nPM1300 (aliases pmic, pmic-charger): no charger readings");
    power_key_init(&key, false);
}

static void pmic_events(uint32_t events)
{
    ARG_UNUSED(events);
    read_charger();
}
#endif

/** The sun from the last gauge reading: current into the cell without VBUS */
static void read_solar(void)
{
#if POWER_HAS_SOLAR
    solar_reading_t r = {
        .gauge = status.gauge,
        .vbus = status.vbus,
        .avg_ua = gauge_ua,
        .mv = status.mv,
    };

    charge_in.solar = solar_update(&solar, &r);
    status.solar_mw = solar.mw;
    status.solar_limit_mv = (uint16_t)SOLAR_TERM_MV;
    update_charge();
#endif
}

/**
 * Read the fuel gauge into the status. A gauge that stops answering keeps the
 * last values and clears status.gauge, so the screens show no battery data.
 */
static void read_gauge(void)
{
    static const fuel_gauge_prop_t props[] = {
        FUEL_GAUGE_VOLTAGE,
        FUEL_GAUGE_AVG_CURRENT,
        FUEL_GAUGE_RELATIVE_STATE_OF_CHARGE,
        FUEL_GAUGE_TEMPERATURE,
        FUEL_GAUGE_RUNTIME_TO_EMPTY,
    };
    union fuel_gauge_prop_val vals[ARRAY_SIZE(props)];
    battery_reading_t reading;
    int32_t ma;

    if ((gauge == NULL) || !device_is_ready(gauge)) {
        status.gauge = false;
        return;
    }
    if (fuel_gauge_get_props(gauge, props, vals, ARRAY_SIZE(props)) != 0) {
        if (status.gauge) {
            LOG_WRN("fuel gauge not answering");
        }
        status.gauge = false;
        return;
    }
    ma = vals[1].avg_current / 1000;
    gauge_ua = vals[1].avg_current;
    status.gauge = true;
    status.mv = (uint16_t)CLAMP(vals[0].voltage / 1000, 0, UINT16_MAX);
    status.ma = (int16_t)CLAMP(ma, INT16_MIN, INT16_MAX);
    status.pct = vals[2].relative_state_of_charge;
    status.temp_c = celsius(vals[3].temperature);
    /* hours left while discharging (0 below one); charging or unknown has no estimate */
    if ((vals[4].runtime_to_empty == UINT32_MAX) || (vals[1].avg_current >= 0)) {
        status.autonomy_h = APP_AUTONOMY_NONE;
    } else {
        status.autonomy_h = (uint16_t)MIN(vals[4].runtime_to_empty / 60U,
                                          (uint32_t)APP_AUTONOMY_NONE - 1U);
    }
    reading.pct = status.pct;
    reading.avg_ua = vals[1].avg_current;
    reading.vbus = status.vbus;
    battery_event_t ev = battery_update(&battery, &reading);

    status.critical = battery.critical;
    on_battery_event(ev);
}

static void power_thread(void *p1, void *p2, void *p3)
{
    ARG_UNUSED(p1);
    ARG_UNUSED(p2);
    ARG_UNUSED(p3);

    struct power_msg msg;
    uint32_t last_status_ms = k_uptime_get_32();
    uint32_t last_gauge_ms = last_status_ms;

    sys_fsm_init(&fsm, &fsm_ops, POWER_ACK_MASK);
    battery_init(&battery);
    solar_init(&solar);
    (void)memset(&status, 0, sizeof(status));
    status.autonomy_h = APP_AUTONOMY_NONE;
    if (gauge == NULL) {
        LOG_INF("no fuel gauge (alias fuel-gauge0): no battery readings");
    }
    pmic_init();
    read_charger();
    read_gauge();
    read_solar();
    publish_status();

    power_wdt = app_wdt_add("power");

    uint32_t last_tick_ms = k_uptime_get_32();

    for (;;) {
        /* the next tick, or a key held down when it is due sooner */
        uint32_t wait_ms = MIN(sys_fsm_tick_wait_ms(k_uptime_get_32(), last_tick_ms),
                               power_key_wait_ms(&key, k_uptime_get_32()));

        if (app_inbox_get(&power_inbox, &msg, power_wdt, wait_ms) == 0) {
            switch (msg.kind) {
            case PM_CMD:
                sys_fsm_event(&fsm, SYS_EV_CMD, msg.arg);
                break;
            case PM_ACK:
                sys_fsm_event(&fsm, SYS_EV_ACK, msg.arg);
                break;
            case PM_FIX:
                sys_fsm_event(&fsm, SYS_EV_FIX, msg.arg);
                break;
            case PM_TRAINER:
                sys_fsm_event(&fsm, SYS_EV_TRAINER, 0);
                break;
            case PM_MODE:
                sys_fsm_event(&fsm, SYS_EV_MODE, msg.arg);
                break;
            case PM_READY:
                sys_fsm_event(&fsm, SYS_EV_READY, 0);
                break;
            case PM_PMIC:
                pmic_events((uint32_t)msg.arg);
                break;
            default:
                break;
            }
        }
        /*
         * The tick goes by the clock: until 2026-12-11 it came only when
         * the inbox stayed quiet for a whole wait, and a source that wrote
         * more often than that held off the check of the power-off.
         */
        /* before the tick: a hold that came in this pass counts for it */
        if (atomic_clear(&hold_mark) != 0) {
            sys_fsm_event(&fsm, SYS_EV_HOLD, 0);
        }
        if (sys_fsm_tick_wait_ms(k_uptime_get_32(), last_tick_ms) == 0U) {
            last_tick_ms = k_uptime_get_32();
            sys_fsm_event(&fsm, SYS_EV_TICK, 0);
        }
        if (power_key_wait_ms(&key, k_uptime_get_32()) == 0U) {
            /* the hold has run its time: a lost release event must not shut it down */
            power_key_set(&key, key_down(), k_uptime_get_32());
        }
        if (power_key_due(&key, k_uptime_get_32())) {
            sys_fsm_event(&fsm, SYS_EV_POWER_KEY, 0);
        }
        if ((k_uptime_get_32() - last_gauge_ms) >= POWER_GAUGE_PERIOD_MS) {
            read_charger();
            read_gauge();
            read_solar();
            last_gauge_ms = k_uptime_get_32();
        }
        if (status_changed() ||
            ((k_uptime_get_32() - last_status_ms) >= POWER_STATUS_PERIOD_MS)) {
            publish_status();
            last_status_ms = k_uptime_get_32();
        }
    }
}

K_THREAD_DEFINE(power_tid, POWER_STACK_SIZE, power_thread, NULL, NULL, NULL, APP_PRIO_POWER, 0,
                SYS_FOREVER_MS);

void power_svc_start(void)
{
    k_thread_name_set(power_tid, "power");
    k_thread_start(power_tid);
}

void power_svc_ready(void)
{
    struct power_msg msg = {.kind = PM_READY};

    app_inbox_put(&power_inbox, &msg, "power");
}

void power_svc_boot_check(void)
{
#if POWER_HAS_FLAGS
    uint8_t mark = 0U;

    if (!device_is_ready(flags) || (retained_mem_read(flags, 0, &mark, 1U) != 0)) {
        return;
    }
    (void)retained_mem_clear(flags);
    /* an unknown cable counts as in: better on than off by mistake */
    if (power_key_stays_off(mark == POWER_FLAG_CHARGING_OFF, vbus_now(true), key_down())) {
        LOG_INF("the cable went while the device was off: back to ship mode");
        int err = ship_mode();

        if (err == 0) {
            /* the rails fall while the MCU does nothing, before any service writes */
            k_busy_wait(POWER_SHIP_WAIT_US);
        }
        LOG_WRN("ship mode did not cut the power (%d): turning on", err);
    }
#endif
}
