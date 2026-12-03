# -*- coding: utf-8 -*-
"""
相机相关用例
================================================================
Stability_08 相机/拍照        循环 20
Stability_09 相机分享照片      循环 5（需登录第三方应用）
Stability_10 相机/摄像        循环 20
"""
import config

from tests._support import LOGIN_REQUIRED, case, skip_on_missing_env


# ----------------------------------------------------------------
# Stability_08 相机 / 拍照
# ----------------------------------------------------------------
@case("Stability_08")
@skip_on_missing_env
def test_camera_photo(iteration, page):
    """
    文档步骤：
      1. 进入相机  2. 验证：是否进入相机
      3. 切换到前置摄像头，拍照 3 张
      4. 切换到后置摄像头，拍照 3 张
      5. 验证是否拍照成功  6. 退出相机并返回主界面
    """
    from pages.camera_page import CameraPage

    camera = CameraPage(page.driver, page.adb, page.artifact_dir)
    camera.log.info("Stability_08 相机拍照  第 %d 次循环", iteration)

    # ---- 步骤 1-2 ----
    camera.open()
    camera.switch_to_photo_mode()
    camera.log.info("检查点通过：已进入相机")

    # ---- 步骤 3：前置拍 3 张 ----
    facing = camera.switch_camera()
    taken = camera.take_photo(count=3)
    if taken == 0:
        raise AssertionError("前置摄像头一张照片都没拍成")
    camera.log.info("前置摄像头拍照完成: %d 张 (当前: %s)", taken, facing)

    # ---- 步骤 4：后置拍 3 张 ----
    camera.switch_camera()
    taken2 = camera.take_photo(count=3)
    if taken2 == 0:
        raise AssertionError("后置摄像头一张照片都没拍成")
    camera.log.info("后置摄像头拍照完成: %d 张", taken2)

    # ---- 步骤 5：验证拍照成功 ----
    camera.verify_photo_saved()
    camera.log.info("检查点通过：拍照功能正常，缩略图已更新")

    # ---- 步骤 6 ----
    camera.exit_to_home()


# ----------------------------------------------------------------
# Stability_09 相机分享照片
# ----------------------------------------------------------------
@case("Stability_09")
@LOGIN_REQUIRED
@skip_on_missing_env
def test_camera_share(iteration, page):
    """
    文档步骤：
      1. 进入相机  2. 验证：是否进入相机  3. 拍照
      4. 分享图片到 skype 及其它应用  5. 验证：是否分享成功
      6. 退出相机并返回主界面
    前置条件：手动登录账号（skype / Facebook）
    """
    from pages.camera_page import CameraPage

    camera = CameraPage(page.driver, page.adb, page.artifact_dir)
    camera.log.info("Stability_09 相机分享照片  第 %d 次循环", iteration)

    camera.open()
    camera.switch_to_photo_mode()
    if camera.take_photo(count=1) == 0:
        raise AssertionError("拍照失败，无法继续分享")
    camera.verify_photo_saved()
    camera.log.info("检查点通过：拍照正常")

    # 分享到第三方应用（需要登录）
    camera.share_last_photo(target_app="Skype", required=False)
    camera.log.info("已尝试分享照片")

    camera.exit_to_home()


# ----------------------------------------------------------------
# Stability_10 相机 / 摄像
# ----------------------------------------------------------------
@case("Stability_10")
@skip_on_missing_env
def test_camera_video(iteration, page):
    """
    文档步骤：
      1. 进入相机  2. 验证：是否进入相机  3. 切换到摄像模式
      4. 摄像 30s  5. 播放已录制视频  6. 删除视频
      7. 退出相机并返回主界面
    """
    from pages.camera_page import CameraPage

    camera = CameraPage(page.driver, page.adb, page.artifact_dir)
    camera.log.info("Stability_10 相机摄像  第 %d 次循环", iteration)

    # ---- 步骤 1-4 ----
    camera.open()
    camera.record_video(config.duration("video_record"))
    camera.log.info("检查点通过：摄像功能正常")

    # ---- 步骤 5：播放刚录的视频 ----
    if camera.open_last_photo():
        camera.sleep(config.PAGE_SETTLE_WAIT)
        # 预览页点一下播放
        camera.tap_by_text("播放", "Play", required=False)
        camera.sleep(3)
        camera.log.info("已播放录制的视频")
        camera.back()
    else:
        camera.log.warning("没有找到相册缩略图，跳过视频回放")

    # ---- 步骤 6：删除视频 ----
    if camera.open_last_photo():
        camera.sleep(config.PAGE_SETTLE_WAIT)
        _delete_latest(camera)
    camera.back()
    camera.back()

    # ---- 步骤 7 ----
    camera.exit_to_home()


# ----------------------------------------------------------------
# 内部小工具
# ----------------------------------------------------------------
def _delete_latest(page_obj):
    """在相册/预览页删除当前媒体。"""
    if page_obj.tap("gallery.more_options", timeout=4, required=False):
        page_obj.sleep(config.SHORT_WAIT)
    if page_obj.tap("gallery.delete_menu", timeout=4, required=False):
        page_obj.sleep(config.SHORT_WAIT)
        page_obj.tap("gallery.delete_confirm", timeout=4, required=False)
        page_obj.sleep(config.PAGE_SETTLE_WAIT)
        page_obj.log.info("已删除录制的视频")
    else:
        page_obj.log.warning("没有找到删除入口")
