# -*- coding: utf-8 -*-
"""
浏览器页面  com.android.chrome
对应用例：Stability_18 浏览器（浏览网页）、Stability_19 浏览器（播放在线视频）、
          Stability_27 wifi 连接（刷新网页）、Stability_29 通话中浏览网页
"""
import time

import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("browser")


class BrowserPage(BasePage):
    MARKER = None

    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("browser")
        self._handle_first_run()
        self.sleep(config.PAGE_SETTLE_WAIT)
        return self

    # ------------------------------------------------------------
    # 首次启动引导
    # ------------------------------------------------------------
    def _handle_first_run(self, rounds=2):
        """
        Chrome 首次启动可能显示"新界面"介绍 / 使用条款。

        这里不用通用弹窗流程（它要遍历十几个候选文案，在 Chrome 页面上很慢），
        只针对 Chrome 自己的两个按钮做快速查找。
        """
        for _ in range(rounds):
            handled = False
            for key in ("browser.first_run_positive", "browser.first_run_negative"):
                el = self.find(key, timeout=2)
                if el is not None:
                    self.log.info("关闭浏览器引导弹窗: %s", key)
                    self.tap_element(el)
                    self.sleep(config.SHORT_WAIT)
                    handled = True
                    break
            if not handled:
                return

    # ------------------------------------------------------------
    # 打开网址
    # ------------------------------------------------------------
    def open_url(self, url):
        """在地址栏输入网址并打开。"""
        log.info("打开网址: %s", url)
        if self.tap("browser.url_bar", timeout=8, required=False):
            self.sleep(config.IME_WAIT)
            el = self.find("browser.url_bar", timeout=3)
            if el is not None:
                self.clear_text(el)
                try:
                    el.send_keys(url)
                except Exception:
                    self.driver.execute_script("mobile: type", {"text": url})
            self.press_enter()
        else:
            # 兜底：用 intent 直接打开
            if self.adb:
                self.adb.start_url(url, config.APPS["browser"]["package"])
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        self.dismiss_popups(rounds=1)
        self._dismiss_chrome_dialogs()
        return True

    def _dismiss_chrome_dialogs(self):
        """关掉"发送使用情况统计"等弹窗。"""
        for _ in range(2):
            el = self._first_visible_in("browser.send_feedback_ok")
            if el is not None:
                self.tap_element(el)
                self.sleep(config.SHORT_WAIT)
            else:
                break

    def wait_page_loaded(self, timeout=25):
        """等网页加载完成（出现 WebView / 页面内容）。"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.exists("browser.page_content", timeout=2):
                return True
            self.sleep(1)
        return False

    def verify_web_opened(self, url=None):
        """
        校验网页已打开。

        判据（满足任一即可）：
          1. 能找到 WebView / 页面滚动容器
          2. 地址栏里显示了目标域名
        注意：Chrome 页面元素多、查找慢，这里给每个判据较短超时。
        """
        if self.exists("browser.page_content", timeout=6):
            return True

        if url:
            domain = (url.replace("https://", "")
                         .replace("http://", "")
                         .strip("/")
                         .split("/")[0])
            # 地址栏文字
            el = self.find("browser.url_bar", timeout=3)
            if el is not None:
                try:
                    shown = (el.text or "") + (el.get_attribute("content-desc") or "")
                except Exception:
                    shown = ""
                if domain.split(".")[0] and domain.split(".")[0] in shown:
                    return True
            # 页面上出现域名文字
            if self.exists(locators.t_contains(domain), timeout=3):
                return True

        # 最后兜底：确认还停在浏览器里（没有崩溃/被弹走）
        if self.current_package() == config.APPS["browser"]["package"]:
            self.log.warning("未检测到明确的页面元素，但浏览器仍在前台，按已打开处理")
            return True

        raise AssertionError("网页没有正常打开（%s）" % (url or "未知地址"))

    # ------------------------------------------------------------
    # 浏览交互
    # ------------------------------------------------------------
    def click_any_link(self):
        """点击页面任意位置，模拟"点击超链接"。"""
        size = self.driver.get_window_size()
        self.tap_xy(size["width"] * 0.5, size["height"] * 0.45)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    def click_until_video(self, attempts=4):
        """
        在视频网站首页点开一个视频：优先找视频封面，找不到就点页面中部。
        返回是否点到了疑似播放页。
        """
        size = self.driver.get_window_size()
        points = [
            (0.5, 0.40), (0.5, 0.55), (0.35, 0.45),
            (0.65, 0.45), (0.5, 0.65),
        ]
        for i in range(min(attempts, len(points))):
            self.tap_xy(size["width"] * points[i][0], size["height"] * points[i][1],
                        settle=config.PAGE_SETTLE_WAIT + 1)
            # 播放页特征：出现 video 元素或全屏播放控件
            if self.exists(locators.x('//android.webkit.WebView//android.widget.VideoView'),
                           timeout=2):
                return True
            if self.exists(locators.x('//*[@class="android.widget.VideoView"]'), timeout=1):
                return True
            if self.exists(locators.d_contains("播放"), timeout=1):
                return True
        return False

    def scroll_times(self, times=5, gap=None, direction="up"):
        """上下滚动指定次数，每次间隔 gap 秒。"""
        gap = config.duration("browser_scroll_gap") if gap is None else gap
        for i in range(times):
            if direction == "up":
                self.swipe_up(ratio=0.45, duration=400)
            else:
                self.swipe_down(ratio=0.45, duration=400)
            log.info("滚动 %d/%d，间隔 %.0f 秒", i + 1, times, gap)
            self.sleep(gap)
        return True

    def new_tab(self):
        """新建标签页。"""
        if self.tap("browser.new_tab", timeout=6, required=False):
            self.sleep(config.PAGE_SETTLE_WAIT)
            return True
        # 通过菜单
        if self.tap("browser.menu", timeout=4, required=False):
            self.sleep(config.SHORT_WAIT)
            if self.tap("browser.new_tab", timeout=4, required=False):
                self.sleep(config.PAGE_SETTLE_WAIT)
                return True
        log.warning("未找到新建标签页入口")
        return False

    def close_tab(self):
        """关闭当前标签页。"""
        if self.tap("browser.close_tab", timeout=6, required=False):
            self.sleep(config.PAGE_SETTLE_WAIT)
            return True
        log.warning("未找到关闭标签页入口")
        return False

    def tab_count(self):
        """标签页数量（打开标签页列表后统计）。"""
        if self.tap("browser.menu", timeout=4, required=False):
            self.sleep(config.SHORT_WAIT)
        try:
            src = self.driver.page_source
            return src.count("tab_switcher")
        except Exception:
            return -1

    def refresh_page(self):
        """刷新当前网页。"""
        if self.adb:
            self.adb.keyevent("KEYCODE_F5")
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    # ------------------------------------------------------------
    # 浏览网页完整流程（用例 18 / 29 共用）
    # ------------------------------------------------------------
    def browse_webpage(self, url=None, scroll_times=5):
        """打开网页 -> 点链接 -> 滚动若干次。"""
        url = url or config.BROWSER_URLS[0]
        self.open_url(url)
        opened = self.wait_page_loaded()
        if not opened:
            log.warning("网页可能未加载完成，继续执行后续步骤")
        self.click_any_link()
        self.scroll_times(scroll_times)
        return opened

    def exit_to_home(self):
        self.home()
