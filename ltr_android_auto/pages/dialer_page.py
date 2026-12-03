# -*- coding: utf-8 -*-
"""
电话 / 拨号页面  com.google.android.dialer
对应用例：Stability_02 通话、Stability_03 通话记录中拨打电话、
          Stability_29 通话过程中浏览网页
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("dialer")


class DialerPage(BasePage):
    MARKER = "dialer.tab_keypad"

    # ------------------------------------------------------------
    # 进入
    # ------------------------------------------------------------
    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("dialer")
        self.dismiss_popups(rounds=2)
        return self

    def open_keypad(self):
        """切到拨号键盘。"""
        if self.exists("dialer.tab_keypad", timeout=3):
            self.tap("dialer.tab_keypad", required=False)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return self

    def open_call_log(self):
        """切到通话记录。"""
        if not self.tap("dialer.tab_call_log", timeout=5, required=False):
            if not self.tap(locators.rid_contains("tab_call_history"), timeout=3, required=False):
                log.warning("未找到通话记录入口")
                return False
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    # ------------------------------------------------------------
    # 拨号
    # ------------------------------------------------------------
    @staticmethod
    def key_locator(digit):
        """拨号键盘数字键。"""
        return locators.t(str(digit))

    def press_digits(self, number):
        """逐个按下号码中的数字。"""
        for ch in str(number):
            if ch in "0123456789*#":
                loc = self.key_locator(ch)
                if self.exists(loc, timeout=2):
                    self.tap(loc, required=False, settle=0.25)
                else:
                    log.debug("未找到按键 %s，尝试坐标点击", ch)
                    self._tap_key_by_grid(ch)
        return True

    def _tap_key_by_grid(self, digit):
        """
        坐标兜底：标准 3x4 拨号盘布局。
        仅在文字/描述定位不到按键时使用。
        """
        layout = {
            "1": (1, 0), "2": (2, 0), "3": (3, 0),
            "4": (1, 1), "5": (2, 1), "6": (3, 1),
            "7": (1, 2), "8": (2, 2), "9": (3, 2),
            "*": (1, 3), "0": (2, 3), "#": (3, 3),
        }
        pos = layout.get(digit)
        if not pos:
            return
        size = self.driver.get_window_size()
        w, h = size["width"], size["height"]
        col, row = pos
        x = w * (col / 4.0 + 0.125)
        y = h * (0.52 + row * 0.115)
        self.tap_xy(x, y, settle=0.2)

    def dial_number(self, number):
        """在拨号盘输入号码。"""
        self.open_keypad()
        # 先清空可能的上次输入
        self._clear_keypad()
        self.press_digits(number)
        return True

    def _clear_keypad(self):
        """长按删除键清空。"""
        el = self.find(locators.d_contains("删除"), timeout=2)
        if el is not None:
            self.long_press(locators.d_contains("删除"), duration_ms=1500, required=False)
            self.sleep(config.SHORT_WAIT)

    def tap_call(self, required=True):
        """点绿色拨号键。"""
        ok = self.tap("dialer.dial_fab", timeout=6, required=False)
        if not ok:
            ok = self.tap_by_text(*locators.T("拨号", "Call"), required=False)
        if not ok and required:
            from core.base_page import ElementNotFound
            raise ElementNotFound("拨号界面没有找到拨号按钮")
        self.sleep(config.PAGE_SETTLE_WAIT)
        return ok

    # ------------------------------------------------------------
    # 通话中
    # ------------------------------------------------------------
    def wait_in_call(self, timeout=25):
        """等待进入通话界面。"""
        import time
        deadline = time.time() + timeout
        while time.time() < deadline:
            pkg = self.current_package()
            if pkg in ("com.google.android.dialer", "com.android.incallui",
                       "com.android.phone", "com.google.android.phone"):
                if self.exists("dialer.in_call_screen", timeout=1):
                    log.info("已进入通话界面")
                    return True
            self.sleep(1)
        return False

    def is_in_call(self):
        return self.exists("dialer.in_call_screen", timeout=2)

    def hold_call(self, seconds=None):
        """保持通话指定秒数。"""
        seconds = config.duration("call_hold") if seconds is None else seconds
        log.info("保持通话 %.0f 秒", seconds)
        self.sleep(seconds)
        return True

    def end_call(self):
        """挂断电话。"""
        ok = self.tap("dialer.in_call_end", timeout=8, required=False)
        if not ok:
            # 兜底：部分机型挂断按钮是红色圆钮，描述为"结束通话"
            ok = self.tap(locators.d_contains("结束通话"), timeout=3, required=False) \
                 or self.tap(locators.d_contains("End call"), timeout=2, required=False)
        if ok:
            log.info("已挂断")
        self.sleep(config.PAGE_SETTLE_WAIT)
        return ok

    # ------------------------------------------------------------
    # 通话记录
    # ------------------------------------------------------------
    def call_from_call_log(self, required=True):
        """在通话记录里选一条记录并拨出。"""
        if not self.open_call_log():
            if required:
                raise AssertionError("无法进入通话记录")
            return False

        if not self.exists("dialer.call_log_entry", timeout=6):
            if required:
                raise AssertionError("通话记录为空，无法执行该用例")
            log.info("通话记录为空，跳过")
            return False

        # 优先点通话记录右侧的拨号按钮，其次点整条记录
        if self.tap("dialer.call_button", timeout=5, required=False):
            log.info("从通话记录发起拨号")
        else:
            self.tap("dialer.call_log_entry", timeout=5, required=False)
            self.sleep(config.PAGE_SETTLE_WAIT)
            self.tap("dialer.call_button", timeout=4, required=False)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    # ------------------------------------------------------------
    # 组合步骤（用例直接调用）
    # ------------------------------------------------------------
    def make_call(self, number, required=True):
        """完整拨号流程：输入号码 -> 拨出 -> 等接通。"""
        self.dial_number(number)
        self.tap_call(required=required)
        return self.wait_in_call()

    def call_and_hang_up(self, number, hold_seconds=None, required=True):
        """拨号 -> 保持 -> 挂断。"""
        if not self.make_call(number, required=required):
            if required:
                raise AssertionError("拨号后未能进入通话界面: %s" % number)
            return False
        self.hold_call(hold_seconds)
        self.end_call()
        return True

    def exit_to_home(self):
        self.home()
