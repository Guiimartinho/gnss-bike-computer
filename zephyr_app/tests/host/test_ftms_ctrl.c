/**
 * @file test_ftms_ctrl.c
 * @brief The control of a trainer through the FTMS control point (src/model/ftms_ctrl.c)
 *
 * Until 2026-12-11 the client wrote each command as it came: no
 * indications on the control point and no Request Control, so a trainer
 * that follows FTMS 1.0 answered every target power with ATT 0xFD
 * (4.16.3), and a second command could go over a first still in the air.
 * `test_a_target_waits_for_the_control` is the order the trainer needs;
 * the others are the rules of the machine, one each: a procedure at a
 * time, the newest command, the answer that never comes, the refusals,
 * the new link, the callback of an old link, 0 W, the missing buffer.
 *
 * The bytes are built by hand from Table 4.15 of the specification.
 */

#include <stdint.h>

#include "unity.h"

#include "model/ftms_ctrl.h"

static struct ftms_ctrl c;
static uint32_t now;
static uint32_t wait;
static uint8_t late;

static const uint8_t REQ[] = {FTMS_OP_REQUEST_CONTROL};
static const uint8_t T200[] = {FTMS_OP_SET_TARGET_POWER, 200U, 0U};

void setUp(void)
{
    ftms_ctrl_init(&c);
    now = 1000U;
}

void tearDown(void) {}

static enum ftms_ctrl_act next(void)
{
    return ftms_ctrl_next(&c, now, &wait, &late);
}

static void target_bytes(uint8_t *out, uint16_t w)
{
    out[0] = FTMS_OP_SET_TARGET_POWER;
    out[1] = (uint8_t)(w & 0xFFU);
    out[2] = (uint8_t)(w >> 8);
}

/** The write the machine asks for now is this one */
static void expect_write(const uint8_t *cmd, uint8_t len)
{
    TEST_ASSERT_EQUAL_INT(FTMS_CTRL_WRITE, next());
    TEST_ASSERT_EQUAL_UINT8(len, c.wire_len);
    TEST_ASSERT_EQUAL_HEX8_ARRAY(cmd, c.wire, len);
}

static void expect_target(uint16_t w)
{
    uint8_t cmd[3];

    target_bytes(cmd, w);
    expect_write(cmd, 3U);
}

static void expect_idle(uint32_t wait_ms)
{
    TEST_ASSERT_EQUAL_INT(FTMS_CTRL_IDLE, next());
    TEST_ASSERT_EQUAL_UINT32(wait_ms, wait);
}

static void answer(uint8_t op, uint8_t result)
{
    const uint8_t ind[] = {FTMS_OP_RESPONSE, op, result};

    TEST_ASSERT_EQUAL_INT(result, ftms_ctrl_answer(&c, ind, sizeof(ind), now));
}

/** The write in the air started, and the trainer answered it with success */
static void done(void)
{
    uint8_t op = c.wire[0];

    TEST_ASSERT_FALSE(ftms_ctrl_written(&c, 0U, now));
    answer(op, FTMS_RESULT_SUCCESS);
}

/** A trainer linked, its bike data and its control point subscribed */
static void link_ready(void)
{
    ftms_ctrl_link_up(&c);
    ftms_ctrl_data_subscribed(&c);
    TEST_ASSERT_EQUAL_INT(FTMS_CTRL_SUBSCRIBE, next());
    ftms_ctrl_indications(&c, true);
}

/** The control asked for, for the command that waits, and granted */
static void take_control(void)
{
    expect_write(REQ, 1U);
    done();
}

void test_a_target_waits_for_the_control(void)
{
    link_ready();
    TEST_ASSERT_TRUE(ftms_ctrl_target(&c, 200U));

    /* the control first: the target alone would be refused */
    expect_write(REQ, 1U);
    TEST_ASSERT_FALSE(ftms_ctrl_written(&c, 0U, now));
    expect_idle(FTMS_CTRL_ANSWER_MS);
    answer(FTMS_OP_REQUEST_CONTROL, FTMS_RESULT_SUCCESS);

    expect_write(T200, 3U);
}

