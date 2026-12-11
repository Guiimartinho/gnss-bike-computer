/**
 * @file ble_fec_client.c
 * @brief BLE Fitness Machine Service Client implementation
 *
 * GATT client for FTMS (0x1826) - Smart trainer control
 */

#include <zephyr/kernel.h>
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/gatt.h>
#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/uuid.h>
#include <zephyr/logging/log.h>

#include "model/ftms_ctrl.h"
#include "model/ftms_parse.h"
#include "rf/ble_fec_client.h"

LOG_MODULE_REGISTER(ble_fec_client, CONFIG_LOG_DEFAULT_LEVEL);

/* ==========================================================================
 * Private Definitions
 * ========================================================================== */

/** Fitness Machine Service UUID */
#define BT_UUID_FTMS_VAL                0x1826

/** Indoor Bike Data Characteristic UUID */
#define BT_UUID_INDOOR_BIKE_DATA_VAL    0x2AD2

/** Fitness Machine Control Point UUID */
#define BT_UUID_FTMS_CONTROL_VAL        0x2AD9

/** Fitness Machine Status UUID */
#define BT_UUID_FTMS_STATUS_VAL         0x2ADA

/* the op codes of the control point are in model/ftms_ctrl.h */

/* UUID declarations */
static struct bt_uuid_16 uuid_ftms = BT_UUID_INIT_16(BT_UUID_FTMS_VAL);
static struct bt_uuid_16 uuid_bike_data = BT_UUID_INIT_16(BT_UUID_INDOOR_BIKE_DATA_VAL);
static struct bt_uuid_16 uuid_control = BT_UUID_INIT_16(BT_UUID_FTMS_CONTROL_VAL);

/* ==========================================================================
 * Private Variables
 * ========================================================================== */

/** Client state */
static fec_client_state_t client_state = FEC_CLIENT_STATE_IDLE;

/** Current connection */
static struct bt_conn *fec_conn;

/** Discovery parameters */
static struct bt_gatt_discover_params discover_params;

/** Subscribe parameters */
static struct bt_gatt_subscribe_params subscribe_params;

/* the control point is subscribed once the bike data is (Control of the trainer, below) */
static void data_subscribed(struct bt_conn *conn, uint8_t err,
                            struct bt_gatt_subscribe_params *params);

/**
 * The host finds the CCC descriptor of the characteristic by itself
 * (CONFIG_BT_GATT_AUTO_DISCOVER_CCC), but only when it is given a place to
 * do it and where the service ends; without them bt_gatt_subscribe()
 * dereferences a null pointer.
 */
static struct bt_gatt_discover_params ccc_disc_params;
static uint16_t service_end_handle;

/** Characteristic handles */
static uint16_t bike_data_handle;
static uint16_t control_handle;

/** Current FEC data */
static fec_data_t fec_data;

/** Data callback */
static fec_data_callback_t data_callback;

/** Connection callback */
static fec_conn_callback_t conn_callback;

/** Initialization flag */
static bool is_initialized;

/** Mutex for data protection */
static K_MUTEX_DEFINE(fec_mutex);

/* ==========================================================================
 * Private Functions
 * ========================================================================== */

/**
 * @brief Parse Indoor Bike Data characteristic
 */
static void parse_bike_data(const uint8_t *data, uint16_t len)
{
    struct ftms_bike_data in;

    /*
     * The walk over the fields is in `model/ftms_parse.c`, which the host
     * tests cover: two of the flags used to be wrong here, so with a
     * trainer that sends instantaneous cadence and power the cadence was
     * lost and the power came out of the wrong two bytes.
     */
    if (!ftms_parse_bike_data(data, len, &in)) {
        return;
    }

    k_mutex_lock(&fec_mutex, K_FOREVER);
    if (in.have_speed) {
        fec_data.speed = in.speed_kmh100;
    }
    if (in.have_cadence) {
        fec_data.cadence = (uint8_t)((in.cadence_rpm > 255U) ? 255U : in.cadence_rpm);
    }
    if (in.have_power) {
        fec_data.power = (uint16_t)((in.power_w > 0) ? in.power_w : 0);
    }
    if (in.have_elapsed) {
        fec_data.elapsed_time = in.elapsed_s;
    }
    fec_data.timestamp = k_uptime_get_32();
    fec_data.connected = true;
    fec_data.status = TRAINER_STATUS_IN_USE;

    k_mutex_unlock(&fec_mutex);
}

