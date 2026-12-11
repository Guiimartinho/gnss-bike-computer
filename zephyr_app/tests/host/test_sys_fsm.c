/**
 * @file test_sys_fsm.c
 * @brief Host tests for svc/power/sys_fsm.c on the Zephyr SMF (lib/smf/smf.c).
 *
 * The system machine of docs/16 (Sistema e energia): Partida, Ligado, MSC,
 * Desligando and Desligado. The automatic power-off keeps the legacy rules
 * (legacy/source/scheduling/power_scheduler.cpp): locations ping it in CRS
 * and PRC (BoucleCRS.cpp:197), trainer data in FEC (BoucleFEC.cpp:83), and
 * 15 min without a ping turn the device off. The shutdown waits for every
 * service to finish its part, 5 s at most, before the power goes. The power
 * key held 3 s (power_key.c) asks for it like the menu, from any state that
 * still runs.
 */

#include "unity.h"

#include "svc/sys_fsm.h"
#include "host_kernel.h"

#define LIMIT_MS    (15 * 60 * 1000)
#define ALL_SVC     ((1U << APP_SVC_COUNT) - 1U)

static struct sys_fsm fsm;
static enum app_sys_state published[16];
static unsigned int npublished;
static unsigned int power_off_calls;
static bool power_off_vbus;

static void publish(enum app_sys_state state, void *user)
{
    (void)user;
    if (npublished < 16U) {
        published[npublished] = state;
    }
    npublished++;
}

static void power_off(bool vbus, void *user)
{
    (void)user;
    power_off_calls++;
    power_off_vbus = vbus;
}

static const struct sys_fsm_ops ops = {publish, power_off, NULL};

void setUp(void)
{
    npublished = 0U;
    power_off_calls = 0U;
    power_off_vbus = false;
    host_uptime_set(1000);
    sys_fsm_init(&fsm, &ops, ALL_SVC);
}

void tearDown(void)
{
}

static void to_on(void)
{
    sys_fsm_event(&fsm, SYS_EV_READY, 0);
}

static void ack_all(void)
{
    for (int svc = 0; svc < (int)APP_SVC_COUNT; svc++) {
        sys_fsm_event(&fsm, SYS_EV_ACK, svc);
    }
}

static void tick_at(int64_t uptime_ms)
{
    host_uptime_set(uptime_ms);
    sys_fsm_event(&fsm, SYS_EV_TICK, 0);
}

/** The cable in and the order of `$DWN,16` */
static void to_msc(void)
{
    sys_fsm_event(&fsm, SYS_EV_VBUS, 1);
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_MSC);
}

static void test_it_starts_in_partida_and_publishes_it(void)
{
    TEST_ASSERT_EQUAL(APP_SYS_BOOT, sys_fsm_state(&fsm));
    TEST_ASSERT_EQUAL_UINT(1U, npublished);
    TEST_ASSERT_EQUAL(APP_SYS_BOOT, published[0]);
}

static void test_ready_turns_it_on(void)
{
    to_on();

    TEST_ASSERT_EQUAL(APP_SYS_ON, sys_fsm_state(&fsm));
    TEST_ASSERT_EQUAL(APP_SYS_ON, published[npublished - 1U]);
}

static void test_the_menu_shutdown_waits_for_every_service(void)
{
    to_on();
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));

    for (int svc = 0; svc < (int)APP_SVC_COUNT - 1; svc++) {
        sys_fsm_event(&fsm, SYS_EV_ACK, svc);
    }
    TEST_ASSERT_EQUAL_UINT(0U, power_off_calls);

    sys_fsm_event(&fsm, SYS_EV_ACK, APP_SVC_COUNT - 1);
    TEST_ASSERT_EQUAL(APP_SYS_OFF, sys_fsm_state(&fsm));
    TEST_ASSERT_EQUAL_UINT(1U, power_off_calls);
    TEST_ASSERT_FALSE(power_off_vbus);
}

