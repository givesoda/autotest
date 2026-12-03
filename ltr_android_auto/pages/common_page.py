# -*- coding: utf-8 -*-
"""
通用页面操作：开应用、回桌面、最近任务、弹窗、输入法。
所有用例都会用到，放在这里避免重复。
"""
import config
import locators
from core import driver as driver_mod
from core import logger
from core.base_page import BasePage

log = logger.get("common")


class CommonPage(BasePage):
    """跨应用通用的操作集合。"""

    # ------------------------------------------------------------
    # 应用启停
    # ------------------------------------------------------------
    def open_app(self, app_key, wait=None):
        """启动应用并返回包名。"""
        package = driver_mod.launch_app(
            self.driver, app_key, adb=self.adb, wait=wait,
            keep_data=not config.FORCE_STOP_BEFORE_EACH_CASE,
        )
        self.sleep(config.SHORT_WAIT)
        self.dismiss_popups()
        return package

    def open_app_soft(self, app_key):
        """启动应用但失败不抛异常，返回 (成功?, 包名)。"""
        try:
            return True, self.open_app(app_key)
        except driver_mod.AppLaunchError as exc:
            log.warning("应用启动失败（已按跳过处理）: %s", str(exc).splitlines()[0])
            return False, ""

    def restart_app(self, app_key):
        package = config.APPS[app_key]["package"]
        try:
            self.driver.terminate_app(package)
        except Exception:
            pass
        self.sleep(config.SHORT_WAIT)
        return self.open_app(app_key)

    # ------------------------------------------------------------
    # 界面导航
    # ------------------------------------------------------------
    def go_home(self):
        """回到桌面主界面。"""
        for _ in range(4):
            pkg = self.current_package()
            if pkg in ("com.android.launcher3",
                       "com.google.android.apps.nexuslauncher",
                       "com.sec.android.app.launcher"):
                return True
            self.back(settle=0.8)
        self.home()
        return True

    def is_home(self):
        return self.current_package() in (
            "com.android.launcher3",
            "com.google.android.apps.nexuslauncher",
            "com.sec.android.app.launcher",
        )

    def open_recents(self):
        self.recents()

    def clear_recents(self):
        """打开最近任务并点击"全部清除"。"""
        self.recents()
        self.sleep(config.SHORT_WAIT)
        ok = self.tap("recents.clear_all", timeout=6, required=False)
        if ok:
            self.sleep(config.PAGE_SETTLE_WAIT)
        return ok

    def recent_task_count(self):
        """粗略统计最近任务卡片数量（用于清理后校验）。"""
        try:
            src = self.driver.page_source
        except Exception:
            return -1
        return src.count("recent_task")

    # ------------------------------------------------------------
    # 弹窗
    # ------------------------------------------------------------
    def handle_popups(self, rounds=3):
        return self.dismiss_popups(rounds=rounds)

    def handle_permission_dialog(self):
        """权限对话框统一点"允许"。"""
        for key in ("popup.confirm_buttons",):
            el = self._first_visible_in(key)
            if el is not None:
                self.tap_element(el)
                self.sleep(config.SHORT_WAIT)
                return True
        return False

    # ------------------------------------------------------------
    # 状态判断
    # ------------------------------------------------------------
    def is_app_foreground(self, app_key):
        return self.current_package() == config.APPS[app_key]["package"]

    def wait_app_foreground(self, app_key, timeout=None):
        return self.wait_package(config.APPS[app_key]["package"], timeout)

    def current_app_name(self):
        pkg = self.current_package()
        for name, conf in config.APPS.items():
            if conf["package"] == pkg:
                return name
        return pkg

    def network_available(self):
        return bool(self.adb and self.adb.is_network_available())

    # ------------------------------------------------------------
    # 输入
    # ------------------------------------------------------------
    def close_keyboard(self):
        self.hide_keyboard()
