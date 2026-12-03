# -*- coding: utf-8 -*-
"""
邮件页面  com.google.android.gm
对应用例：Stability_24 发送邮件、Stability_25 查看邮件
（两者都需要已登录邮箱账号，默认被跳过开关挡掉）
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("email")


class EmailPage(BasePage):
    MARKER = None

    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("email")
        self.dismiss_popups(rounds=2)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return self

    # ------------------------------------------------------------
    # 登录状态判断
    # ------------------------------------------------------------
    def is_logged_in(self):
        """
        粗略判断是否已登录：能看到会话列表或写邮件按钮即为已登录。
        未登录时通常显示引导页/添加账号页面。
        """
        if self.exists(locators.t_contains("添加其他账号"), timeout=2):
            return False
        if self.exists(locators.t_contains("Add another account"), timeout=2):
            return False
        if self.exists("email.compose", timeout=3):
            return True
        if self.exists("email.conversation_list", timeout=3):
            return True
        return False

    # ------------------------------------------------------------
    # 写邮件
    # ------------------------------------------------------------
    def compose(self):
        if not self.tap("email.compose", timeout=6, required=False):
            raise AssertionError("邮箱里没有找到写邮件按钮（可能未登录）")
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    def fill_recipient(self, address=None):
        address = address or config.EMAIL_RECIPIENT
        if self.type_text("email.to_field", address, clear_first=True):
            self.press_enter()
            self.sleep(config.SHORT_WAIT)
            return True
        log.warning("未找到收件人输入框")
        return False

    def fill_subject(self, subject=None):
        subject = subject or config.EMAIL_SUBJECT
        return self.type_text("email.subject_field", subject, clear_first=True)

    def fill_body(self, body=None):
        body = body or config.EMAIL_BODY
        return self.type_text("email.body_field", body, clear_first=True)

    def send(self):
        ok = self.tap("email.send_button", timeout=6, required=False)
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        return ok

    def attach_image(self):
        """给邮件插入一张图片附件。找不到入口返回 False。"""
        opened = self.tap(locators.d_contains("附加"), timeout=4, required=False) \
            or self.tap(locators.d_contains("Attach"), timeout=3, required=False)
        if not opened:
            return False
        self.sleep(config.PAGE_SETTLE_WAIT)

        # 弹出菜单里选"图片/照片"
        picked = False
        for label in locators.T("图片", "Image") + locators.T("照片", "Photos") \
                + locators.T("附件", "Attach file"):
            if self.tap(locators.t_contains(label), timeout=3, required=False):
                picked = True
                break
        if not picked:
            return False

        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        # 在系统选择器里点第一张图
        thumb = self.find(locators.x('(//android.widget.ImageView[@clickable="true"])[1]'),
                          timeout=6)
        if thumb is not None:
            self.tap_element(thumb)
            self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    def send_mail(self, address=None, subject=None, body=None):
        """完整发邮件流程。"""
        self.compose()
        self.fill_recipient(address)
        self.fill_subject(subject)
        self.fill_body(body)
        return self.send()

    # ------------------------------------------------------------
    # 查看邮件
    # ------------------------------------------------------------
    def open_first_mail(self):
        el = self.find("email.first_mail", timeout=8)
        if el is None:
            el = self.find_all("email.conversation_list", timeout=3)
            el = el[0] if el else None
        if el is None:
            raise AssertionError("邮箱里没有可查看的邮件（可能未登录或收件箱为空）")
        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    def open_next_mail(self):
        """查看下一封：返回列表后打开第二封。"""
        self.back()
        self.sleep(config.PAGE_SETTLE_WAIT)
        items = self.find_all("email.first_mail", timeout=5)
        if len(items) >= 2:
            self.tap_element(items[1])
            self.sleep(config.PAGE_SETTLE_WAIT)
            return True
        log.info("只有一封邮件，跳过查看下一封")
        return False

    def exit_to_home(self):
        self.home()
