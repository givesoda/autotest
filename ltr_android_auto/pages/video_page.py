# -*- coding: utf-8 -*-
"""
视频页面（本地播放 / 在线播放）
对应用例：Stability_13 视频（默认播放器）、Stability_14 视频（在线视频）、
          Stability_19 浏览器播放在线视频
"""
import time

import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("video")


class NoVideoError(RuntimeError):
    """设备上没有视频资源，用例应跳过。"""


class VideoPage(BasePage):
    MARKER = None

    # ------------------------------------------------------------
    # 本地视频（默认播放器）
    # ------------------------------------------------------------
    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("video")
        self.dismiss_popups(rounds=2)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return self

    def video_count(self):
        if not self.adb:
            return -1
        try:
            return self.adb.media_counts().get("video", 0)
        except Exception:
            return -1

    def ensure_video(self):
        count = self.video_count()
        if count == 0:
            raise NoVideoError(
                "设备上没有视频文件，跳过该用例。\n"
                "请往 /sdcard/DCIM/Camera 放入至少 1 个 mp4 视频。")
        return count

    def open_first_video(self):
        """打开视频列表中的第一个视频。"""
        el = self.find("gallery.first_item", timeout=8)
        if el is None:
            el = self.find("gallery.item_any", timeout=4)
        if el is None:
            raise NoVideoError("没有找到可播放的视频")
        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        return True

    def is_playing(self):
        """播放器是否在播放（进度条在动 / 出现暂停按钮）。"""
        return self.exists("media.pause_button", timeout=2)

    def wait_playback_started(self, timeout=15):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.is_playing():
                return True
            self.sleep(1)
        return False

    def play_for(self, seconds=None):
        """播放指定时长。"""
        seconds = config.duration("video_play") if seconds is None else seconds
        log.info("播放视频 %.0f 秒", seconds)
        self.sleep(seconds)
        return True

    def pause(self):
        return self.tap("media.pause_button", timeout=4, required=False)

    def delete_current(self):
        """删除当前视频。"""
        if self.tap("media.delete_confirm", timeout=4, required=False):
            self.sleep(config.SHORT_WAIT)
            self.tap("media.delete_confirm", timeout=4, required=False)
            self.sleep(config.PAGE_SETTLE_WAIT)
            return True
        # 通过更多菜单
        if self.tap("gallery.more_options", timeout=4, required=False):
            self.sleep(config.SHORT_WAIT)
            if self.tap("media.delete_confirm", timeout=4, required=False):
                self.tap("media.delete_confirm", timeout=4, required=False)
                return True
        log.warning("未找到删除视频入口")
        return False

    # ------------------------------------------------------------
    # 在线视频（YouTube）
    # ------------------------------------------------------------
    def open_online(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("youtube")
        self.dismiss_popups(rounds=3)
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        return self

    def play_online_for(self, seconds=None):
        """
        在线视频：点开首屏第一个视频后播放指定时长。
        网络不可用时由用例层跳过。
        """
        seconds = config.duration("video_online") if seconds is None else seconds
        thumb = self.find_all(
            locators.x('//*[contains(@resource-id, "thumbnail")]'), timeout=8)
        if not thumb:
            thumb = self.find_all(locators.x('(//android.widget.ImageView)[1]'), timeout=4)
        if thumb:
            self.tap_element(thumb[0])
            self.sleep(config.PAGE_SETTLE_WAIT + 2)
        log.info("在线视频播放 %.0f 秒", seconds)
        self.sleep(seconds)
        return True

    def exit_to_home(self):
        self.home()