static void test_a_silent_service_holds_the_shutdown_5_seconds_at_most(void)
{
    to_on();
    host_uptime_set(10000);
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);

    tick_at(10000 + SYS_SHUTDOWN_TIMEOUT_MS - 1);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));

    tick_at(10000 + SYS_SHUTDOWN_TIMEOUT_MS);
    TEST_ASSERT_EQUAL(APP_SYS_OFF, sys_fsm_state(&fsm));
    TEST_ASSERT_EQUAL_UINT(1U, power_off_calls);
}

static void test_with_usb_power_it_goes_to_system_off(void)
{
    to_on();
    sys_fsm_event(&fsm, SYS_EV_VBUS, 1);
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);
    ack_all();

    TEST_ASSERT_TRUE(power_off_vbus);
}

static void test_15_minutes_without_a_location_turn_it_off(void)
{
    to_on();

    tick_at(1000 + LIMIT_MS);
    TEST_ASSERT_EQUAL(APP_SYS_ON, sys_fsm_state(&fsm));

    tick_at(1000 + LIMIT_MS + 1);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));
}

static void test_a_location_in_crs_keeps_it_on(void)
{
    to_on();
    host_uptime_set(1000 + (10 * 60 * 1000));
    sys_fsm_event(&fsm, SYS_EV_FIX, 0);

    tick_at(1000 + LIMIT_MS + 1);
    TEST_ASSERT_EQUAL(APP_SYS_ON, sys_fsm_state(&fsm));
}

static void test_the_dbg_screen_runs_the_crs_loop_and_pings_too(void)
{
    to_on();
    sys_fsm_event(&fsm, SYS_EV_MODE, APP_MODE_ID_DBG);
    host_uptime_set(1000 + (10 * 60 * 1000));
    sys_fsm_event(&fsm, SYS_EV_FIX, 0);

    tick_at(1000 + LIMIT_MS + 1);
    TEST_ASSERT_EQUAL(APP_SYS_ON, sys_fsm_state(&fsm));
}

/** A location after ten minutes in `mode`, then the tick past the limit */
static enum app_sys_state after_a_location(enum app_mode mode, bool from_the_pc)
{
    to_on();
    sys_fsm_event(&fsm, SYS_EV_MODE, mode);
    host_uptime_set(1000 + (10 * 60 * 1000));
    sys_fsm_event(&fsm, SYS_EV_FIX, from_the_pc ? 1 : 0);
    tick_at(1000 + LIMIT_MS + 1);

    return sys_fsm_state(&fsm);
}

static void test_in_zwift_the_location_of_the_pc_keeps_it_on(void)
{
    /* BoucleZwift runs the CRS loop, which pings at its end (BoucleCRS.cpp:197) */
    TEST_ASSERT_EQUAL(APP_SYS_ON, after_a_location(APP_MODE_ID_ZWIFT, true));
}

static void test_in_zwift_the_receiver_does_not_keep_it_on(void)
{
    /* the loop returns on any source but the PC (BoucleCRS.cpp:96) */
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, after_a_location(APP_MODE_ID_ZWIFT, false));
}

static void test_outdoors_the_pc_does_not_keep_it_on(void)
{
    /* and on the PC's anywhere else (BoucleCRS.cpp:84) */
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, after_a_location(APP_MODE_ID_CRS, true));
    setUp();
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, after_a_location(APP_MODE_ID_PRC, true));
    setUp();
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, after_a_location(APP_MODE_ID_FEC, true));
}

static void test_in_fec_only_the_trainer_keeps_it_on(void)
{
    to_on();
    sys_fsm_event(&fsm, SYS_EV_MODE, APP_MODE_ID_FEC);
    host_uptime_set(1000 + (10 * 60 * 1000));
    sys_fsm_event(&fsm, SYS_EV_FIX, 0);
    tick_at(1000 + LIMIT_MS + 1);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));

    setUp();
    to_on();
    sys_fsm_event(&fsm, SYS_EV_MODE, APP_MODE_ID_FEC);
    host_uptime_set(1000 + (10 * 60 * 1000));
    sys_fsm_event(&fsm, SYS_EV_TRAINER, 0);
    tick_at(1000 + LIMIT_MS + 1);
    TEST_ASSERT_EQUAL(APP_SYS_ON, sys_fsm_state(&fsm));
}

