# -*- coding: utf-8 -*-
"""
Stability_04 信息
================================================================
文档步骤：
  1. 打开 messaging      2. 验证点：是否进入 messaging
  3. 新建一条短信        4. 选择预置的联系人
  5. 输入短信内容        6. 发送短信
  7. 验证：短信是否发送成功  8. 返回主界面
循环次数：10

注意：发送短信需要插入 SIM 卡，默认由 config.SKIP_REQUIRE_SIM 跳过。
"""
import config

from tests._support import SIM_REQUIRED, case, skip_on_missing_env


@case("Stability_04")
@SIM_REQUIRED
@skip_on_missing_env
def test_send_sms(iteration, page):
    from pages.messaging_page import MessagingPage

    messaging = MessagingPage(page.driver, page.adb, page.artifact_dir)
    messaging.log.info("Stability_04 信息  第 %d 次循环", iteration)

    # ---- 步骤 1-2：打开 messaging 并验证 ----
    messaging.open()
    if not messaging.exists("messaging.start_chat_fab", timeout=config.EXPLICIT_WAIT):
        raise AssertionError("没有进入 messaging 界面")
    messaging.log.info("检查点通过：已进入 messaging")

    # ---- 步骤 3：新建一条短信 ----
    messaging.start_new_chat()

    # ---- 步骤 4：选择预置的联系人 ----
    messaging.pick_recipient(contact_name=config.TEST_CONTACT_NAME)

    # ---- 步骤 5-6：输入内容并发送 ----
    text = "%s #%d" % (config.TEST_SMS_TEXT, iteration)
    messaging.type_message(text)
    if not messaging.send():
        raise AssertionError("没有找到发送按钮，短信未发出")

    # ---- 步骤 7：验证发送成功 ----
    messaging.verify_message_sent(text)
    messaging.log.info("检查点通过：短信发送成功")

    # ---- 步骤 8：返回主界面 ----
    messaging.exit_to_home()
