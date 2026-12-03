# -*- coding: utf-8 -*-
"""
录音机页面  com.android.soundrecorder
对应用例：Stability_33 录音机
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("recorder")


class RecorderPage(BasePage):
    MARKER = "recorder.record_button"

    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("recorder")
        self.dismiss_popups(rounds=3)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return self

    # ------------------------------------------------------------
    # 录音
    # ------------------------------------------------------------
    def start_recording(self):
        if not self.tap("recorder.record_button", timeout=8, required=False):
            raise AssertionError("录音机界面没有找到【开始录音】按钮")
        self.sleep(config.SHORT_WAIT)
        log.info("开始录音")
        return True

    def recording_elapsed(self):
        """读取计时器文本，如 00:00:05。"""
        el = self.find("recorder.timer", timeout=3)
        if el is None:
            return ""
        try:
            return el.text or ""
        except Exception:
            return ""

    def stop_recording(self, seconds=None):
        """录音指定秒数后停止并保存。"""
        seconds = config.duration("record_audio") if seconds is None else seconds
        log.info("录音 %.0f 秒", seconds)
        self.sleep(seconds)

        # 停止：不同机型是"停止"按钮或再点一次录音键
        stopped = False
        for key in ("recorder.stop_button", "recorder.record_button"):
            if self.tap(key, timeout=4, required=False):
                stopped = True
                break
        if not stopped:
            log.warning("没有找到停止录音的按钮")
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        self.dismiss_popups(rounds=1)
        return stopped

    def record_and_save(self, seconds=None):
        self.start_recording()
        return self.stop_recording(seconds)

    # ------------------------------------------------------------
    # 播放 / 删除
    # ------------------------------------------------------------
    def open_list(self):
        """打开录音列表。"""
        if self.tap("recorder.stop_button", timeout=4, required=False):
            self.sleep(config.PAGE_SETTLE_WAIT)
            return True
        return False

    def play_latest(self):
        el = self.find("recorder.list_item", timeout=6)
        if el is None:
            raise AssertionError("录音列表里没有找到刚录制的文件")
        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT)
        # 播放
        if self.tap("recorder.play_item", timeout=4, required=False):
            self.sleep(config.SHORT_WAIT)
        log.info("已开始播放录音")
        return True

    def delete_latest(self):
        el = self.find("recorder.list_item", timeout=6)
        if el is None:
            log.warning("没有可删除的录音")
            return False
        rect = el.rect
        x = int(rect["x"] + rect["width"] / 2)
        y = int(rect["y"] + rect["height"] / 2)
        self.driver.tap([(x, y)], duration=1300)
        self.sleep(config.PAGE_SETTLE_WAIT)
        if not self.tap("recorder.delete_item", timeout=4, required=False):
            self.tap("files.more_menu", timeout=3, required=False)
            self.sleep(config.SHORT_WAIT)
            if not self.tap("recorder.delete_item", timeout=3, required=False):
                raise AssertionError("没有找到删除录音的入口")
        self.sleep(config.SHORT_WAIT)
        self.tap_by_text(*locators.T("确定", "OK"), *locators.T("删除", "Delete"), required=False)
        self.sleep(config.PAGE_SETTLE_WAIT)
        log.info("已删除录音")
        return True

    def exit_to_home(self):
        self.home()