/**
 * @brief Notification callback for Indoor Bike Data
 */
static uint8_t notify_func(struct bt_conn *conn,
                           struct bt_gatt_subscribe_params *params,
                           const void *data, uint16_t length)
{
    if (data == NULL) {
        LOG_INF("FTMS notifications disabled");
        params->value_handle = 0U;
        client_state = FEC_CLIENT_STATE_CONNECTED;
        return BT_GATT_ITER_STOP;
    }

    parse_bike_data(data, length);

    return BT_GATT_ITER_CONTINUE;
}

/**
 * @brief Subscribe to Indoor Bike Data notifications
 */
static app_err_t subscribe_to_data(struct bt_conn *conn)
{
    int err;

    subscribe_params.notify = notify_func;
    subscribe_params.subscribe = data_subscribed;
    subscribe_params.value_handle = bike_data_handle;
    subscribe_params.ccc_handle = BT_GATT_AUTO_DISCOVER_CCC_HANDLE;
    subscribe_params.end_handle = service_end_handle;
    subscribe_params.disc_params = &ccc_disc_params;
    subscribe_params.value = BT_GATT_CCC_NOTIFY;
    /*
     * Subscribed afresh on every link, after a new discovery. Without this
     * flag the subscription of a bonded trainer outlives the link, and the
     * next bt_gatt_subscribe() with these same parameters is refused with
     * -EALREADY (NCS v3.3.0 `gatt.c:5536-5542`).
     */
    atomic_set_bit(subscribe_params.flags, BT_GATT_SUBSCRIBE_FLAG_VOLATILE);

    err = bt_gatt_subscribe(conn, &subscribe_params);
    if (err != 0) {
        LOG_ERR("Subscribe failed: %d", err);
        return APP_ERR_IO;
    }

    client_state = FEC_CLIENT_STATE_SUBSCRIBED;
    LOG_INF("Subscribed to FTMS notifications");

    return APP_OK;
}

/**
 * @brief GATT discovery callback
 */
static uint8_t discover_func(struct bt_conn *conn,
                             const struct bt_gatt_attr *attr,
                             struct bt_gatt_discover_params *params)
{
    if (attr == NULL) {
        LOG_INF("FTMS Discovery complete");
        (void)memset(params, 0, sizeof(*params));

        if (bike_data_handle != 0U) {
            (void)subscribe_to_data(conn);
        } else {
            LOG_WRN("Indoor Bike Data characteristic not found");
        }

        return BT_GATT_ITER_STOP;
    }

    LOG_DBG("Discovered attr handle %u", attr->handle);

    if (params->type == BT_GATT_DISCOVER_PRIMARY) {
        const struct bt_gatt_service_val *svc = attr->user_data;

        params->uuid = NULL;  /* Discover all characteristics */
        params->start_handle = attr->handle + 1U;
        service_end_handle = svc->end_handle;
        params->end_handle = svc->end_handle;
        params->type = BT_GATT_DISCOVER_CHARACTERISTIC;

        int err = bt_gatt_discover(conn, params);
        if (err != 0) {
            LOG_ERR("Characteristic discovery failed: %d", err);
        }

        return BT_GATT_ITER_STOP;
    }

    if (params->type == BT_GATT_DISCOVER_CHARACTERISTIC) {
        struct bt_gatt_chrc *chrc = attr->user_data;

        if (bt_uuid_cmp(chrc->uuid, &uuid_bike_data.uuid) == 0) {
            bike_data_handle = chrc->value_handle;
            LOG_INF("Found Indoor Bike Data: %u", bike_data_handle);
        } else if (bt_uuid_cmp(chrc->uuid, &uuid_control.uuid) == 0) {
            control_handle = chrc->value_handle;
            LOG_INF("Found Control Point: %u", control_handle);
        }
    }

    return BT_GATT_ITER_CONTINUE;
}

/**
 * @brief Start FTMS service discovery
 */
static app_err_t start_discovery(struct bt_conn *conn)
{
    int err;

    bike_data_handle = 0U;
    control_handle = 0U;

    discover_params.uuid = &uuid_ftms.uuid;
    discover_params.func = discover_func;
    discover_params.start_handle = BT_ATT_FIRST_ATTRIBUTE_HANDLE;
    discover_params.end_handle = BT_ATT_LAST_ATTRIBUTE_HANDLE;
    discover_params.type = BT_GATT_DISCOVER_PRIMARY;

    err = bt_gatt_discover(conn, &discover_params);
    if (err != 0) {
        LOG_ERR("Discovery start failed: %d", err);
        return APP_ERR_IO;
    }

    client_state = FEC_CLIENT_STATE_DISCOVERING;
    LOG_INF("FTMS discovery started");

    return APP_OK;
}

