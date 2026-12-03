# -*- coding: utf-8 -*-
"""
信息页面  com.google.android.apps.messaging
对应用例：Stability_04 信息
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("messaging")


class MessagingPage(BasePage):
    MARKER = "messaging.start_chat_fab"

    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("messaging")
        self.dismiss_popups(rounds=2)
        return self

    # ------------------------------------------------------------
    # 新建会话
    # ------------------------------------------------------------
    def start_new_chat(self):
        """点击"开始聊天"。"""
        ok = self.tap("messaging.start_chat_fab", timeout=config.EXPLICIT_WAIT, required=False)
        if not ok:
            self.tap_by_text(*locators.T("开始聊天", "Start chat"), required=False)
        self.sleep(config.PAGE_SETTLE_WAIT)
        self.dismiss_popups(rounds=1)
        return True

    def pick_recipient(self, contact_name=None, phone_number=None):
        """
        选择收件人：优先按联系人姓名，其次按号码。
        返回是否选中。
        """
        target = contact_name or phone_number
        if not target:
            target = config.TEST_CONTACT_NAME

        # 直接输入号码/姓名搜索
        if self.type_text("messaging.recipient_field", target, clear_first=True):
            self.sleep(config.PAGE_SETTLE_WAIT)
        else:
            log.warning("未找到收件人输入框")

        # 从结果里选第一条
        rows = self.find_all("messaging.recipient_row", timeout=5)
        if rows:
            self.tap_element(rows[0])
            self.sleep(config.PAGE_SETTLE_WAIT)
            log.info("已选择收件人: %s", target)
            return True

        # 没有联系人结果时，尝试"使用该号码"
        for label in locators.T("使用此号码", "Use this number"):
            loc = locators.t_contains(label)
            if self.exists(loc, timeout=2):
                self.tap(loc, required=False)
                return True

        # 兜底：直接按回车确认号码
        self.press_enter()
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    # ------------------------------------------------------------
    # 发送短信
    # ------------------------------------------------------------
    def type_message(self, text=None):
        text = text or config.TEST_SMS_TEXT
        if self.type_text("messaging.compose_field", text, clear_first=True):
            return True
        log.warning("未找到短信输入框")
        return False

    def send(self):
        ok = self.tap("messaging.send_button", timeout=6, required=False)
        if ok:
            log.info("已点击发送")
        else:
            log.warning("未找到发送按钮")
        self.sleep(config.PAGE_SETTLE_WAIT)
        return ok

    def send_sms(self, text=None, recipient=None, required=True):
        """完整发短信流程。"""
        text = text or config.TEST_SMS_TEXT
        self.start_new_chat()
        self.pick_recipient(contact_name=recipient)
        self.type_message(text)
        return self.send()

    # ------------------------------------------------------------
    # 校验
    # ------------------------------------------------------------
    def verify_message_sent(self, text=None):
        """
        校验短信发送成功：
        气泡里能看到内容，且不出现"发送失败/未送达"提示。
        """
        text = text or config.TEST_SMS_TEXT
        bubble = self.find(locators.t_contains(text), timeout=config.EXPLICIT_WAIT)
        if bubble is None:
            raise AssertionError("界面上没有看到刚发送的短信内容：%s" % text)
        # 失败提示
        for bad in locators.T("发送失败", "Not sent") + locators.T("未送达", "Not delivered"):
            if self.exists(locators.t_contains(bad), timeout=1):
                raise AssertionError("短信发送失败：界面出现 '%s'" % bad)
        return True

    def conversation_list_visible(self):
        return self.exists(locators.rid_contains("conversation_list"), timeout=4)

    def exit_to_home(self):
        self.home()
