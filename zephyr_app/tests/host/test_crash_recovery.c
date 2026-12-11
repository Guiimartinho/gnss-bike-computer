/**
 * @file test_crash_recovery.c
 * @brief Recovery of a ride after a reset (src/model/crash_recovery.c)
 *
 * The FDIR of the legacy (`legacy/source/model/Attitude.cpp:393-417` and
 * `:480-481`) keeps the ride in memory that the reset does not clear,
 * protected by a CRC-8, and takes it back when the sea level reference
 * appears, only if the block carries the same date. Then it clears the
 * block, so one reset restores once.
 *
 * Three defects died here. The CRC covered its own field, so it never
 * matched what it protected. `crash_recovery_has_data()` asked for a
 * logged fault, which a reset by the watchdog or a flat battery does not
 * leave. And the block the restore read was the **live** one, which the
 * ride under way rewrites every 15 m: by the time the sea level reference
 * appeared, a minute or two in, the new ride had overwritten the old one
 * and what came back was the ride that was already running. The legacy
 * reads the live block at that late moment too and has the same hole.
 *
 * So the block is now copied at boot, inside `crash_recovery_init()`, and
 * what the module answers with is that copy. `reboot()` below is what a
 * reset looks like from here: the retained block survives, and the init
 * runs again.
 */

#include <stddef.h>

#include <zephyr/drivers/hwinfo.h>

#include "unity.h"

#include "model/crash_recovery.h"
#include "support/host_kernel.h"

static loc_data_t loc;
static date_data_t date;

void setUp(void)
{
    (void)crash_recovery_init();
    crash_recovery_clear_saved_state();

    loc = (loc_data_t){.lat = 48.6921f, .lon = 6.1844f, .alt = 202.0f, .speed = 28.0f};
    date = (date_data_t){.date = 190926U, .secj = 52507U};
}

void tearDown(void) {}

/** A reset: the retained block survives it, and the init runs again */
static void reboot(void)
{
    (void)crash_recovery_init();
}

static void test_a_fresh_start_has_nothing_to_restore(void)
{
    TEST_ASSERT_FALSE(crash_recovery_has_data());
}

static void test_a_saved_ride_comes_back_whole(void)
{
    crash_recovery_save_state(&loc, &date, 12345.5f, 678.25f, 4321U, 2500U, 1U);
    reboot();

    TEST_ASSERT_TRUE(crash_recovery_has_data());

    saved_data_t saved;

    TEST_ASSERT_TRUE(crash_recovery_get_saved_state(&saved));
    TEST_ASSERT_EQUAL_FLOAT(12345.5f, saved.dist);
    TEST_ASSERT_EQUAL_FLOAT(678.25f, saved.climb);
    TEST_ASSERT_EQUAL_UINT16(4321U, saved.nbpts);
    TEST_ASSERT_EQUAL_UINT16(2500U, saved.nbsec_act);
    TEST_ASSERT_EQUAL_UINT8(1U, saved.pr);
    TEST_ASSERT_EQUAL_UINT32(190926U, saved.date.date);
    TEST_ASSERT_EQUAL_FLOAT(48.6921f, saved.loc.lat);
}

static void test_a_saved_ride_does_not_need_a_logged_fault(void)
{
    /* a reset by the watchdog leaves no fault behind, and the ride must survive */
    crash_recovery_save_state(&loc, &date, 900.0f, 30.0f, 100U, 60U, 0U);
    crash_recovery_clear(); /* clears the fault, not the ride */
    reboot();

    TEST_ASSERT_TRUE(crash_recovery_has_data());
}

static void test_a_changed_byte_breaks_the_check(void)
{
    crash_recovery_save_state(&loc, &date, 900.0f, 30.0f, 100U, 60U, 0U);
    reboot();

    saved_data_t saved;

    TEST_ASSERT_TRUE(crash_recovery_get_saved_state(&saved));

    /* the same block with another distance no longer matches its CRC */
    saved.dist = 1000.0f;
    TEST_ASSERT_NOT_EQUAL_UINT8(saved.crc,
                                crash_recovery_crc8((const uint8_t *)&saved,
                                                    offsetof(saved_data_t, crc)));
}

static void test_clearing_the_block_leaves_nothing_to_restore(void)
{
    crash_recovery_save_state(&loc, &date, 900.0f, 30.0f, 100U, 60U, 0U);
    crash_recovery_clear_saved_state();
    reboot();

    /* a block of zeros has a CRC of zero: the sentinel has to say no */
    TEST_ASSERT_FALSE(crash_recovery_has_data());
}

