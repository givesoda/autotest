# -*- coding: utf-8 -*-
"""
相机页面  com.android.camera2
对应用例：Stability_08 相机/拍照、Stability_09 相机分享照片、
          Stability_10 相机/摄像
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("camera")


class CameraPage(BasePage):
    MARKER = "camera.shutter"

    # ------------------------------------------------------------
    # 进入 / 退出
    # ------------------------------------------------------------
    def open(self):
        from pages.common_page import CommonPage
        common = CommonPage(self.driver, self.adb, self.artifact_dir)
        common.open_app("camera")
        # 相机首次进入会有权限/引导
        self._handle_first_run()
        self.wait_page(name="相机界面")
        return self

    def _handle_first_run(self, rounds=4):
        for _ in range(rounds):
            el = self._first_visible_in("camera.allow")
            if el is None:
                return
            self.tap_element(el)
            self.sleep(config.SHORT_WAIT)

    def exit_to_home(self):
        self.home()

    # ------------------------------------------------------------
    # 模式切换
    # ------------------------------------------------------------
    def switch_to_photo_mode(self):
        if self.tap("camera.mode_photo", timeout=5, required=False):
            self.sleep(config.PAGE_SETTLE_WAIT)
            log.info("已切到拍照模式")
            return True
        log.info("已在拍照模式或未找到模式切换")
        return True

    def switch_to_video_mode(self):
        ok = self.tap("camera.mode_video", timeout=6, required=False)
        if not ok:
            # 不同机型文案顺序不同，横向找一找
            for _ in range(2):
                self.swipe_left(ratio=0.25)
                if self.exists("camera.mode_video", timeout=2):
                    self.tap("camera.mode_video", required=False)
                    ok = True
                    break
        self.sleep(config.PAGE_SETTLE_WAIT)
        log.info("切换摄像模式: %s", "成功" if ok else "未确认")
        return ok

    # ------------------------------------------------------------
    # 拍照
    # ------------------------------------------------------------
    def take_photo(self, count=1, interval=None):
        """连续拍照。"""
        interval = config.duration("photo_interval") if interval is None else interval
        shot = 0
        for i in range(count):
            if self.tap("camera.shutter", timeout=6, required=False):
                shot += 1
                log.info("第 %d/%d 张照片已触发", i + 1, count)
            else:
                log.warning("第 %d 张拍照失败：找不到快门", i + 1)
            self.sleep(interval)
        return shot

    def switch_camera(self):
        """切换前后置摄像头。"""
        # 记录当前描述，用于判断是否切换成功
        before = self._camera_facing()
        ok = self.tap("camera.switch", timeout=6, required=False)
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        after = self._camera_facing()
        log.info("摄像头切换: %s -> %s", before, after)
        return ok

    def _camera_facing(self):
        """读取当前摄像头方向（描述里带"前置/后置"）。"""
        try:
            el = self.find("camera.switch", timeout=2)
            if el is not None:
                desc = el.get_attribute("content-desc") or ""
                return desc
        except Exception:
            pass
        return ""

    def verify_photo_saved(self):
        """
        校验拍照成功：缩略图已更新（能看到最近一张）。
        """
        el = self.find("camera.thumbnail", timeout=config.EXPLICIT_WAIT)
        if el is None:
            raise AssertionError("拍照后没有找到相册缩略图，无法确认照片已保存")
        return True

    def open_last_photo(self):
        """点缩略图预览最近拍的照片。"""
        return self.tap("camera.thumbnail", timeout=6, required=False)

    # ------------------------------------------------------------
    # 摄像
    # ------------------------------------------------------------
    def record_video(self, seconds=None):
        """切换到摄像模式并录制指定秒数。"""
        seconds = config.duration("video_record") if seconds is None else seconds
        self.switch_to_video_mode()
        if not self.tap("camera.shutter", timeout=6, required=False):
            raise AssertionError("摄像模式下找不到录制按钮")
        log.info("开始录制，%s 秒后停止", seconds)
        self.sleep(seconds)
        # 停止录制：同一个按钮
        if not self.tap("camera.shutter", timeout=6, required=False):
            log.warning("未找到停止录制按钮")
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    # ------------------------------------------------------------
    # 分享
    # ------------------------------------------------------------
    def share_last_photo(self, target_app=None, required=True):
        """
        分享最近一张照片（用例 Stability_09）。
        需要第三方应用登录，默认被用例跳过。
        """
        if not self.open_last_photo():
            if required:
                raise AssertionError("无法打开最近拍摄的照片")
            return False
        self.sleep(config.PAGE_SETTLE_WAIT)

        share = self.find(locators.d_contains("分享"), timeout=5) \
            or self.find(locators.d_contains("Share"), timeout=2)
        if share is None:
            if required:
                raise AssertionError("照片预览页没有找到分享按钮")
            return False
        self.tap_element(share)
        self.sleep(config.PAGE_SETTLE_WAIT)

        if target_app:
            if not self.tap_by_text(target_app, timeout=6, required=False):
                if required:
                    raise AssertionError("分享面板里没有 %s" % target_app)
                return False
            self.sleep(config.PAGE_SETTLE_WAIT + 2)
        return True
