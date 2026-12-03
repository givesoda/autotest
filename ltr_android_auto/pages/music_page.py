# -*- coding: utf-8 -*-
"""
音乐播放页面
对应用例：Stability_15 音乐播放、Stability_17 音乐后台播放

说明：部分机型没有独立的本地音乐播放器（本机只有 YouTube Music）。
若实际使用的播放器不同，请修改 config.APPS["music"]。
"""
import time

import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("music")


class NoMusicError(RuntimeError):
    """没有音频资源或播放器不可用，用例应跳过。"""


class MusicPage(BasePage):
    MARKER = None

    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("music")
        self.dismiss_popups(rounds=3)
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        return self

    def audio_count(self):
        if not self.adb:
            return -1
        try:
            return self.adb.media_counts().get("audio", 0)
        except Exception:
            return -1

    def ensure_audio(self):
        count = self.audio_count()
        if count == 0:
            raise NoMusicError(
                "设备上没有音频文件（/sdcard/Music 等），跳过音乐用例。\n"
                "请先往设备放入 mp3/m4a 音频。")
        return count

    # ------------------------------------------------------------
    # 播放本地音乐
    # ------------------------------------------------------------
    def open_local_library(self):
        """切到"音乐库/本地"标签。"""
        for label in locators.T("音乐库", "Library") + locators.T("歌曲", "Songs") \
                + locators.T("设备上的文件", "Device files"):
            loc = locators.t(label)
            if self.exists(loc, timeout=3):
                self.tap(loc, required=False)
                self.sleep(config.PAGE_SETTLE_WAIT)
                return True
        log.info("没有找到本地音乐库入口，尝试直接播放")
        return False

    def play_first_song(self, required=True):
        """播放第一首歌。"""
        self.open_local_library()
        # 歌曲条目：优先找带时长/歌名的行
        candidates = [
            locators.x('(//*[contains(@resource-id, "song")])[1]'),
            locators.x('(//*[contains(@resource-id, "item")])[1]'),
            locators.x('//android.widget.TextView[@text!=""]'),
        ]
        for loc in candidates:
            el = self.find(loc, timeout=4)
            if el is not None:
                self.tap_element(el)
                self.sleep(config.PAGE_SETTLE_WAIT + 1)
                if self.ensure_playing(required=False):
                    return True
        if required:
            raise NoMusicError(
                "未能在音乐 App 中找到可播放的本地歌曲。\n"
                "若使用 YouTube Music 且未登录，会无法播放；"
                "可改用系统自带音乐播放器或关闭该用例。")
        return False

    def ensure_playing(self, required=False):
        """确认已经开始播放。"""
        el = self.find("media.pause_button", timeout=6)
        if el is not None:
            log.info("音乐正在播放")
            return True
        el = self.find("media.play_button", timeout=2)
        if el is not None:
            log.info("找到播放按钮，点一下开始播放")
            self.tap_element(el)
            self.sleep(config.SHORT_WAIT)
            return self.exists("media.pause_button", timeout=4)
        if required:
            raise AssertionError("音乐没有开始播放")
        return False

    def play_pause(self):
        if self.tap("media.pause_button", timeout=3, required=False):
            self.sleep(config.SHORT_WAIT)
            return True
        return self.tap("media.play_button", timeout=3, required=False)

    def next_track(self):
        ok = self.tap("media.next", timeout=5, required=False)
        if ok:
            log.info("切到下一首")
        self.sleep(config.duration("music_gap"))
        return ok

    def previous_track(self):
        ok = self.tap("media.previous", timeout=5, required=False)
        if ok:
            log.info("切到上一首")
        self.sleep(config.duration("music_gap"))
        return ok

    def seek_progress(self, fraction=0.5):
        """拖动进度条到指定比例。"""
        bar = self.find("media.progress_bar", timeout=5)
        if bar is None:
            log.warning("没有找到进度条")
            return False
        try:
            rect = bar.rect
            x = int(rect["x"] + rect["width"] * fraction)
            y = int(rect["y"] + rect["height"] / 2)
            self.driver.tap([(x, y)], duration=80)
            log.info("进度条拖到 %.0f%%", fraction * 100)
            self.sleep(config.SHORT_WAIT)
            return True
        except Exception as exc:
            log.warning("拖动进度条失败: %s", exc)
            return False

    def stop(self):
        """停止播放并退出。"""
        self.play_pause()
        return True

    # ------------------------------------------------------------
    # 后台播放
    # ------------------------------------------------------------
    def play_in_background(self, seconds=None):
        """
        开始播放后切到后台，保持播放指定时长（用例 Stability_17）。
        """
        seconds = config.duration("music_background") if seconds is None else seconds
        self.ensure_playing(required=False)
        self.home()
        log.info("音乐转后台播放 %.0f 秒（%.1f 分钟）", seconds, seconds / 60.0)
        self.sleep(seconds)
        return True

    def is_background_playing(self):
        """用 adb 判断音频是否仍在输出。"""
        if not self.adb:
            return self.exists("media.pause_button", timeout=2)
        try:
            out = self.adb.out("dumpsys audio | grep -m3 -i 'state:started\\|isMusicallyActive'")
            return "started" in out.lower() or "true" in out.lower()
        except Exception:
            return False

    def exit_to_home(self):
        self.home()