void test_nothing_goes_before_the_indications(void)
{
    ftms_ctrl_link_up(&c);
    (void)ftms_ctrl_target(&c, 200U);
    expect_idle(0U);

    ftms_ctrl_data_subscribed(&c);
    TEST_ASSERT_EQUAL_INT(FTMS_CTRL_SUBSCRIBE, next());
    expect_idle(0U);    /* asked once, until they are on */

    ftms_ctrl_indications(&c, true);
    expect_write(REQ, 1U);
}

void test_one_procedure_at_a_time(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);
    TEST_ASSERT_FALSE(ftms_ctrl_written(&c, 0U, now));

    now += 1000U;
    (void)ftms_ctrl_target(&c, 250U);
    expect_idle(FTMS_CTRL_ANSWER_MS - 1000U);

    answer(FTMS_OP_SET_TARGET_POWER, FTMS_RESULT_SUCCESS);
    expect_target(250U);
}

void test_a_write_in_the_air_holds_the_next(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);

    (void)ftms_ctrl_target(&c, 230U);
    expect_idle(0U);    /* its callback asks again */

    done();
    expect_target(230U);
}

void test_only_the_newest_command_waits(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);
    TEST_ASSERT_FALSE(ftms_ctrl_written(&c, 0U, now));

    (void)ftms_ctrl_target(&c, 210U);
    (void)ftms_ctrl_target(&c, 220U);
    answer(FTMS_OP_SET_TARGET_POWER, FTMS_RESULT_SUCCESS);

    expect_target(220U);
    done();
    expect_idle(0U);
}

void test_a_silent_trainer_does_not_stall_the_commands(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);
    TEST_ASSERT_FALSE(ftms_ctrl_written(&c, 0U, now));
    (void)ftms_ctrl_target(&c, 260U);

    now += FTMS_CTRL_ANSWER_MS - 1U;
    expect_idle(1U);
    TEST_ASSERT_EQUAL_HEX8(FTMS_CTRL_OP_NONE, late);

    now += 1U;
    expect_target(260U);
    TEST_ASSERT_EQUAL_HEX8(FTMS_OP_SET_TARGET_POWER, late);
}

void test_a_refused_control_is_asked_again_after_the_wait(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    expect_write(REQ, 1U);
    TEST_ASSERT_FALSE(ftms_ctrl_written(&c, 0U, now));
    answer(FTMS_OP_REQUEST_CONTROL, 0x04U);    /* Operation Failed */
    TEST_ASSERT_FALSE(c.granted);

    expect_idle(FTMS_CTRL_REFUSED_MS);
    now += FTMS_CTRL_REFUSED_MS - 1U;
    expect_idle(1U);

    now += 1U;
    expect_write(REQ, 1U);
    done();
    expect_write(T200, 3U);
}

void test_a_write_the_trainer_refuses_goes_again(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);

    /* Procedure Already In Progress: not started, so not queued in the trainer */
    TEST_ASSERT_TRUE(ftms_ctrl_written(&c, 0xFEU, now));
    expect_idle(FTMS_CTRL_REFUSED_MS);

    now += FTMS_CTRL_REFUSED_MS;
    expect_write(T200, 3U);
}

void test_a_newer_command_beats_a_refused_one(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);
    (void)ftms_ctrl_target(&c, 240U);
    TEST_ASSERT_TRUE(ftms_ctrl_written(&c, 0xFEU, now));

    now += FTMS_CTRL_REFUSED_MS;
    expect_target(240U);
    done();
    expect_idle(0U);
}

void test_a_refused_request_control_is_asked_again(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    expect_write(REQ, 1U);
    TEST_ASSERT_TRUE(ftms_ctrl_written(&c, 0xFDU, now));

    expect_idle(FTMS_CTRL_REFUSED_MS);
    now += FTMS_CTRL_REFUSED_MS;
    take_control();
    expect_write(T200, 3U);
}