/* ==========================================================================
 * Control of the trainer (FTMS 1.0, 4.16)
 * ========================================================================== */

/*
 * The machine is `model/ftms_ctrl.c`, with the rules and their reasons;
 * this part holds it under ctrl_lock and makes the GATT calls it asks for
 * from the system work queue, where the stack never waits for an ATT
 * buffer (NCS v3.3.0 `att.c:817-826`, `att.c:3992-4014`). Until 2026-12-11
 * the client wrote from the thread of the model, where the stack waits
 * with K_FOREVER, and over the parameters of a write still pending, which
 * bt_gatt_write() needs until its callback.
 */

/** A write or a subscription the stack had no buffer for goes again this soon */
#define CTRL_NOBUF_MS               20U

static struct k_spinlock ctrl_lock;
static struct ftms_ctrl ctrl = {.running = FTMS_CTRL_OP_NONE};

/** The write in the air: these parameters, and ctrl.wire, hold until its callback */
static struct bt_gatt_write_params wire_params;

/** Indications of the control point */
static struct bt_gatt_subscribe_params ctrl_sub_params;
static struct bt_gatt_discover_params ctrl_ccc_disc_params;

static void ctrl_work_handler(struct k_work *work);
static K_WORK_DELAYABLE_DEFINE(ctrl_work, ctrl_work_handler);

static void ctrl_kick(uint32_t delay_ms)
{
    (void)k_work_reschedule(&ctrl_work, K_MSEC(delay_ms));
}

static void ctrl_write_cb(struct bt_conn *conn, uint8_t err, struct bt_gatt_write_params *params)
{
    ARG_UNUSED(conn);
    ARG_UNUSED(params);

    k_spinlock_key_t key = k_spin_lock(&ctrl_lock);
    uint8_t op = ctrl.wire[0];
    bool refused = ftms_ctrl_written(&ctrl, err, k_uptime_get_32());

    k_spin_unlock(&ctrl_lock, key);
    if (refused) {
        LOG_WRN("trainer refused the write of op 0x%02x: ATT 0x%02x", op, err);
    }
    ctrl_kick(0U);
}

/** The Response Code of a procedure (4.16.2.22), or the end of the subscription */
static uint8_t ctrl_indicate(struct bt_conn *conn, struct bt_gatt_subscribe_params *params,
                             const void *data, uint16_t length)
{
    ARG_UNUSED(conn);

    k_spinlock_key_t key = k_spin_lock(&ctrl_lock);

    if (data == NULL) {
        ftms_ctrl_indications(&ctrl, false);
        k_spin_unlock(&ctrl_lock, key);
        params->value_handle = 0U;
        return BT_GATT_ITER_STOP;
    }

    const uint8_t *d = data;
    int result = ftms_ctrl_answer(&ctrl, d, length, k_uptime_get_32());

    k_spin_unlock(&ctrl_lock, key);
    if ((result >= 0) && (result != (int)FTMS_RESULT_SUCCESS)) {
        LOG_WRN("trainer answered op 0x%02x with 0x%02x", d[1], (unsigned int)result);
    }
    ctrl_kick(0U);

    return BT_GATT_ITER_CONTINUE;
}

/* the signature is the bt_gatt_subscribe_func_t of Zephyr: `conn` cannot be const */
/* cppcheck-suppress constParameterCallback */
static void ctrl_subscribed(struct bt_conn *conn, uint8_t err,
                            struct bt_gatt_subscribe_params *params)
{
    ARG_UNUSED(params);

    if (err != 0U) {
        LOG_WRN("trainer control point not subscribed: ATT 0x%02x", err);
        return;
    }

    k_spinlock_key_t key = k_spin_lock(&ctrl_lock);

    if (conn == fec_conn) {
        ftms_ctrl_indications(&ctrl, true);
    }
    k_spin_unlock(&ctrl_lock, key);
    LOG_INF("trainer control point ready");
    ctrl_kick(0U);
}

