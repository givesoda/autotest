# -*- coding: utf-8 -*-
"""
时钟 / 闹钟页面  com.google.android.deskclock
对应用例：Stability_32 时钟
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("clock")


class ClockPage(BasePage):
    MARKER = "clock.fab_add"

    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("clock")
        self.dismiss_popups(rounds=2)
        # 确保在"闹钟"标签
        if self.exists("clock.tab_alarm", timeout=3):
            self.tap("clock.tab_alarm", required=False)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return self

    def alarm_count(self):
        return len(self.find_all("clock.alarm_card", timeout=4))

    # ------------------------------------------------------------
    # 新建闹钟
    # ------------------------------------------------------------
    def add_alarm(self):
        """点 + 新建闹钟，直接确定默认时间。"""
        before = self.alarm_count()
        if not self.tap("clock.fab_add", timeout=8, required=False):
            raise AssertionError("时钟界面没有找到【添加闹钟】按钮")
        self.sleep(config.PAGE_SETTLE_WAIT + 1)

        # 时间选择器：直接"确定"用默认时间
        if not self.tap("clock.timepicker_ok", timeout=6, required=False):
            self.tap_by_text(*locators.T("确定", "OK"), required=False)
        self.sleep(config.PAGE_SETTLE_WAIT + 1)

        after = self.alarm_count()
        if after <= before:
            log.warning("闹钟数量没有增加（前 %d 后 %d）", before, after)
        else:
            log.info("已新建闹钟（%d -> %d）", before, after)
        return after > before

    def verify_alarm_added(self, expected_min=1):
        count = self.alarm_count()
        if count < expected_min:
            raise AssertionError("闹钟没有添加成功，当前数量 %d" % count)
        return count

    # ------------------------------------------------------------
    # 删除闹钟
    # ------------------------------------------------------------
    def delete_newest_alarm(self):
        """删除最后一个闹钟（新建的那个）。"""
        cards = self.find_all("clock.alarm_card", timeout=5)
        if not cards:
            raise AssertionError("没有可删除的闹钟")
        before = len(cards)
        target = cards[-1]

        # 长按进入多选，或者展开后点删除
        rect = target.rect
        x = int(rect["x"] + rect["width"] / 2)
        y = int(rect["y"] + rect["height"] / 2)
        self.driver.tap([(x, y)], duration=1300)
        self.sleep(config.PAGE_SETTLE_WAIT)

        deleted = False
        if self.tap("clock.alarm_delete", timeout=4, required=False):
            self.sleep(config.SHORT_WAIT)
            self.tap_by_text(*locators.T("删除", "Delete"), *locators.T("确定", "OK"), required=False)
            self.sleep(config.PAGE_SETTLE_WAIT)
            deleted = True
        if not deleted:
            # 展开卡片后用溢出菜单删除
            self.tap_element(target)
            self.sleep(config.PAGE_SETTLE_WAIT)
            if self.tap("clock.alarm_delete", timeout=4, required=False):
                self.tap_by_text(*locators.T("删除", "Delete"), *locators.T("确定", "OK"), required=False)
                deleted = True

        after = self.alarm_count()
        if after >= before:
            raise AssertionError("删除闹钟后数量没有减少（%d -> %d）" % (before, after))
        log.info("已删除闹钟（%d -> %d）", before, after)
        return True

    def exit_to_home(self):
        self.home()