static void test_a_hold_keeps_it_on_in_every_mode(void)
{
    /* the alarm armed, a crash countdown, a transfer: no motion in any mode */
    static const enum app_mode modes[] = {APP_MODE_ID_CRS, APP_MODE_ID_FEC, APP_MODE_ID_ZWIFT};

    for (size_t i = 0U; i < (sizeof(modes) / sizeof(modes[0])); i++) {
        setUp();
        to_on();
        sys_fsm_event(&fsm, SYS_EV_MODE, modes[i]);
        host_uptime_set(1000 + (10 * 60 * 1000));
        sys_fsm_event(&fsm, SYS_EV_HOLD, 0);

        tick_at(1000 + LIMIT_MS + 1);
        TEST_ASSERT_EQUAL(APP_SYS_ON, sys_fsm_state(&fsm));
        /* the holds stop: 15 minutes from the last one */
        tick_at(1000 + (10 * 60 * 1000) + LIMIT_MS + 1);
        TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));
    }
}

static void test_a_hold_does_not_stop_a_shutdown_under_way(void)
{
    to_on();
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));

    sys_fsm_event(&fsm, SYS_EV_HOLD, 0);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));
    ack_all();
    TEST_ASSERT_EQUAL(APP_SYS_OFF, sys_fsm_state(&fsm));
}

static void test_the_trainer_does_not_count_in_crs(void)
{
    to_on();
    host_uptime_set(1000 + (10 * 60 * 1000));
    sys_fsm_event(&fsm, SYS_EV_TRAINER, 0);

    tick_at(1000 + LIMIT_MS + 1);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));
}

static void test_a_battery_at_its_end_shuts_down(void)
{
    to_on();
    sys_fsm_event(&fsm, SYS_EV_BATT_CRITICAL, 0);

    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));
}

static void test_msc_has_no_automatic_power_off_but_accepts_shutdown(void)
{
    to_on();
    to_msc();
    TEST_ASSERT_EQUAL(APP_SYS_MSC, sys_fsm_state(&fsm));

    tick_at(1000 + (2 * LIMIT_MS));
    TEST_ASSERT_EQUAL(APP_SYS_MSC, sys_fsm_state(&fsm));

    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));
}

static void test_without_the_cable_the_disk_stays_inside(void)
{
    to_on();
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_MSC);

    TEST_ASSERT_EQUAL(APP_SYS_ON, sys_fsm_state(&fsm));
    TEST_ASSERT_EQUAL_UINT(2U, npublished);

    /* the cable that comes and goes before the order changes nothing */
    sys_fsm_event(&fsm, SYS_EV_VBUS, 1);
    sys_fsm_event(&fsm, SYS_EV_VBUS, 0);
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_MSC);
    TEST_ASSERT_EQUAL(APP_SYS_ON, sys_fsm_state(&fsm));
}

static void test_the_cable_leaving_brings_the_card_back(void)
{
    to_on();
    to_msc();
    TEST_ASSERT_EQUAL(APP_SYS_MSC, sys_fsm_state(&fsm));

    /* the cable that shows up again, or a second order, keeps the disk out */
    sys_fsm_event(&fsm, SYS_EV_VBUS, 1);
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_MSC);
    TEST_ASSERT_EQUAL(APP_SYS_MSC, sys_fsm_state(&fsm));

    sys_fsm_event(&fsm, SYS_EV_VBUS, 0);
    TEST_ASSERT_EQUAL(APP_SYS_ON, sys_fsm_state(&fsm));
    TEST_ASSERT_EQUAL_UINT(4U, npublished);
    TEST_ASSERT_EQUAL(APP_SYS_BOOT, published[0]);
    TEST_ASSERT_EQUAL(APP_SYS_ON, published[1]);
    TEST_ASSERT_EQUAL(APP_SYS_MSC, published[2]);
    TEST_ASSERT_EQUAL(APP_SYS_ON, published[3]);
}

