# -*- coding: utf-8 -*-
"""
设置页面  com.android.settings
对应用例：Stability_27 wifi 连接、Stability_28 蓝牙 wifi 开关
另外还负责执行用例文档里的"预置条件"（永不灭屏、保持唤醒等）
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("settings")


class SettingsPage(BasePage):
    MARKER = "settings.network_internet"

    # ------------------------------------------------------------
    # 进入
    # ------------------------------------------------------------
    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("settings")
        self.sleep(config.PAGE_SETTLE_WAIT)
        return self

    def open_network_internet(self):
        """设置 -> 网络和互联网（或 互联网）。"""
        if not self.tap("settings.network_internet", timeout=8, required=False):
            self.scroll_to("settings.network_internet", max_swipes=3)
            if not self.tap("settings.network_internet", timeout=4, required=False):
                raise AssertionError("设置里没有找到【网络和互联网】入口")
        self.sleep(config.PAGE_SETTLE_WAIT)
        return self

    def open_wifi_settings(self):
        """网络和互联网 -> 互联网 / WLAN。"""
        self.open_network_internet()
        if self.tap("settings.internet_entry", timeout=6, required=False):
            self.sleep(config.PAGE_SETTLE_WAIT + 1)
            return True
        log.info("已直接进入网络列表")
        return True

    def open_connected_devices(self):
        """设置 -> 已连接的设备（蓝牙）。"""
        if not self.tap("settings.connected_devices", timeout=8, required=False):
            self.scroll_to("settings.connected_devices", max_swipes=3)
            if not self.tap("settings.connected_devices", timeout=4, required=False):
                raise AssertionError("设置里没有找到【已连接的设备】入口")
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        return self

    # ------------------------------------------------------------
    # WiFi
    # ------------------------------------------------------------
    def wifi_enabled(self):
        """WiFi 是否开启（以 adb 状态为准，更可靠）。"""
        if self.adb:
            try:
                return self.adb.wifi_enabled()
            except Exception as exc:
                log.debug("读取 wifi 状态失败: %s", exc)
        el = self.find("settings.wifi_switch_widget", timeout=3)
        if el is not None:
            return el.get_attribute("checked") == "true"
        return False

    def wifi_switch_element(self):
        return self.find("settings.wifi_switch_widget", timeout=5)

    def toggle_wifi(self, enable):
        """
        点击 WiFi 开关到目标状态。
        以 adb 读到的实际状态判断是否已达成，避免"点反了"。
        """
        want = bool(enable)
        if self.wifi_enabled() == want:
            log.info("WiFi 已经是 %s 状态，无需切换", "开" if want else "关")
            return True

        el = self.wifi_switch_element()
        if el is None:
            if self.adb:
                log.warning("界面上找不到 WiFi 开关，改用 adb 控制")
                self.adb.set_wifi(want)
                self.sleep(config.PAGE_SETTLE_WAIT + 1)
                return self.wifi_enabled() == want
            raise AssertionError("找不到 WiFi 开关")

        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT + 2)

        if self.wifi_enabled() == want:
            log.info("WiFi 已%s", "开启" if want else "关闭")
            return True
        # 再点一次（有可能第一次点在了别处）
        log.warning("WiFi 状态未变化，重试一次")
        el = self.wifi_switch_element()
        if el is not None:
            self.tap_element(el)
            self.sleep(config.PAGE_SETTLE_WAIT + 2)
        return self.wifi_enabled() == want

    def toggle_wifi_by_ui(self, enable):
        """纯 UI 点击（不依赖 adb 状态判断），用于验证开关可点。"""
        el = self.wifi_switch_element()
        if el is None:
            return False
        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        return True

    def connect_wifi(self, ssid=None, password=None):
        """
        连接指定 WiFi。ssid 为空时使用 config.TEST_WIFI_SSID。
        返回是否连接成功（以 SSID 是否连上判断）。
        """
        ssid = ssid or config.TEST_WIFI_SSID
        password = password if password is not None else config.TEST_WIFI_PASSWORD
        if not ssid:
            log.warning("没有配置目标 WiFi（config.TEST_WIFI_SSID），跳过连接步骤")
            return False

        self.open_wifi_settings()

        # 在列表里找到该网络
        el = self.find(locators.t_contains(ssid), timeout=8)
        if el is None:
            if password:
                if self.tap("settings.wifi_add_network", timeout=4, required=False):
                    self.sleep(config.PAGE_SETTLE_WAIT)
                    self.type_text(locators.x('//android.widget.EditText'), ssid, clear_first=True)
                    self.tap("settings.wifi_connect", timeout=4, required=False)
                    self.sleep(config.PAGE_SETTLE_WAIT)
                    el = self.find(locators.x('//android.widget.EditText'), timeout=4)
            if el is None:
                log.warning("WiFi 列表里没有 %s", ssid)
                return False
        else:
            self.tap_element(el)
            self.sleep(config.PAGE_SETTLE_WAIT)

        # 输入密码
        if password:
            pwd = self.find("settings.wifi_password", timeout=5)
            if pwd is not None:
                pwd.clear()
                pwd.send_keys(password)
                self.sleep(config.SHORT_WAIT)
        self.tap("settings.wifi_connect", timeout=5, required=False)
        self.sleep(config.PAGE_SETTLE_WAIT + 3)

        return self.is_wifi_connected(ssid)

    def is_wifi_connected(self, ssid=None):
        """是否已连接到指定 WiFi。"""
        ssid = ssid or config.TEST_WIFI_SSID
        if self.adb:
            try:
                current = self.adb.connected_wifi_ssid()
                if current:
                    return (ssid in current) if ssid else True
            except Exception:
                pass
        # 兜底：界面出现"已连接"
        return self.exists(locators.t_contains(config.TEST_WIFI_SSID or "已连接"), timeout=3)

    def forget_current_wifi(self):
        """断开并忘记当前 WiFi（点开已连接的网络 -> 清除/忘记）。"""
        self.open_wifi_settings()
        current = ""
        if self.adb:
            try:
                current = self.adb.connected_wifi_ssid()
            except Exception:
                pass

        el = None
        if current:
            el = self.find(locators.t_contains(current), timeout=5)
        if el is None:
            el = self.find(locators.t_contains("已连接"), timeout=4)
        if el is None:
            log.warning("没有找到已连接的 WiFi 条目")
            return False

        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT)

        if not self.tap("settings.wifi_forget", timeout=5, required=False):
            log.warning("没有找到【清除/忘记】按钮")
            self.back()
            return False
        self.sleep(config.PAGE_SETTLE_WAIT + 2)
        log.info("已忘记 WiFi: %s", current or "(未知)")
        return True

    # ------------------------------------------------------------
    # 蓝牙
    # ------------------------------------------------------------
    def bluetooth_enabled(self):
        if self.adb:
            try:
                return self.adb.bluetooth_enabled()
            except Exception:
                pass
        el = self.find("settings.bluetooth_switch", timeout=3)
        if el is not None:
            return el.get_attribute("checked") == "true"
        return False

    def toggle_bluetooth(self, enable):
        """打开/关闭蓝牙。"""
        want = bool(enable)
        if self.bluetooth_enabled() == want:
            log.info("蓝牙已经是 %s 状态，无需切换", "开" if want else "关")
            return True

        el = self.find("settings.bluetooth_switch", timeout=6)
        if el is None:
            if self.adb:
                log.warning("界面上找不到蓝牙开关，改用 adb 控制")
                self.adb.set_bluetooth(want)
                self.sleep(config.PAGE_SETTLE_WAIT + 2)
                return self.bluetooth_enabled() == want
            raise AssertionError("找不到蓝牙开关")

        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT + 3)
        ok = self.bluetooth_enabled() == want
        log.info("蓝牙%s: %s", "开启" if want else "关闭", "成功" if ok else "未确认")
        return ok

    def bluetooth_device_list_visible(self):
        """蓝牙开启后是否能看到可连接设备列表/设备名。"""
        return self.exists(locators.t_contains("设备"), timeout=4) or \
            self.exists(locators.t_contains("Device"), timeout=2)

    # ------------------------------------------------------------
    # 预置条件：永不灭屏 / 保持唤醒
    # ------------------------------------------------------------
    def ensure_never_sleep(self):
        """设置屏幕永不超时（文档预置条件 1）。"""
        if not self.adb:
            return False
        try:
            self.adb.set_screen_timeout(2147483647)
            log.info("已设置屏幕永不灭屏")
            return True
        except Exception as exc:
            log.warning("设置永不灭屏失败: %s", exc)
            return False

    def ensure_stay_awake(self):
        """开发者选项-保持唤醒（文档预置条件 5）。"""
        if not self.adb:
            return False
        try:
            self.adb.keep_awake(True)
            log.info("已开启保持唤醒")
            return True
        except Exception as exc:
            log.warning("开启保持唤醒失败: %s", exc)
            return False

    def ensure_current_time(self):
        """日期时间设为当前（文档预置条件 4）：开启自动时间即可。"""
        if not self.adb:
            return False
        try:
            self.adb.out("settings put global auto_time 1")
            self.adb.out("settings put global auto_time_zone 1")
            log.info("已开启自动日期时间")
            return True
        except Exception as exc:
            log.warning("设置自动时间失败: %s", exc)
            return False

    def exit_to_home(self):
        self.home()