void test_a_refused_request_control_is_no_command(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    expect_write(REQ, 1U);
    (void)ftms_ctrl_target(&c, 0U);     /* the workout ended with the control asked for */
    TEST_ASSERT_TRUE(ftms_ctrl_written(&c, 0xFDU, now));

    /* nothing waits: no Request Control goes again, as a command or not */
    now += FTMS_CTRL_REFUSED_MS;
    expect_idle(0U);
}

void test_a_lost_control_is_taken_back_for_the_setting(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);
    TEST_ASSERT_FALSE(ftms_ctrl_written(&c, 0U, now));
    answer(FTMS_OP_SET_TARGET_POWER, FTMS_RESULT_NOT_PERMITTED);
    TEST_ASSERT_FALSE(c.granted);

    expect_idle(FTMS_CTRL_REFUSED_MS);
    now += FTMS_CTRL_REFUSED_MS;
    take_control();
    expect_write(T200, 3U);
}

void test_a_new_link_sends_the_setting_again(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);
    done();

    ftms_ctrl_link_down(&c);
    expect_idle(0U);

    /* the control went with the link: asked again, then the setting */
    link_ready();
    take_control();
    expect_write(T200, 3U);
}

void test_the_callback_of_an_old_link_only_frees_its_buffer(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);

    ftms_ctrl_link_down(&c);
    ftms_ctrl_link_up(&c);
    ftms_ctrl_data_subscribed(&c);
    expect_idle(0U);    /* the old write still holds the buffer */

    TEST_ASSERT_FALSE(ftms_ctrl_written(&c, 0x0EU, now));
    TEST_ASSERT_EQUAL_INT(FTMS_CTRL_SUBSCRIBE, next());
    ftms_ctrl_indications(&c, true);

    /* nothing was refused on this link: no wait */
    expect_write(REQ, 1U);
}

void test_zero_watts_without_the_control_asks_for_none(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    expect_write(REQ, 1U);

    (void)ftms_ctrl_target(&c, 0U);
    done();
    expect_idle(0U);    /* the 200 W not sent yet is dropped */

    ftms_ctrl_link_down(&c);
    link_ready();
    expect_idle(0U);    /* and nothing to set on the next link */
}

void test_zero_watts_with_the_control_goes_at_once(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);
    done();

    (void)ftms_ctrl_target(&c, 0U);
    expect_target(0U);
    done();

    ftms_ctrl_link_down(&c);
    link_ready();
    expect_idle(0U);
}

void test_a_command_of_a_moment_goes_only_on_a_link(void)
{
    const uint8_t stop[] = {FTMS_OP_STOP, 0x01U};

    TEST_ASSERT_FALSE(ftms_ctrl_put(&c, stop, sizeof(stop), false));
    link_ready();
    expect_idle(0U);

    TEST_ASSERT_TRUE(ftms_ctrl_put(&c, stop, sizeof(stop), false));
    take_control();
    expect_write(stop, sizeof(stop));
}

void test_a_setting_waits_for_the_first_link(void)
{
    TEST_ASSERT_FALSE(ftms_ctrl_target(&c, 200U));
    expect_idle(0U);

    link_ready();
    take_control();
    expect_write(T200, 3U);
}

void test_a_subscription_without_a_buffer_is_asked_again(void)
{
    ftms_ctrl_link_up(&c);
    ftms_ctrl_data_subscribed(&c);
    TEST_ASSERT_EQUAL_INT(FTMS_CTRL_SUBSCRIBE, next());
    ftms_ctrl_sub_no_buf(&c);
    TEST_ASSERT_EQUAL_INT(FTMS_CTRL_SUBSCRIBE, next());

    ftms_ctrl_link_down(&c);
    ftms_ctrl_sub_no_buf(&c);   /* of the old link */
    ftms_ctrl_link_up(&c);
    expect_idle(0U);            /* the new link subscribes after its own data */
}

void test_a_write_without_a_buffer_goes_again_at_once(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);

    ftms_ctrl_not_sent(&c, true, now);
    expect_write(T200, 3U);

    ftms_ctrl_not_sent(&c, false, now);
    expect_idle(FTMS_CTRL_REFUSED_MS);
    now += FTMS_CTRL_REFUSED_MS;
    expect_write(T200, 3U);
}