static void test_the_time_on_the_usb_does_not_count_for_the_power_off(void)
{
    to_on();
    to_msc();
    tick_at(1000 + (2 * LIMIT_MS));

    /* the 15 minutes start over when the card comes back */
    sys_fsm_event(&fsm, SYS_EV_VBUS, 0);
    tick_at(1000 + (3 * LIMIT_MS));
    TEST_ASSERT_EQUAL(APP_SYS_ON, sys_fsm_state(&fsm));

    tick_at(1000 + (3 * LIMIT_MS) + 1);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));
}

static void test_a_shutdown_on_the_usb_keeps_the_charger(void)
{
    to_on();
    to_msc();
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);
    ack_all();

    TEST_ASSERT_EQUAL(APP_SYS_OFF, sys_fsm_state(&fsm));
    TEST_ASSERT_TRUE(power_off_vbus);
}

static void test_a_shutdown_during_the_boot_is_taken(void)
{
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);

    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));
}

static void test_commands_during_the_shutdown_do_not_restart_its_clock(void)
{
    to_on();
    host_uptime_set(10000);
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);

    host_uptime_set(13000);
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_MSC);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));

    tick_at(10000 + SYS_SHUTDOWN_TIMEOUT_MS);
    TEST_ASSERT_EQUAL(APP_SYS_OFF, sys_fsm_state(&fsm));
}

static void test_only_the_services_of_the_mask_are_awaited(void)
{
    sys_fsm_init(&fsm, &ops, (1U << APP_SVC_MODEL) | (1U << APP_SVC_STORAGE));
    to_on();
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);

    sys_fsm_event(&fsm, SYS_EV_ACK, APP_SVC_GNSS);
    sys_fsm_event(&fsm, SYS_EV_ACK, APP_SVC_MODEL);
    sys_fsm_event(&fsm, SYS_EV_ACK, APP_SVC_MODEL);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));

    sys_fsm_event(&fsm, SYS_EV_ACK, APP_SVC_STORAGE);
    TEST_ASSERT_EQUAL(APP_SYS_OFF, sys_fsm_state(&fsm));
}

static void test_the_power_goes_once_even_if_the_machine_keeps_running(void)
{
    to_on();
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);
    ack_all();
    tick_at(100000);
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);

    TEST_ASSERT_EQUAL_UINT(1U, power_off_calls);
    TEST_ASSERT_EQUAL(APP_SYS_OFF, sys_fsm_state(&fsm));
}

static void test_the_power_key_shuts_down_and_waits_for_every_service(void)
{
    to_on();
    sys_fsm_event(&fsm, SYS_EV_POWER_KEY, 0);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));
    TEST_ASSERT_EQUAL_UINT(0U, power_off_calls);

    ack_all();
    TEST_ASSERT_EQUAL(APP_SYS_OFF, sys_fsm_state(&fsm));
    TEST_ASSERT_EQUAL_UINT(1U, power_off_calls);
    TEST_ASSERT_FALSE(power_off_vbus);
}

static void test_the_power_key_is_taken_during_the_boot_and_in_msc(void)
{
    sys_fsm_event(&fsm, SYS_EV_POWER_KEY, 0);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));

    sys_fsm_init(&fsm, &ops, ALL_SVC);
    to_on();
    to_msc();
    TEST_ASSERT_EQUAL(APP_SYS_MSC, sys_fsm_state(&fsm));
    sys_fsm_event(&fsm, SYS_EV_POWER_KEY, 0);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));
}

