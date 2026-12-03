# -*- coding: utf-8 -*-
"""
日历页面  com.google.android.calendar
对应用例：Stability_31 日历
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("calendar")


class CalendarPage(BasePage):
    MARKER = None

    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("calendar")
        self.dismiss_popups(rounds=3)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return self

    # ------------------------------------------------------------
    # 新建日程
    # ------------------------------------------------------------
    def create_event(self, title=None):
        """新建一个日程。"""
        title = title or config.CALENDAR_EVENT_TITLE
        if not self.tap("calendar.fab_create", timeout=8, required=False):
            raise AssertionError("日历里没有找到新建日程按钮")
        self.sleep(config.PAGE_SETTLE_WAIT)

        # 部分版本点"创建菜单"后会先弹出选项（生日 / 任务 / 活动）
        if self.exists("calendar.menu_event", timeout=3):
            self.tap("calendar.menu_event", required=False)
            self.sleep(config.PAGE_SETTLE_WAIT + 1)

        if not self.type_text("calendar.event_title", title, clear_first=True):
            log.warning("没有找到标题输入框")
            return False
        self.hide_keyboard()

        if not self.tap("calendar.event_save", timeout=6, required=False):
            self.tap_by_text(*locators.T("保存", "Save"), required=False)
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        self.dismiss_popups(rounds=2)
        log.info("已新建日程: %s", title)
        return title

    def create_multiple_events(self, count=2):
        """新建多个日程（用例要求"新建多个"）。"""
        created = []
        for i in range(count):
            title = "%s %d" % (config.CALENDAR_EVENT_TITLE, i + 1)
            try:
                self.create_event(title)
                created.append(title)
            except AssertionError as exc:
                log.warning("第 %d 个日程创建失败: %s", i + 1, exc)
                break
        if not created:
            raise AssertionError("一个日程都没创建成功")
        return created

    # ------------------------------------------------------------
    # 查看 / 删除
    # ------------------------------------------------------------
    def event_locator(self, title):
        return locators.t_contains(title)

    def verify_event_visible(self, title):
        """
        校验日程已创建成功。

        月视图里日程只画一小条色块、不一定带文字，
        所以优先查日历数据库；查不到再退回界面文字匹配。
        """
        if self.adb:
            try:
                if self.adb.has_event(title):
                    self.log.info("日程已在日历数据库中确认: %s", title)
                    return True
            except Exception as exc:
                self.log.debug("查询日历数据库失败: %s", exc)

        el = self.find(self.event_locator(title), timeout=config.EXPLICIT_WAIT)
        if el is None:
            raise AssertionError("新建的日程【%s】既不在日历数据库，界面也看不到" % title)
        return True

    def verify_deleted(self, title, timeout=10):
        """校验日程确实被删除。"""
        import time
        if not self.adb:
            return True
        deadline = time.time() + timeout
        while time.time() < deadline:
            if not self.adb.has_event(title):
                return True
            time.sleep(1)
        raise AssertionError("日程【%s】删除后仍然存在于日历数据库中" % title)

    def open_event(self, title):
        """打开日程详情。月视图里可能只有色块，先切到日视图再找。"""
        el = self.find(self.event_locator(title), timeout=5)
        if el is None:
            # 用顶部的日期按钮切到日视图，日程标题会显示出来
            if self.tap("calendar.date_picker", timeout=4, required=False):
                self.sleep(config.PAGE_SETTLE_WAIT + 1)
                el = self.find(self.event_locator(title), timeout=5)
        if el is None:
            if self.tap("calendar.today", timeout=4, required=False):
                self.sleep(config.PAGE_SETTLE_WAIT + 1)
                el = self.find(self.event_locator(title), timeout=5)
        if el is None:
            return False
        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    def delete_event(self, title):
        """打开日程 -> 更多 -> 删除。"""
        if not self.open_event(title):
            log.warning("要删除的日程不存在: %s", title)
            return False

        if not self.tap("calendar.event_more", timeout=4, required=False):
            # 部分版本编辑页直接有删除图标
            if not self.tap("calendar.event_delete", timeout=3, required=False):
                raise AssertionError("日程详情页没有找到删除入口")
        else:
            self.sleep(config.SHORT_WAIT)
            self.tap("calendar.event_delete", timeout=4, required=False)

        self.sleep(config.SHORT_WAIT)
        self.tap_by_text(*locators.T("删除", "Delete"), required=False)
        self.sleep(config.PAGE_SETTLE_WAIT)
        log.info("已删除日程: %s", title)
        return True

    def exit_to_home(self):
        self.home()
