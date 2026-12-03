# -*- coding: utf-8 -*-
"""
Appium 驱动管理
================================================================
负责建立会话、按配置启动被测应用，并给出"启动失败"的可读原因。
"""
import time

from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.webdriver.common.appiumby import AppiumBy

import config
from core.adb import Adb, AdbError
from core import logger

log = logger.get("driver")


class AppLaunchError(RuntimeError):
    """应用启动失败（通常是包名/Activity 与机型不匹配）。"""


def build_options(udid=None, extra_caps=None):
    """根据 config 组装 UiAutomator2 能力。"""
    opts = UiAutomator2Options()
    opts.platform_name = "Android"
    opts.automation_name = config.AUTOMATION_NAME
    opts.device_name = config.DEVICE_NAME
    opts.udid = udid or config.DEVICE_UDID or None
    opts.no_reset = config.NO_RESET
    opts.new_command_timeout = config.NEW_COMMAND_TIMEOUT

    # 自动授予运行时权限：相机、联系人、存储等用例第一次跑会弹权限框
    opts.set_capability("appium:autoGrantPermissions", True)
    # 关闭"等待界面空闲"的长等待，稳定性脚本响应更快
    opts.set_capability("appium:settings[waitForIdleTimeout]", 100)
    opts.set_capability("appium:settings[allowInvisibleElements]", True)
    opts.set_capability("appium:adbExecTimeout", 60000)
    opts.set_capability("appium:uiautomator2ServerLaunchTimeout", 60000)
    opts.set_capability("appium:uiautomator2ServerInstallTimeout", 60000)
    # 不因为一次查找失败就打印整页源码（日志太吵）
    opts.set_capability("appium:printPageSourceOnFindFailure", False)

    if config.PLATFORM_VERSION:
        opts.platform_version = config.PLATFORM_VERSION

    for key, value in (extra_caps or {}).items():
        opts.set_capability(key, value)
    return opts


def create_driver(udid=None, extra_caps=None, max_attempts=2):
    """建立 Appium 会话；失败时给出可操作的提示。"""
    config.ensure_dirs()
    resolved = udid or Adb.resolve_udid()
    log.info("连接 Appium: %s  设备: %s", config.APPIUM_SERVER_URL, resolved)

    last_error = None
    for attempt in range(1, max_attempts + 1):
        try:
            driver = webdriver.Remote(
                command_executor=config.APPIUM_SERVER_URL,
                options=build_options(resolved, extra_caps),
            )
            driver.implicitly_wait(config.IMPLICIT_WAIT)
            log.info("会话已建立: %s", driver.session_id)
            _log_device_info(driver)
            return driver
        except Exception as exc:
            last_error = exc
            log.warning("会话建立失败(第%d次): %s", attempt, _short(exc))
            time.sleep(2)

    raise ConnectionError(
        "无法连接 Appium 服务 %s\n"
        "请检查：\n"
        "  1) Appium 服务是否已启动（appium --address 127.0.0.1 --port 4723）\n"
        "  2) uiautomator2 驱动是否已安装（appium driver list --installed）\n"
        "  3) 设备是否已授权调试（adb devices 显示 device）\n"
        "原始错误: %s" % (config.APPIUM_SERVER_URL, _short(last_error))
    )


def _short(exc, limit=300):
    text = str(exc).replace("\n", " ")
    return text[:limit]


def _log_device_info(driver):
    try:
        caps = driver.capabilities
        log.info("设备信息: 平台 %s | 尺寸 %sx%s | 型号 %s",
                 caps.get("platformVersion"),
                 caps.get("deviceScreenSize", "").split("x")[0]
                 if caps.get("deviceScreenSize") else "?",
                 caps.get("deviceScreenSize", "").split("x")[-1]
                 if caps.get("deviceScreenSize") else "?",
                 caps.get("deviceModel"))
    except Exception:
        pass


# ----------------------------------------------------------------
# 应用启动
# ----------------------------------------------------------------
def launch_app(driver, app_key, adb=None, wait=None, keep_data=True):
    """
    启动 config.APPS 里登记的应用，返回实际包名。

    依次尝试：
      1) Appium 激活/启动
      2) adb am start -n package/activity
      3) adb monkey 走 LAUNCHER
    三者都失败时抛 AppLaunchError，并说明该改 config 的哪一项。
    """
    adb = adb or Adb()
    candidates = config.app_candidates(app_key)
    wait = config.APP_LAUNCH_WAIT if wait is None else wait
    errors = []

    for package, activity in candidates:
        package = package.strip()
        if not package:
            continue
        log.info("启动应用 [%s] -> %s/%s", app_key, package, activity or "<launcher>")

        if config.FORCE_STOP_BEFORE_EACH_CASE and not keep_data:
            adb.force_stop(package)

        # 1) Appium 侧启动
        try:
            if activity:
                driver.start_activity(package, activity)
            else:
                driver.activate_app(package)
        except Exception as exc:
            errors.append("%s(activity=%s) Appium启动失败: %s"
                          % (package, activity or "-", _short(exc, 160)))

        # 等前台切过去
        if _wait_foreground(adb, package, wait):
            _log_foreground(app_key, package, adb)
            return package

        # 2) adb 显式启动
        if activity:
            adb.start_activity(package, activity)
            if _wait_foreground(adb, package, 5):
                _log_foreground(app_key, package, adb)
                return package
            errors.append("%s/%s adb 显式启动后前台不是该应用" % (package, activity))

        # 3) adb monkey
        adb.start_activity(package, "")
        if _wait_foreground(adb, package, 6):
            _log_foreground(app_key, package, adb)
            return package
        errors.append("%s launcher 启动失败（应用可能没有启动图标）" % package)

    raise AppLaunchError(
        "无法启动应用 [%s]。\n"
        "候选包名: %s\n"
        "请用 `adb shell pm list packages` 确认包名，"
        "并修改 config.py 中的 APPS['%s']。\n"
        "尝试记录:\n  %s"
        % (app_key,
           ", ".join(p for p, _ in candidates),
           app_key,
           "\n  ".join(errors) or "无")
    )


def _wait_foreground(adb, package, timeout):
    """轮询等待前台切换到目标包。"""
    deadline = time.time() + max(timeout, 1)
    while time.time() < deadline:
        try:
            if adb.current_package() == package:
                return True
        except AdbError:
            pass
        time.sleep(0.5)
    return False


def _log_foreground(app_key, package, adb):
    try:
        log.info("[%s] 已在前台: %s (%s)", app_key, package, adb.current_activity())
    except Exception:
        log.info("[%s] 已在前台: %s", app_key, package)


def is_app_running(driver, package):
    """应用是否在前台。"""
    try:
        return driver.current_package == package
    except Exception:
        return False


def terminate_app(driver, app_key):
    package = config.APPS[app_key]["package"]
    try:
        driver.terminate_app(package)
    except Exception:
        pass


def quit_driver(driver):
    try:
        if driver:
            driver.quit()
    except Exception:
        pass