static void test_the_power_key_during_the_shutdown_does_not_restart_its_clock(void)
{
    to_on();
    host_uptime_set(10000);
    sys_fsm_event(&fsm, SYS_EV_CMD, APP_CMD_SHUTDOWN);

    host_uptime_set(13000);
    sys_fsm_event(&fsm, SYS_EV_POWER_KEY, 0);
    TEST_ASSERT_EQUAL(APP_SYS_SHUTDOWN, sys_fsm_state(&fsm));

    tick_at(10000 + SYS_SHUTDOWN_TIMEOUT_MS);
    TEST_ASSERT_EQUAL(APP_SYS_OFF, sys_fsm_state(&fsm));
    sys_fsm_event(&fsm, SYS_EV_POWER_KEY, 0);
    TEST_ASSERT_EQUAL_UINT(1U, power_off_calls);
}

static void test_the_tick_goes_by_the_clock(void)
{
    /* a tick a second, whatever comes through the inbox in between */
    TEST_ASSERT_EQUAL_UINT32(SYS_FSM_TICK_MS, sys_fsm_tick_wait_ms(5000U, 5000U));
    TEST_ASSERT_EQUAL_UINT32(1U, sys_fsm_tick_wait_ms(5999U, 5000U));
    TEST_ASSERT_EQUAL_UINT32(0U, sys_fsm_tick_wait_ms(6000U, 5000U));
    /* late: due at once, not a second later */
    TEST_ASSERT_EQUAL_UINT32(0U, sys_fsm_tick_wait_ms(9000U, 5000U));
    /* across the wrap of the 32-bit uptime, after 49.7 days */
    TEST_ASSERT_EQUAL_UINT32(500U, sys_fsm_tick_wait_ms(0x100U, 0xFFFFFF0CU));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_it_starts_in_partida_and_publishes_it);
    RUN_TEST(test_ready_turns_it_on);
    RUN_TEST(test_the_menu_shutdown_waits_for_every_service);
    RUN_TEST(test_a_silent_service_holds_the_shutdown_5_seconds_at_most);
    RUN_TEST(test_with_usb_power_it_goes_to_system_off);
    RUN_TEST(test_15_minutes_without_a_location_turn_it_off);
    RUN_TEST(test_a_location_in_crs_keeps_it_on);
    RUN_TEST(test_the_dbg_screen_runs_the_crs_loop_and_pings_too);
    RUN_TEST(test_in_fec_only_the_trainer_keeps_it_on);
    RUN_TEST(test_in_zwift_the_location_of_the_pc_keeps_it_on);
    RUN_TEST(test_in_zwift_the_receiver_does_not_keep_it_on);
    RUN_TEST(test_outdoors_the_pc_does_not_keep_it_on);
    RUN_TEST(test_a_hold_keeps_it_on_in_every_mode);
    RUN_TEST(test_a_hold_does_not_stop_a_shutdown_under_way);
    RUN_TEST(test_the_trainer_does_not_count_in_crs);
    RUN_TEST(test_a_battery_at_its_end_shuts_down);
    RUN_TEST(test_msc_has_no_automatic_power_off_but_accepts_shutdown);
    RUN_TEST(test_without_the_cable_the_disk_stays_inside);
    RUN_TEST(test_the_cable_leaving_brings_the_card_back);
    RUN_TEST(test_the_time_on_the_usb_does_not_count_for_the_power_off);
    RUN_TEST(test_a_shutdown_on_the_usb_keeps_the_charger);
    RUN_TEST(test_a_shutdown_during_the_boot_is_taken);
    RUN_TEST(test_commands_during_the_shutdown_do_not_restart_its_clock);
    RUN_TEST(test_only_the_services_of_the_mask_are_awaited);
    RUN_TEST(test_the_power_goes_once_even_if_the_machine_keeps_running);
    RUN_TEST(test_the_power_key_shuts_down_and_waits_for_every_service);
    RUN_TEST(test_the_power_key_is_taken_during_the_boot_and_in_msc);
    RUN_TEST(test_the_power_key_during_the_shutdown_does_not_restart_its_clock);
    RUN_TEST(test_the_tick_goes_by_the_clock);
    return UNITY_END();
}
