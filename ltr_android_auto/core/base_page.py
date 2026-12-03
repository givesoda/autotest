# -*- coding: utf-8 -*-
"""
页面基类
================================================================
所有页面对象都继承 BasePage。这里集中处理：

  * 多候选定位（resource-id -> content-desc -> 中英文文案 -> XPath）
  * 显式轮询等待，避免"界面还没出来就断言失败"
  * 点击（按元素中心坐标点击，规避控件不可点击的问题）
  * 文本输入（含中文输入兜底）
  * 滑动、返回、回桌面、最近任务
  * 自动点掉系统/应用引导弹窗
  * 截图、页面源码留存、崩溃检测
"""
import os
import time

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
    WebDriverException,
)

import config
import locators
from core import logger

log = logger.get("page")


class ElementNotFound(AssertionError):
    """元素没找到（断言失败的一种，报告里会显示为用例失败）。"""


class BasePage(object):
    """页面对象基类。"""

    # 子类可覆盖：本页面的"标志性元素"，用于确认已经到达该页面
    MARKER = None

    def __init__(self, driver, adb=None, artifact_dir=None):
        self.driver = driver
        self.adb = adb
        self.artifact_dir = artifact_dir or config.SCREENSHOT_DIR
        self.log = log

    # ============================================================
    # 定位解析
    # ============================================================
    def _resolve(self, key):
        """把元素名解析成候选定位列表。"""
        if key is None:
            raise ValueError("定位 key 不能为 None")
        if isinstance(key, tuple) and len(key) == 2:
            return [key]
        if isinstance(key, list):
            return key
        if key in locators.LOCATORS:
            candidates = locators.LOCATORS[key]
            if candidates is None:
                raise ValueError(
                    "定位 '%s' 需要在运行时生成，请用页面对象里的方法构造" % key)
            return candidates if isinstance(candidates, list) else [candidates]
        raise KeyError(
            "locators.py 中没有定义定位 '%s'，请补充一条候选" % key)

    # ============================================================
    # 查找
    # ============================================================
    def find(self, key, timeout=None, required=False):
        """
        轮询查找元素，返回第一个可见元素；找不到返回 None。
        required=True 时找不到直接抛 ElementNotFound。
        """
        timeout = config.EXPLICIT_WAIT if timeout is None else timeout
        candidates = self._resolve(key)
        deadline = time.time() + max(timeout, 0)
        last_error = None

        while True:
            for by, value in candidates:
                try:
                    elements = self.driver.find_elements(by, value)
                except (NoSuchElementException, StaleElementReferenceException):
                    continue
                except WebDriverException as exc:
                    last_error = exc
                    continue
                for el in elements:
                    try:
                        if not el.is_displayed():
                            continue
                        # 过滤掉"存在但不可见"的占位节点（bounds 为 0），
                        # 否则按中心点点击会点到 (0,0)，表现为"点了没反应"
                        rect = el.rect
                        if rect.get("width", 0) <= 0 or rect.get("height", 0) <= 0:
                            continue
                        return el
                    except StaleElementReferenceException:
                        continue
                    except WebDriverException:
                        continue
            if time.time() >= deadline:
                break
            time.sleep(0.4)

        if required:
            raise ElementNotFound(
                "找不到元素 '%s'\n候选定位: %s%s"
                % (key, _pretty(candidates),
                   ("\n最后错误: %s" % str(last_error)[:200]) if last_error else "")
            )
        return None

    def find_all(self, key, timeout=None):
        """返回某定位下的全部可见元素。"""
        timeout = config.EXPLICIT_WAIT if timeout is None else timeout
        candidates = self._resolve(key)
        deadline = time.time() + max(timeout, 0)
        from selenium.webdriver.support.ui import WebDriverWait
        while True:
            for by, value in candidates:
                try:
                    elements = [e for e in self.driver.find_elements(by, value)
                                if _displayed(e)]
                except WebDriverException:
                    elements = []
                if elements:
                    return elements
            if time.time() >= deadline:
                return []
            time.sleep(0.4)

    def exists(self, key, timeout=None):
        return self.find(key, timeout=timeout) is not None

    def wait_gone(self, key, timeout=None):
        """等待元素消失。"""
        timeout = config.EXPLICIT_WAIT if timeout is None else timeout
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.find(key, timeout=0.5) is None:
                return True
            time.sleep(0.3)
        return False

    # ============================================================
    # 点击
    # ============================================================
    def tap(self, key, timeout=None, required=True, settle=None):
        """点击元素中心。"""
        el = self.find(key, timeout=timeout, required=required)
        if el is None:
            return False
        self.tap_element(el)
        self.sleep(config.ACTION_INTERVAL if settle is None else settle)
        return True

    def tap_element(self, element):
        """按元素中心坐标点击 —— 控件本身不可点击时也能生效。"""
        try:
            rect = element.rect
            x = int(rect["x"] + rect["width"] / 2)
            y = int(rect["y"] + rect["height"] / 2)
            self.driver.tap([(x, y)], duration=80)
        except Exception:
            try:
                element.click()
            except Exception as exc:
                self.log.debug("点击失败: %s", exc)

    def long_press(self, key, duration_ms=1200, timeout=None, required=True):
        """长按元素中心。"""
        el = self.find(key, timeout=timeout, required=required)
        if el is None:
            return False
        rect = el.rect
        x = int(rect["x"] + rect["width"] / 2)
        y = int(rect["y"] + rect["height"] / 2)
        self.driver.tap([(x, y)], duration=duration_ms)
        self.sleep(config.ACTION_INTERVAL)
        return True

    def tap_xy(self, x, y, settle=None):
        self.driver.tap([(int(x), int(y))], duration=80)
        self.sleep(config.ACTION_INTERVAL if settle is None else settle)

    def tap_by_text(self, *texts, timeout=None, required=True):
        """按文案点击（中英文都可传）。"""
        loc = locators.t(*_flatten(texts))
        return self.tap(loc, timeout=timeout, required=required)

    # ============================================================
    # 输入
    # ============================================================
    def type_text(self, key, text, clear_first=True, timeout=None, required=True):
        """点开输入框并输入文本。"""
        el = self.find(key, timeout=timeout, required=required)
        if el is None:
            return False
        try:
            el.click()
        except Exception:
            self.tap_element(el)
        self.sleep(config.IME_WAIT)

        if clear_first:
            self.clear_text(el)

        try:
            el.send_keys(text)
        except WebDriverException:
            # 中文/特殊字符时走 uiautomator 的 type
            try:
                self.driver.execute_script("mobile: type", {"text": text})
            except Exception as exc:
                self.log.warning("输入文本失败: %s", str(exc)[:200])
                return False
        self.sleep(config.IME_WAIT)
        return True

    def clear_text(self, element):
        try:
            element.clear()
        except Exception:
            try:
                text = element.text or ""
                element.send_keys(("\b") * (len(text) + 4))
            except Exception:
                pass

    def hide_keyboard(self):
        try:
            if self.driver.is_keyboard_shown():
                self.driver.hide_keyboard()
                self.sleep(config.IME_WAIT)
        except Exception:
            pass

    def press_enter(self):
        """按下回车（用于搜索框、网址栏提交）。"""
        try:
            self.driver.press_keycode(66)   # KEYCODE_ENTER
        except Exception:
            pass
        self.sleep(config.SHORT_WAIT)

    # ============================================================
    # 手势
    # ============================================================
    def swipe_up(self, ratio=0.35, duration=300):
        """向上滑（内容下移，看到后面的内容）。"""
        self._swipe_vertical(-abs(ratio), duration)

    def swipe_down(self, ratio=0.35, duration=300):
        self._swipe_vertical(abs(ratio), duration)

    def _swipe_vertical(self, ratio, duration):
        size = self.driver.get_window_size()
        w, h = size["width"], size["height"]
        x = int(w * 0.5)
        start_y = int(h * (0.75 if ratio < 0 else 0.3))
        end_y = int(h * (0.75 + ratio if ratio < 0 else 0.3 + ratio))
        end_y = max(int(h * 0.08), min(int(h * 0.92), end_y))
        self.driver.swipe(x, start_y, x, end_y, duration)
        self.sleep(config.ACTION_INTERVAL)

    def swipe_left(self, ratio=0.5, duration=300):
        size = self.driver.get_window_size()
        w, h = size["width"], size["height"]
        y = int(h * 0.5)
        self.driver.swipe(int(w * 0.85), y, int(w * (0.85 - ratio)), y, duration)
        self.sleep(config.ACTION_INTERVAL)

    def swipe_right(self, ratio=0.5, duration=300):
        size = self.driver.get_window_size()
        w, h = size["width"], size["height"]
        y = int(h * 0.5)
        self.driver.swipe(int(w * 0.15), y, int(w * (0.15 + ratio)), y, duration)
        self.sleep(config.ACTION_INTERVAL)

    def scroll_to(self, key, max_swipes=6, timeout=2):
        """向下滑动直到元素出现。"""
        for _ in range(max_swipes):
            if self.exists(key, timeout=timeout):
                return True
            self.swipe_up()
        return self.exists(key, timeout=timeout)

    # ============================================================
    # 系统按键
    # ============================================================
    def back(self, settle=None):
        self.driver.press_keycode(4)
        self.sleep(config.SHORT_WAIT if settle is None else settle)

    def home(self, settle=None):
        self.driver.press_keycode(3)
        self.sleep(config.PAGE_SETTLE_WAIT if settle is None else settle)

    def recents(self, settle=None):
        self.driver.press_keycode(187)
        self.sleep(config.PAGE_SETTLE_WAIT if settle is None else settle)

    # ============================================================
    # 弹窗处理
    # ============================================================
    def dismiss_popups(self, rounds=3, keys=None):
        """
        自动点掉常见系统/应用弹窗（权限、引导、广告位）。

        实现要点：先取一次页面源码做"文案是否存在"的预筛，
        只有确实出现候选文案时才去定位并点击。
        这样没有弹窗时只多花一次 page_source 的时间，
        不会因为反复遍历界面导致每条用例多等几十秒。
        """
        if not config.AUTO_DISMISS_POPUPS:
            return 0

        handled = 0
        for _ in range(rounds):
            labels = locators.popup_labels()
            try:
                source = self.driver.page_source
            except WebDriverException:
                return handled

            target = None
            for label in labels:
                if label and label in source:
                    target = label
                    break
            if target is None:
                return handled

            el = self.find(locators.popup_locator(target), timeout=2)
            if el is None:
                # 文案在源码里但找不到可见元素（可能在不可见层），换下一个
                return handled
            self.log.info("自动关闭弹窗: 点击【%s】", target)
            self.tap_element(el)
            handled += 1
            self.sleep(1.0)
        return handled

    def _first_visible_in(self, key):
        """只尝试一次快速查找（弹窗处理要快）。"""
        try:
            for by, value in self._resolve(key):
                for el in self.driver.find_elements(by, value):
                    if _displayed(el):
                        return el
        except WebDriverException:
            pass
        return None

    # ============================================================
    # 页面确认
    # ============================================================
    def wait_page(self, marker=None, timeout=None, name="页面"):
        """等待页面标志元素出现，确认已到达。"""
        marker = marker or self.MARKER
        if marker is None:
            return True
        el = self.find(marker, timeout=timeout)
        if el is None:
            raise ElementNotFound(
                "未能进入%s：等待标志元素 '%s' 超时。"
                "如界面语言/机型不同，请在 locators.py 中补充该元素的候选定位。"
                % (name, marker)
            )
        return True

    def assert_visible(self, key, timeout=None, message=None):
        el = self.find(key, timeout=timeout)
        if el is None:
            raise ElementNotFound(message or ("期望元素 '%s' 未出现" % key))
        return el

    def assert_text_present(self, text, timeout=None):
        loc = locators.t_contains(text)
        el = self.find(loc, timeout=timeout)
        if el is None:
            raise ElementNotFound("期望界面出现文本 '%s'，但没有找到" % text)
        return el

    # ============================================================
    # 崩溃 / ANR 检测
    # ============================================================
    def check_no_crash(self, app_package=None):
        """
        检测是否有 ANR / 崩溃弹窗。发现则抛断言，便于报告定位。
        """
        if not config.FAIL_ON_CRASH:
            return True
        el = self._first_visible_in("system.anr_dialog")
        if el is not None:
            text = ""
            try:
                text = el.text
            except Exception:
                pass
            self.screenshot("anr_dialog")
            raise AssertionError("检测到应用无响应(ANR)：%s" % (text or "对话框"))
        return True

    # ============================================================
    # 附件：截图 / 页面源码
    # ============================================================
    def screenshot(self, name, subdir=None):
        """保存截图并返回路径（失败不抛异常，避免影响用例结论）。"""
        try:
            directory = self.artifact_dir
            if subdir:
                directory = os.path.join(directory, subdir)
            os.makedirs(directory, exist_ok=True)
            safe = "".join(c if (c.isalnum() or c in "-_") else "_" for c in str(name))
            stamp = time.strftime("%H%M%S")
            path = os.path.join(directory, "%s_%s.png" % (safe, stamp))
            self.driver.save_screenshot(path)
            self.log.info("截图: %s", path)
            return path
        except Exception as exc:
            self.log.warning("截图失败: %s", exc)
            return None

    def dump_page_source(self, name="page"):
        """保存原始页面源码，定位不准时用它补 locators。"""
        try:
            os.makedirs(config.PAGE_SOURCE_DIR, exist_ok=True)
            safe = "".join(c if (c.isalnum() or c in "-_") else "_" for c in str(name))
            stamp = time.strftime("%H%M%S")
            path = os.path.join(config.PAGE_SOURCE_DIR, "%s_%s.xml" % (safe, stamp))
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(self.driver.page_source)
            self.log.info("页面源码: %s", path)
            return path
        except Exception as exc:
            self.log.warning("保存页面源码失败: %s", exc)
            return None

    def save_failure_artifacts(self, tag):
        """失败时统一留存截图 + 页面源码。"""
        self.screenshot(tag)
        if config.PAGE_SOURCE_ON_FAILURE:
            self.dump_page_source(tag)

    # ============================================================
    # 小工具
    # ============================================================
    def sleep(self, seconds):
        time.sleep(max(0.0, float(seconds)))

    def current_package(self):
        try:
            return self.driver.current_package
        except Exception:
            return ""

    def wait_package(self, package, timeout=None):
        """等待前台切到指定应用。"""
        timeout = config.EXPLICIT_WAIT if timeout is None else timeout
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.current_package() == package:
                return True
            time.sleep(0.4)
        return False

    def back_to_home(self, checks=3):
        """回到桌面（多次返回直到看到桌面）。"""
        for _ in range(checks):
            if self.current_package() in ("com.android.launcher3", "com.google.android.apps.nexuslauncher"):
                return True
            self.back()
        self.home()
        return True


# ----------------------------------------------------------------
# 模块级工具
# ----------------------------------------------------------------
def _displayed(element):
    try:
        return element.is_displayed()
    except StaleElementReferenceException:
        return False
    except WebDriverException:
        return False


def _flatten(items):
    result = []
    for item in items:
        if isinstance(item, (list, tuple)):
            result.extend(item)
        else:
            result.append(item)
    return result


def _pretty(candidates):
    return "; ".join("%s=%s" % (by, str(value)[:90]) for by, value in candidates)
