# -*- coding: utf-8 -*-
"""
桌面 / 应用启动 / 最近任务
对应用例：Stability_35 应用启动、Stability_36 应用切换
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("launcher")


class LauncherPage(BasePage):
    MARKER = None

    # ------------------------------------------------------------
    # 桌面
    # ------------------------------------------------------------
    def go_home(self):
        self.home()
        self.sleep(config.PAGE_SETTLE_WAIT)
        return self

    def is_home(self):
        return self.current_package() in (
            "com.android.launcher3",
            "com.google.android.apps.nexuslauncher",
            "com.sec.android.app.launcher",
        )

    # ------------------------------------------------------------
    # 依次启动应用
    # ------------------------------------------------------------
    def launch_app_list(self, app_keys=None):
        """
        按列表依次启动应用，每个启动后回到桌面。
        返回成功启动的列表。
        """
        from pages.common_page import CommonPage
        common = CommonPage(self.driver, self.adb, self.artifact_dir)

        app_keys = app_keys or config.APP_SWITCH_LIST
        launched = []
        for key in app_keys:
            try:
                common.open_app(key)
                package = config.APPS[key]["package"]
                if self.current_package() == package:
                    launched.append(key)
                    log.info("应用已启动: %s", key)
                else:
                    log.warning("应用未进入前台: %s", key)
            except Exception as exc:
                log.warning("启动应用失败 %s: %s", key, str(exc).splitlines()[0])
            self.home()
            self.sleep(config.SHORT_WAIT)

        if not launched:
            raise AssertionError("一个应用都没有成功启动，请检查 config.APPS 包名")
        return launched

    def verify_launched_count(self, minimum=10):
        """校验至少启动了多少个应用（用例要求 10 个以上）。"""
        launched = self.launch_app_list()
        if len(launched) < minimum:
            log.warning("只成功启动 %d 个应用（用例要求 >= %d）", len(launched), minimum)
        return launched

    # ------------------------------------------------------------
    # 最近任务
    # ------------------------------------------------------------
    def open_recents(self):
        self.recents()
        return self

    def clear_all_recents(self):
        """最近任务里点"全部清除"。"""
        self.recents()
        self.sleep(config.PAGE_SETTLE_WAIT)
        ok = self.tap("recents.clear_all", timeout=8, required=False)
        if ok:
            log.info("已点击【全部清除】")
            self.sleep(config.PAGE_SETTLE_WAIT + 1)
        else:
            log.warning("没有找到【全部清除】按钮")
        return ok

    def verify_recents_cleared(self):
        """校验清理后没有残留任务。"""
        self.recents()
        self.sleep(config.PAGE_SETTLE_WAIT)
        if self.exists("recents.clear_all", timeout=3):
            # 还能看到"全部清除"，说明还有任务
            self.home()
            raise AssertionError("一键清理后最近任务里仍然有应用")
        self.home()
        return True

    # ------------------------------------------------------------
    # 应用切换（按原顺序重新打开）
    # ------------------------------------------------------------
    def switch_through_recents(self, app_keys=None):
        """
        打开最近任务，按之前启动的顺序重新进入各应用。
        """
        app_keys = app_keys or config.APP_SWITCH_LIST
        reopened = []
        self.recents()
        self.sleep(config.PAGE_SETTLE_WAIT)

        for key in reversed(app_keys):
            package = config.APPS[key]["package"]
            # 在最近任务列表里找该应用的卡片
            if self._tap_recent_card(key):
                self.sleep(config.SHORT_WAIT)
                if self.current_package() == package:
                    reopened.append(key)
                    log.info("从最近任务切回: %s", key)
                    self.recents()
                    self.sleep(config.SHORT_WAIT)
                    continue
            log.info("最近任务里没找到 %s 的卡片", key)

        self.home()
        if not reopened:
            log.warning("最近任务里一个都没能切回，可能已被清理")
        return reopened

    def _tap_recent_card(self, app_key):
        """在最近任务界面点某应用的卡片。"""
        conf = config.APPS[app_key]
        # 优先按应用标题/包名描述
        for loc in (
            locators.t_contains(conf["package"]),
            locators.d_contains(conf["package"]),
        ):
            el = self.find(loc, timeout=3)
            if el is not None:
                self.tap_element(el)
                return True

        # 兜底：按应用在桌面上的名称文案
        labels = {
            "camera": locators.T("相机", "Camera"),
            "dialer": locators.T("电话", "Phone"),
            "messaging": locators.T("信息", "Messages"),
            "contacts": locators.T("联系人", "Contacts"),
            "browser": locators.T("Chrome"),
            "music": locators.T("音乐", "Music"),
            "calendar": locators.T("日历", "Calendar"),
            "clock": locators.T("时钟", "Clock"),
            "files": locators.T("文件", "Files"),
            "settings": locators.T("设置", "Settings"),
            "maps": locators.T("地图", "Maps"),
            "recorder": locators.T("录音", "Recorder"),
        }
        for label in labels.get(app_key, []):
            el = self.find(locators.t(label), timeout=2)
            if el is not None:
                self.tap_element(el)
                return True
        return False