/** The indications of the control point, which every procedure needs (4.16.3) */
static int ctrl_subscribe(struct bt_conn *conn)
{
    ctrl_sub_params.notify = ctrl_indicate;
    ctrl_sub_params.subscribe = ctrl_subscribed;
    ctrl_sub_params.value_handle = control_handle;
    ctrl_sub_params.ccc_handle = BT_GATT_AUTO_DISCOVER_CCC_HANDLE;
    ctrl_sub_params.end_handle = service_end_handle;
    ctrl_sub_params.disc_params = &ctrl_ccc_disc_params;
    ctrl_sub_params.value = BT_GATT_CCC_INDICATE;
    /* subscribed afresh on every link, as the bike data (subscribe_to_data()) */
    atomic_set_bit(ctrl_sub_params.flags, BT_GATT_SUBSCRIBE_FLAG_VOLATILE);

    int err = bt_gatt_subscribe(conn, &ctrl_sub_params);

    if ((err != 0) && (err != -EBUSY)) {
        /*
         * Nothing in flight, but a discovery of the CCC that did not start
         * leaves its callback set, and the next try would be refused with
         * -EBUSY (NCS v3.3.0 `gatt.c:5487-5495`, `gatt.c:5529-5533`).
         */
        (void)memset(&ctrl_ccc_disc_params, 0, sizeof(ctrl_ccc_disc_params));
    }

    return err;
}

static void ctrl_work_handler(struct k_work *work)
{
    ARG_UNUSED(work);

    struct bt_conn *conn = NULL;
    uint32_t wait_ms;
    uint8_t late_op;
    k_spinlock_key_t key = k_spin_lock(&ctrl_lock);
    enum ftms_ctrl_act act = ftms_ctrl_next(&ctrl, k_uptime_get_32(), &wait_ms, &late_op);

    /* the machine acts only on a link, which fec_conn holds */
    if ((act != FTMS_CTRL_IDLE) && (fec_conn != NULL)) {
        conn = bt_conn_ref(fec_conn);
    }
    if ((act == FTMS_CTRL_WRITE) && (conn == NULL)) {
        ftms_ctrl_not_sent(&ctrl, true, k_uptime_get_32());
        act = FTMS_CTRL_IDLE;
    }
    if (act == FTMS_CTRL_WRITE) {
        wire_params.func = ctrl_write_cb;
        wire_params.handle = control_handle;
        wire_params.offset = 0U;
        wire_params.data = ctrl.wire;
        wire_params.length = ctrl.wire_len;
    }
    k_spin_unlock(&ctrl_lock, key);

    if (late_op != FTMS_CTRL_OP_NONE) {
        LOG_WRN("trainer did not answer op 0x%02x", late_op);
    }
    if (conn == NULL) {
        if (wait_ms != 0U) {
            ctrl_kick(wait_ms);
        }
        return;
    }

    int err;

    if (act == FTMS_CTRL_SUBSCRIBE) {
        err = ctrl_subscribe(conn);
        bt_conn_unref(conn);
        if (err == -ENOMEM) {
            key = k_spin_lock(&ctrl_lock);
            ftms_ctrl_sub_no_buf(&ctrl);
            k_spin_unlock(&ctrl_lock, key);
            ctrl_kick(CTRL_NOBUF_MS);
        } else if (err != 0) {
            LOG_WRN("trainer control point not subscribed: %d", err);
        } else {
            /* ctrl_subscribed() calls again */
        }
        return;
    }

    /* ctrl.wire changes only in ftms_ctrl_next(), here, and not with a write in the air */
    uint8_t op = ctrl.wire[0];

    err = bt_gatt_write(conn, &wire_params);
    bt_conn_unref(conn);
    if (err == 0) {
        return;     /* ctrl_write_cb() calls again */
    }
    key = k_spin_lock(&ctrl_lock);
    ftms_ctrl_not_sent(&ctrl, err == -ENOMEM, k_uptime_get_32());
    k_spin_unlock(&ctrl_lock, key);
    if (err == -ENOMEM) {
        ctrl_kick(CTRL_NOBUF_MS);
    } else {
        LOG_WRN("trainer control write of op 0x%02x not sent: %d", op, err);
        ctrl_kick(0U);
    }
}

/** The bike data subscribed: the control point next, from the work queue */
/* cppcheck-suppress constParameterCallback */
static void data_subscribed(struct bt_conn *conn, uint8_t err,
                            struct bt_gatt_subscribe_params *params)
{
    ARG_UNUSED(params);

