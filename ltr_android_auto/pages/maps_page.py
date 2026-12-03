# -*- coding: utf-8 -*-
"""
地图页面  com.google.android.apps.maps
对应用例：Stability_26 地图
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("maps")


class MapsPage(BasePage):
    MARKER = "maps.search_box"

    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("maps")
        self.dismiss_popups(rounds=3)
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        return self

    def search(self, keyword=None):
        """搜索地点。"""
        keyword = keyword or config.MAP_SEARCH_KEYWORD
        log.info("地图搜索: %s", keyword)
        if not self.tap("maps.search_box", timeout=8, required=False):
            raise AssertionError("地图界面没有找到搜索框")
        self.sleep(config.IME_WAIT)
        # 搜索框本身可能就是输入框
        el = self.find(locators.x('//android.widget.EditText'), timeout=4)
        if el is not None:
            self.clear_text(el)
            try:
                el.send_keys(keyword)
            except Exception:
                self.driver.execute_script("mobile: type", {"text": keyword})
            self.press_enter()
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        self.dismiss_popups(rounds=1)
        return True

    def select_first_result(self):
        """选择搜索结果第一项。"""
        el = self.find("maps.search_result", timeout=8)
        if el is None:
            # 兜底：按关键词匹配结果行
            el = self.find(locators.t_contains(config.MAP_SEARCH_KEYWORD), timeout=5)
        if el is None:
            log.warning("没有找到搜索结果，直接滑动地图")
            return False
        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        return True

    def scroll_map(self, times=5, gap=None):
        """上下滑动地图。"""
        gap = config.duration("maps_scroll_gap") if gap is None else gap
        for i in range(times):
            if i % 2 == 0:
                self.swipe_up(ratio=0.4, duration=500)
            else:
                self.swipe_down(ratio=0.4, duration=500)
            log.info("地图滑动 %d/%d", i + 1, times)
            self.sleep(gap)
        return True

    def verify_running(self):
        """校验地图 App 正常运行（没有退出/崩溃）。"""
        if self.current_package() != config.APPS["maps"]["package"]:
            raise AssertionError("地图应用不在前台，可能已崩溃或退出")
        self.check_no_crash()
        return True

    def exit_to_home(self):
        self.home()
