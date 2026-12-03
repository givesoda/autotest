# -*- coding: utf-8 -*-
"""
主题 / 壁纸页面
对应用例：Stability_34 主题

说明：多数机器没有独立的"主题"App。
本机（Android 16）实际的"壁纸和风格"入口是系统壁纸应用
    com.android.wallpaper/.picker.CategoryPickerActivity
如你的机器有独立主题商店，请改 config.APPS["theme"]。
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("theme")


class NoThemeError(RuntimeError):
    """设备上找不到可用的主题/壁纸入口，用例应跳过。"""


class ThemePage(BasePage):
    MARKER = None

    def open(self):
        """
        打开主题/壁纸界面。
        顺序：配置的主题 App -> 设置里的"显示 -> 壁纸和风格"。
        两条路都不通时抛 NoThemeError（用例会被跳过而不是判失败）。
        """
        from pages.common_page import CommonPage

        common = CommonPage(self.driver, self.adb, self.artifact_dir)
        ok, _ = common.open_app_soft("theme")
        if ok and self._looks_like_theme():
            self.log.info("已进入主题/壁纸界面")
            return self

        self.log.info("主题 App 不可用，改用 设置 -> 显示 -> 壁纸和风格")
        if self._open_from_settings():
            self.log.info("已从设置进入壁纸和风格")
            return self

        raise NoThemeError(
            "本机没有找到可用的主题/壁纸入口。\n"
            "若该机器有独立主题 App，请修改 config.APPS['theme'] 的包名；"
            "或在 config.py 里把该用例标记为不执行。")

    def _open_from_settings(self):
        """设置 -> 显示 -> 壁纸和风格。"""
        from pages.settings_page import SettingsPage

        settings = SettingsPage(self.driver, self.adb, self.artifact_dir)
        settings.open()

        # "显示"通常在设置首页需要往下翻一点
        if not settings.exists("settings.display", timeout=4):
            settings.scroll_to("settings.display", max_swipes=4)
        if not settings.tap("settings.display", timeout=6, required=False):
            return False
        settings.sleep(config.PAGE_SETTLE_WAIT)

        # 显示页里找"壁纸和风格"
        if not settings.exists("theme.open_from_settings", timeout=4):
            settings.scroll_to("theme.open_from_settings", max_swipes=3)
        if not settings.tap("theme.open_from_settings", timeout=5, required=False):
            return False
        settings.sleep(config.PAGE_SETTLE_WAIT + 1)
        return True

    def _looks_like_theme(self):
        """粗判断当前是否在主题/壁纸相关界面。"""
        for label in locators.T("主题", "Theme") + locators.T("壁纸", "Wallpaper"):
            if self.exists(locators.t_contains(label), timeout=2):
                return True
        # 壁纸选择器可能只有图标，用包名兜底
        return self.current_package() == config.APPS["theme"]["package"]

    # ------------------------------------------------------------
    # 选择并应用
    # ------------------------------------------------------------
    def select_and_apply(self):
        """选一个主题/壁纸并应用。"""
        el = self.find("theme.option", timeout=8)
        if el is None:
            raise NoThemeError("主题界面没有可选的主题/壁纸项")
        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT + 1)

        applied = False
        if self.tap("theme.apply", timeout=6, required=False):
            applied = True
            self.sleep(config.PAGE_SETTLE_WAIT + 2)
            # 可能还有二次确认
            self.tap_by_text(*locators.T("确定", "OK"),
                             *locators.T("应用", "Apply"), required=False)
        if not applied:
            self.log.warning("没有找到【应用】按钮，可能点开即生效")
            # 系统壁纸选择器通常有"设置壁纸"入口
            self.tap_by_text(*locators.T("设置壁纸", "Set wallpaper"), required=False)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    def verify_applied(self):
        """
        校验主题已应用：应用仍在运行且无崩溃。
        （壁纸变化无法用 UI 属性可靠判断，这里做进程级校验）
        """
        pkg = self.current_package()
        if not pkg:
            raise AssertionError("主题应用后应用已退出")
        self.check_no_crash()
        return True

    def exit_to_home(self):
        self.home()