    if (err != 0U) {
        LOG_WRN("Indoor Bike Data not subscribed: ATT 0x%02x", err);
    }
    if (control_handle == 0U) {
        return;     /* a trainer that only reports */
    }

    k_spinlock_key_t key = k_spin_lock(&ctrl_lock);

    if (conn == fec_conn) {
        ftms_ctrl_data_subscribed(&ctrl);
    }
    k_spin_unlock(&ctrl_lock, key);
    ctrl_kick(0U);
}

/** Leave a command for the work queue: a setting also goes again on the next link */
static app_err_t ctrl_queue(const uint8_t *cmd, uint8_t len, bool keep)
{
    k_spinlock_key_t key = k_spin_lock(&ctrl_lock);
    bool linked = ftms_ctrl_put(&ctrl, cmd, len, keep);

    k_spin_unlock(&ctrl_lock, key);
    ctrl_kick(0U);

    return linked ? APP_OK : APP_ERR_NOT_FOUND;
}

/* ==========================================================================
 * Connection Callbacks
 * ========================================================================== */

void ble_fec_client_on_connect(struct bt_conn *conn)
{
    if (!is_initialized) {
        return;
    }

    if (fec_conn != NULL) {
        LOG_WRN("Already connected to a trainer");
        return;
    }

    k_spinlock_key_t key = k_spin_lock(&ctrl_lock);

    fec_conn = bt_conn_ref(conn);
    ftms_ctrl_link_up(&ctrl);
    k_spin_unlock(&ctrl_lock, key);
    client_state = FEC_CLIENT_STATE_CONNECTED;

    LOG_INF("Trainer connected");

    (void)start_discovery(conn);

    if (conn_callback != NULL) {
        conn_callback(true);
    }
}

void ble_fec_client_on_disconnect(struct bt_conn *conn)
{
    if (!is_initialized) {
        return;
    }

    if (fec_conn != conn) {
        return;
    }

    k_spinlock_key_t key = k_spin_lock(&ctrl_lock);
    struct bt_conn *old = fec_conn;

    /* the control ends with the link; the last setting waits for the next */
    fec_conn = NULL;
    ftms_ctrl_link_down(&ctrl);
    k_spin_unlock(&ctrl_lock, key);
    bt_conn_unref(old);

    bike_data_handle = 0U;
    control_handle = 0U;
    client_state = FEC_CLIENT_STATE_IDLE;

    k_mutex_lock(&fec_mutex, K_FOREVER);
    fec_data.connected = false;
    fec_data.power = 0U;
    fec_data.status = TRAINER_STATUS_UNKNOWN;
    k_mutex_unlock(&fec_mutex);

    LOG_INF("Trainer disconnected");

    if (conn_callback != NULL) {
        conn_callback(false);
    }
}

/* ==========================================================================
 * Public Functions
 * ========================================================================== */

app_err_t ble_fec_client_init(void)
{
    if (is_initialized) {
        return APP_ERR_ALREADY_INIT;
    }

    (void)memset(&fec_data, 0, sizeof(fec_data));
    fec_conn = NULL;
    bike_data_handle = 0U;
    control_handle = 0U;
    client_state = FEC_CLIENT_STATE_IDLE;

    is_initialized = true;
    LOG_INF("FEC client initialized");

    return APP_OK;
}

void ble_fec_client_register_callback(fec_data_callback_t callback)
{
    data_callback = callback;
}

void ble_fec_client_register_conn_callback(fec_conn_callback_t callback)
{
    conn_callback = callback;
}

bool ble_fec_client_is_connected(void)
{
    return (client_state >= FEC_CLIENT_STATE_SUBSCRIBED) && (fec_conn != NULL);
}

app_err_t ble_fec_client_get_info(fec_info_t *info)
{
    if (info == NULL) {
        return APP_ERR_INVALID_PARAM;
    }

    k_mutex_lock(&fec_mutex, K_FOREVER);
    info->power = fec_data.power;
    info->cadence = fec_data.cadence;
    info->grade = fec_data.grade;
    info->el_time = (uint16_t)(fec_data.elapsed_time & 0xFFFFU);
    info->connected = fec_data.connected;
    k_mutex_unlock(&fec_mutex);

    return APP_OK;
}