void test_the_target_is_a_sint16(void)
{
    const uint8_t tmax[] = {FTMS_OP_SET_TARGET_POWER, 0xFFU, 0x7FU};

    link_ready();
    (void)ftms_ctrl_target(&c, 40000U);
    take_control();
    expect_write(tmax, sizeof(tmax));
}

void test_other_indications_are_no_answer(void)
{
    const uint8_t not_response[] = {FTMS_OP_SET_TARGET_POWER, FTMS_OP_REQUEST_CONTROL,
                                    FTMS_RESULT_SUCCESS};
    const uint8_t short_one[] = {FTMS_OP_RESPONSE, FTMS_OP_REQUEST_CONTROL};

    link_ready();
    TEST_ASSERT_EQUAL_INT(-1, ftms_ctrl_answer(&c, not_response, sizeof(not_response), now));
    TEST_ASSERT_EQUAL_INT(-1, ftms_ctrl_answer(&c, short_one, sizeof(short_one), now));
    TEST_ASSERT_EQUAL_INT(-1, ftms_ctrl_answer(&c, NULL, 3U, now));
    TEST_ASSERT_FALSE(c.granted);
}

void test_indications_turned_off_stop_the_writes(void)
{
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);
    done();

    ftms_ctrl_indications(&c, false);
    (void)ftms_ctrl_target(&c, 300U);
    expect_idle(0U);
}

void test_the_waits_survive_the_wrap_of_the_clock(void)
{
    now = 0xFFFFFF00U;
    link_ready();
    (void)ftms_ctrl_target(&c, 200U);
    take_control();
    expect_write(T200, 3U);
    TEST_ASSERT_FALSE(ftms_ctrl_written(&c, 0U, now));

    now += 1000U;   /* past zero */
    (void)ftms_ctrl_target(&c, 300U);
    expect_idle(FTMS_CTRL_ANSWER_MS - 1000U);

    now += FTMS_CTRL_ANSWER_MS - 1000U;
    expect_target(300U);
    TEST_ASSERT_EQUAL_HEX8(FTMS_OP_SET_TARGET_POWER, late);
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_a_target_waits_for_the_control);
    RUN_TEST(test_nothing_goes_before_the_indications);
    RUN_TEST(test_one_procedure_at_a_time);
    RUN_TEST(test_a_write_in_the_air_holds_the_next);
    RUN_TEST(test_only_the_newest_command_waits);
    RUN_TEST(test_a_silent_trainer_does_not_stall_the_commands);
    RUN_TEST(test_a_refused_control_is_asked_again_after_the_wait);
    RUN_TEST(test_a_write_the_trainer_refuses_goes_again);
    RUN_TEST(test_a_newer_command_beats_a_refused_one);
    RUN_TEST(test_a_refused_request_control_is_asked_again);
    RUN_TEST(test_a_refused_request_control_is_no_command);
    RUN_TEST(test_a_lost_control_is_taken_back_for_the_setting);
    RUN_TEST(test_a_new_link_sends_the_setting_again);
    RUN_TEST(test_the_callback_of_an_old_link_only_frees_its_buffer);
    RUN_TEST(test_zero_watts_without_the_control_asks_for_none);
    RUN_TEST(test_zero_watts_with_the_control_goes_at_once);
    RUN_TEST(test_a_command_of_a_moment_goes_only_on_a_link);
    RUN_TEST(test_a_setting_waits_for_the_first_link);
    RUN_TEST(test_a_subscription_without_a_buffer_is_asked_again);
    RUN_TEST(test_a_write_without_a_buffer_goes_again_at_once);
    RUN_TEST(test_the_target_is_a_sint16);
    RUN_TEST(test_other_indications_are_no_answer);
    RUN_TEST(test_indications_turned_off_stop_the_writes);
    RUN_TEST(test_the_waits_survive_the_wrap_of_the_clock);

    return UNITY_END();
}