static void test_the_ride_under_way_does_not_overwrite_the_one_being_restored(void)
{
    /*
     * The defect this file now guards. After the reset the model rides on,
     * and from 25 m of movement it saves its own state every 15 m — long
     * before the restore, which waits for the sea level reference. The
     * block that comes back has to be the one from before the reset.
     */
    crash_recovery_save_state(&loc, &date, 12345.0f, 456.0f, 900U, 800U, 0U);
    reboot();

    /* the new ride, writing over the live block again and again */
    for (unsigned int i = 1U; i <= 12U; i++) {
        crash_recovery_save_state(&loc, &date, (float)i * 15.0f, 0.0f,
                                  (uint16_t)i, (uint16_t)i, 0U);
    }

    saved_data_t saved;

    TEST_ASSERT_TRUE(crash_recovery_has_data());
    TEST_ASSERT_TRUE(crash_recovery_get_saved_state(&saved));
    TEST_ASSERT_EQUAL_FLOAT(12345.0f, saved.dist);
    TEST_ASSERT_EQUAL_UINT16(800U, saved.nbsec_act);
}

static void test_a_ride_is_restored_once(void)
{
    crash_recovery_save_state(&loc, &date, 900.0f, 30.0f, 100U, 60U, 0U);
    reboot();
    TEST_ASSERT_TRUE(crash_recovery_has_data());

    /* the model took it and said so */
    crash_recovery_clear_saved_state();
    TEST_ASSERT_FALSE(crash_recovery_has_data());
}

static void test_saving_twice_keeps_the_last_ride(void)
{
    crash_recovery_save_state(&loc, &date, 100.0f, 10.0f, 10U, 5U, 0U);
    crash_recovery_save_state(&loc, &date, 200.0f, 20.0f, 20U, 10U, 0U);
    reboot();

    saved_data_t saved;

    TEST_ASSERT_TRUE(crash_recovery_get_saved_state(&saved));
    TEST_ASSERT_EQUAL_FLOAT(200.0f, saved.dist);
}

static void test_each_cause_of_a_reset_is_named(void)
{
    /* the order of the checks decides when the chip reports two causes */
    static const struct {
        uint32_t cause;
        reset_reason_t reason;
    } cases[] = {
        {RESET_PIN, RESET_REASON_PIN},
        {RESET_WATCHDOG, RESET_REASON_WATCHDOG},
        {RESET_SOFTWARE, RESET_REASON_SOFTWARE},
        {RESET_CPU_LOCKUP, RESET_REASON_LOCKUP},
        {0U, RESET_REASON_POWER_ON},
        {RESET_DEBUG, RESET_REASON_UNKNOWN},
        {RESET_PIN | RESET_WATCHDOG, RESET_REASON_PIN},
        {RESET_WATCHDOG | RESET_SOFTWARE, RESET_REASON_WATCHDOG},
        {RESET_SOFTWARE | RESET_CPU_LOCKUP, RESET_REASON_SOFTWARE},
    };

    for (size_t i = 0U; i < (sizeof(cases) / sizeof(cases[0])); i++) {
        host_reset_cause_set(cases[i].cause);
        reboot();
        TEST_ASSERT_EQUAL_INT_MESSAGE(cases[i].reason, crash_recovery_get_reset_reason(),
                                      "cause");
    }
}

static void test_the_cause_is_read_once_and_kept(void)
{
    /*
     * The read clears the register, so a second read in the same boot
     * finds nothing: the module answers with the copy it took, however
     * often it is asked.
     */
    host_reset_cause_set(RESET_WATCHDOG);
    reboot();

    uint32_t left = 0xFFFFFFFFU;

    TEST_ASSERT_EQUAL_INT(0, hwinfo_get_reset_cause(&left));
    TEST_ASSERT_EQUAL_UINT32(0U, left);
    TEST_ASSERT_EQUAL_INT(RESET_REASON_WATCHDOG, crash_recovery_get_reset_reason());
    TEST_ASSERT_EQUAL_INT(RESET_REASON_WATCHDOG, crash_recovery_get_reset_reason());
}

static void test_each_boot_counts_once(void)
{
    uint32_t boots = crash_recovery_get_reset_count();

    reboot();
    TEST_ASSERT_EQUAL_UINT32(boots + 1U, crash_recovery_get_reset_count());
    reboot();
    TEST_ASSERT_EQUAL_UINT32(boots + 2U, crash_recovery_get_reset_count());
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_a_fresh_start_has_nothing_to_restore);
    RUN_TEST(test_a_saved_ride_comes_back_whole);
    RUN_TEST(test_a_saved_ride_does_not_need_a_logged_fault);
    RUN_TEST(test_a_changed_byte_breaks_the_check);
    RUN_TEST(test_clearing_the_block_leaves_nothing_to_restore);
    RUN_TEST(test_the_ride_under_way_does_not_overwrite_the_one_being_restored);
    RUN_TEST(test_a_ride_is_restored_once);
    RUN_TEST(test_saving_twice_keeps_the_last_ride);
    RUN_TEST(test_each_cause_of_a_reset_is_named);
    RUN_TEST(test_the_cause_is_read_once_and_kept);
    RUN_TEST(test_each_boot_counts_once);

    return UNITY_END();
}