app_err_t ble_fec_client_get_data(fec_data_t *data)
{
    if (data == NULL) {
        return APP_ERR_INVALID_PARAM;
    }

    k_mutex_lock(&fec_mutex, K_FOREVER);
    *data = fec_data;
    k_mutex_unlock(&fec_mutex);

    return APP_OK;
}

app_err_t ble_fec_client_set_grade(int8_t grade)
{
    /* Clamp grade */
    if (grade > FEC_MAX_GRADE) {
        grade = FEC_MAX_GRADE;
    }
    if (grade < FEC_MIN_GRADE) {
        grade = FEC_MIN_GRADE;
    }

    /* FTMS simulation params: wind, grade, crr, cw */
    /* Grade is in 0.01% resolution, range -100% to +100% */
    /* two's complement, little endian: shift the unsigned image, never the negative value */
    uint16_t grade_ftms = (uint16_t)(int16_t)(grade * 100);

    uint8_t cmd[] = {
        FTMS_OP_SET_SIMULATION,
        0, 0,                           /* Wind speed (int16, m/s * 1000) */
        (uint8_t)(grade_ftms & 0xFFU),  /* Grade low byte */
        (uint8_t)(grade_ftms >> 8),     /* Grade high byte */
        50,                             /* Crr * 10000 (0.005) */
        50                              /* Cw * 100 (0.5) */
    };

    k_mutex_lock(&fec_mutex, K_FOREVER);
    fec_data.grade = grade;
    fec_data.mode = FEC_MODE_SIMULATION;
    k_mutex_unlock(&fec_mutex);

    return ctrl_queue(cmd, sizeof(cmd), true);
}

app_err_t ble_fec_client_set_target_power(uint16_t power)
{
    k_mutex_lock(&fec_mutex, K_FOREVER);
    fec_data.target_power = power;
    fec_data.mode = FEC_MODE_ERG;
    k_mutex_unlock(&fec_mutex);

    /* 0 W lets the trainer go (ftms_ctrl_target()) */
    k_spinlock_key_t key = k_spin_lock(&ctrl_lock);
    bool linked = ftms_ctrl_target(&ctrl, power);

    k_spin_unlock(&ctrl_lock, key);
    ctrl_kick(0U);

    return linked ? APP_OK : APP_ERR_NOT_FOUND;
}

app_err_t ble_fec_client_set_resistance(uint8_t level)
{
    /*
     * FTMS 1.0 sends the target resistance level as a UINT8 with a
     * resolution of 0.1 (Table 4.15), so the level here is in tenths, up to
     * 25.5. Until 2026-12-11 it took 0-100 and sent level * 10, which left
     * the octet above 25 and came out as anything. The range the trainer
     * takes (Supported Resistance Level Range, 0x2AD6) is not read.
     */
    const uint8_t cmd[] = {FTMS_OP_SET_TARGET_RESISTANCE, level};

    k_mutex_lock(&fec_mutex, K_FOREVER);
    fec_data.resistance = level;
    fec_data.mode = FEC_MODE_RESISTANCE;
    k_mutex_unlock(&fec_mutex);

    return ctrl_queue(cmd, sizeof(cmd), true);
}

app_err_t ble_fec_client_set_mode(fec_mode_t mode)
{
    k_mutex_lock(&fec_mutex, K_FOREVER);
    fec_data.mode = mode;
    k_mutex_unlock(&fec_mutex);

    return APP_OK;
}

app_err_t ble_fec_client_start(void)
{
    /*
     * Start or Resume has no parameter (FTMS 1.0, Table 4.15); the control
     * it needs is asked for before it goes (Control of the trainer, above).
     * Until 2026-12-11 this wrote an octet more, and slept 100 ms between
     * the two writes, over the parameters of the first.
     */
    const uint8_t cmd[] = {FTMS_OP_START};
    app_err_t err = ctrl_queue(cmd, sizeof(cmd), false);

    if (err == APP_OK) {
        client_state = FEC_CLIENT_STATE_CONTROLLING;
    }

    return err;
}

app_err_t ble_fec_client_stop(void)
{
    const uint8_t cmd[] = {FTMS_OP_STOP, 0x01}; /* Control Information 0x01: stop */
    app_err_t err = ctrl_queue(cmd, sizeof(cmd), false);

    if (err == APP_OK && client_state == FEC_CLIENT_STATE_CONTROLLING) {
        client_state = FEC_CLIENT_STATE_SUBSCRIBED;
    }

    return err;
}
