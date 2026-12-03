# -*- coding: utf-8 -*-
"""
Stability_01 联系人
================================================================
文档步骤：
  1. 打开联系人
  2. 验证点：是否进入联系人
  3. 新建联系人选择存储在手机中，输入姓名、电话号码
  4. 拨打联系人电话
  5. 删除联系人
  6. 新建联系人存储在账号/SIM 卡中，重复步骤 3-5
  7. 退出联系人
循环次数：20
"""
import config

from tests._support import case, skip_on_missing_env


@case("Stability_01")
@skip_on_missing_env
def test_contacts(iteration, page):
    """联系人：新建 -> 拨号 -> 删除，手机与账号存储各做一遍。"""
    from pages.contacts_page import ContactsPage

    contacts = ContactsPage(page.driver, page.adb, page.artifact_dir)
    contacts.log.info("=" * 60)
    contacts.log.info("Stability_01 联系人  第 %d 次循环", iteration)

    # ---- 步骤 1-2：打开联系人并验证 ----
    contacts.open()
    contacts.log.info("已进入联系人界面")

    for storage, name in (("phone", config.TEST_CONTACT_NAME),
                          ("account", config.TEST_CONTACT_NAME_2)):
        # ---- 步骤 3：新建联系人 ----
        contacts.ensure_list()
        contacts.create_contact(name=name, phone=config.TEST_CONTACT_PHONE,
                                save_to=storage)
        contacts.ensure_list()
        # 检查点 1：验证新建联系人成功
        contacts.verify_created(name)
        contacts.log.info("联系人已创建成功: %s（存储位置: %s）", name, storage)

        # ---- 步骤 4：拨打联系人电话 ----
        # 通话需要电话能力（SIM 卡），按 config.SKIP_REQUIRE_SIM 决定是否执行
        if config.SKIP_REQUIRE_SIM:
            contacts.log.info("跳过步骤 4 拨号（config.SKIP_REQUIRE_SIM=True）")
        else:
            contacts.call_contact(name, required=True)
            from pages.dialer_page import DialerPage
            dialer = DialerPage(page.driver, page.adb, page.artifact_dir)
            if dialer.wait_in_call(timeout=15):
                dialer.hold_call(config.duration("call_hold_short"))
                dialer.end_call()

        # ---- 步骤 5：删除联系人 ----
        contacts.ensure_list()
        contacts.delete_contact(name)
        contacts.verify_deleted(name)
        contacts.log.info("联系人已删除: %s", name)

    # ---- 步骤 7：退出联系人，回到主界面 ----
    contacts.exit_to_home()
    if not page.is_home():
        contacts.log.warning("退出后未确认回到桌面")
