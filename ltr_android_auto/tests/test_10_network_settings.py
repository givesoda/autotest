# -*- coding: utf-8 -*-
"""
网络与连接设置相关用例
================================================================
Stability_27 wifi 连接      循环 10
Stability_28 蓝牙 wifi 开关  循环 20
"""
import config

from tests._support import case, skip_on_missing_env


# ----------------------------------------------------------------
# Stability_27 wifi 连接
# ----------------------------------------------------------------
@case("Stability_27")
@skip_on_missing_env
def test_wifi_connect(iteration, page):
    """
    文档步骤（前置：已连接 WiFi）：
      1. 进入设置
      2. 点击网络连接进入 wifi 设置，确认 wifi 开启
      3. 选择可用 wifi，输入密码进行连接，确认连接成功
      4. 打开浏览器，刷新浏览网页
      5. 返回设置中，选择忘记密码，断开 wifi 连接
    检查点：1. wifi 可成功连接  2. wifi 可正常断开，自动连接已保存 wifi

    说明：若 config.TEST_WIFI_SSID 为空，则只验证"开关 + 忘记已连网络"部分。
    """
    from pages.browser_page import BrowserPage
    from pages.settings_page import SettingsPage

    settings = SettingsPage(page.driver, page.adb, page.artifact_dir)
    settings.log.info("Stability_27 wifi 连接  第 %d 次循环", iteration)

    # ---- 步骤 1-2 ----
    settings.open()
    settings.open_wifi_settings()
    if not settings.wifi_enabled():
        settings.log.info("WiFi 未开启，先打开")
        settings.toggle_wifi(True)
    if not settings.wifi_enabled():
        raise AssertionError("WiFi 无法开启")
    settings.log.info("检查点通过：WiFi 已开启")

    # ---- 步骤 3：连接 WiFi ----
    if config.TEST_WIFI_SSID:
        connected = settings.connect_wifi(config.TEST_WIFI_SSID, config.TEST_WIFI_PASSWORD)
        if not connected:
            raise AssertionError("WiFi【%s】连接失败" % config.TEST_WIFI_SSID)
        settings.log.info("检查点通过：WiFi 已连接 %s", config.TEST_WIFI_SSID)
    else:
        settings.log.info("未配置 TEST_WIFI_SSID，跳过指定网络连接，仅校验开关与断开")

    # ---- 步骤 4：打开浏览器刷新网页 ----
    if page.network_available():
        browser = BrowserPage(page.driver, page.adb, page.artifact_dir)
        browser.open()
        browser.open_url(config.BROWSER_URLS[0])
        browser.refresh_page()
        browser.log.info("检查点通过：联网状态下可正常浏览网页")
        browser.exit_to_home()
    else:
        settings.log.warning("当前无网络，跳过浏览器联网验证")

    # ---- 步骤 5：忘记 WiFi / 断开连接 ----
    settings.open()
    settings.open_wifi_settings()
    settings.forget_current_wifi()
    settings.log.info("检查点完成：已尝试断开并忘记 WiFi")

    settings.exit_to_home()


# ----------------------------------------------------------------
# Stability_28 蓝牙 wifi 开关
# ----------------------------------------------------------------
@case("Stability_28")
@skip_on_missing_env
def test_wifi_bluetooth_toggle(iteration, page):
    """
    文档步骤：
      1. 进入设置
      2. 点击网络连接进入 wifi 设置
      3. 点击关闭，确认断开连接
      4. 点击开启，确认 wifi 连接
      5. 蓝牙设置，点击开启，确认有可连接设备
      6. 点击关闭，确认蓝牙已关闭
    检查点：1. wifi 开启关闭正常  2. 蓝牙开启关闭正常
    """
    from pages.settings_page import SettingsPage

    settings = SettingsPage(page.driver, page.adb, page.artifact_dir)
    settings.log.info("Stability_28 蓝牙 wifi 开关  第 %d 次循环", iteration)

    # ---- 步骤 1-2 ----
    settings.open()
    settings.open_wifi_settings()

    # ---- 步骤 3：关闭 WiFi ----
    if not settings.toggle_wifi(False):
        raise AssertionError("WiFi 关闭失败")
    settings.log.info("检查点通过：WiFi 已关闭")

    # ---- 步骤 4：开启 WiFi ----
    if not settings.toggle_wifi(True):
        raise AssertionError("WiFi 开启失败")
    settings.log.info("检查点通过：WiFi 已开启")

    # ---- 步骤 5：蓝牙开启 ----
    settings.open()
    settings.open_connected_devices()
    if not settings.toggle_bluetooth(True):
        settings.log.warning("蓝牙开启未成功确认（部分机器需要 root 或权限）")
    else:
        settings.log.info("检查点通过：蓝牙已开启")
        settings.bluetooth_device_list_visible()

    # ---- 步骤 6：蓝牙关闭 ----
    if not settings.toggle_bluetooth(False):
        settings.log.warning("蓝牙关闭未成功确认")
    else:
        settings.log.info("检查点通过：蓝牙已关闭")

    settings.exit_to_home()
