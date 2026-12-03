# -*- coding: utf-8 -*-
"""
图库页面  com.google.android.apps.photos（可换成任意图库）
对应用例：Stability_11 图库、Stability_12 图库照片删除
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("gallery")


class NoMediaError(RuntimeError):
    """设备上没有可用于操作的图片，用例应跳过而不是失败。"""


class GalleryPage(BasePage):
    MARKER = None

    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("gallery")
        self.dismiss_popups(rounds=2)
        # 相册 App 首屏可能需要切到"照片"标签
        if self.exists("gallery.tab_photos", timeout=3):
            self.tap("gallery.tab_photos", required=False)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return self

    # ------------------------------------------------------------
    # 前置条件：有没有图片
    # ------------------------------------------------------------
    def media_count(self):
        """从 adb 侧统计图片数量（比读界面可靠）。"""
        if not self.adb:
            return -1
        try:
            return self.adb.media_counts().get("image", 0)
        except Exception:
            return -1

    def ensure_media(self, minimum=1):
        """没有图片时抛 NoMediaError，让用例跳过。"""
        count = self.media_count()
        if count == 0 and config.MEDIA_REQUIRED_FOR_GALLERY:
            raise NoMediaError(
                "设备上没有图片，跳过图库用例。\n"
                "请先往 /sdcard/DCIM/Camera 放入至少 %d 张图片，"
                "或把 config.MEDIA_REQUIRED_FOR_GALLERY 设为 False。" % minimum)
        return count

    # ------------------------------------------------------------
    # 浏览
    # ------------------------------------------------------------
    def open_first_album(self):
        """进入第一个相册（没有相册界面的 App 直接当成功）。"""
        el = self.find("gallery.first_item", timeout=6)
        if el is None:
            return False
        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    def open_first_photo(self):
        """点开一张照片大图。"""
        el = self.find("gallery.first_item", timeout=6)
        if el is None:
            # 再试一次通用图片
            el = self.find("gallery.item_any", timeout=3)
        if el is None:
            raise NoMediaError("图库里没有可打开的照片")
        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    def browse_photos(self, seconds=None):
        """滑动浏览图片，持续指定时长。"""
        seconds = config.duration("gallery_browse") if seconds is None else seconds
        log.info("滑动浏览图片 %.0f 秒", seconds)
        import time
        end = time.time() + seconds
        direction = "left"
        while time.time() < end:
            if direction == "left":
                self.swipe_left(ratio=0.6, duration=400)
                direction = "right"
            else:
                self.swipe_right(ratio=0.6, duration=400)
                direction = "left"
            self.sleep(1.5)
        return True

    # ------------------------------------------------------------
    # 删除
    # ------------------------------------------------------------
    def delete_photos(self, count=5):
        """删除指定数量的照片。"""
        deleted = 0
        for i in range(count):
            if not self._open_photo_from_grid(i):
                log.warning("第 %d 张照片打不开，停止删除", i + 1)
                break
            if self._delete_current_photo():
                deleted += 1
                log.info("已删除第 %d 张照片", deleted)
            else:
                log.warning("第 %d 张照片删除失败", i + 1)
                self.back()
            self.sleep(config.SHORT_WAIT)
        if deleted == 0:
            raise AssertionError("一张照片也没删除成功")
        return deleted

    def _open_photo_from_grid(self, index):
        items = self.find_all("gallery.item_any", timeout=5)
        if not items or index >= len(items):
            return False
        self.tap_element(items[index])
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    def _delete_current_photo(self):
        """
        在大图页触发删除并确认。

        Google 相册的大图页底部直接有"移至回收站"按钮，
        先直接点它；没有的话再走 ⋮ 菜单。
        """
        triggered = self.tap("gallery.delete_menu", timeout=4, required=False)

        if not triggered:
            if not self.tap("gallery.more_options", timeout=4, required=False):
                return False
            self.sleep(config.SHORT_WAIT)
            if not self.tap("gallery.delete_menu", timeout=4, required=False):
                return False

        self.sleep(config.SHORT_WAIT)
        # 可能弹出"要移到回收站吗"的确认框
        self.tap("gallery.delete_confirm", timeout=4, required=False)
        self.sleep(config.PAGE_SETTLE_WAIT)
        self.dismiss_popups(rounds=1)
        return True

    def exit_to_home(self):
        self.home()
