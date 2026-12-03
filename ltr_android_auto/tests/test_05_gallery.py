# -*- coding: utf-8 -*-
"""
图库相关用例
================================================================
Stability_11 图库            循环 5
Stability_12 图库照片删除     循环 3
前置条件：设备里有图片（否则用例自动跳过）
"""
import config

from tests._support import case, skip_on_missing_env


# ----------------------------------------------------------------
# Stability_11 图库
# ----------------------------------------------------------------
@case("Stability_11")
@skip_on_missing_env
def test_gallery_browse(iteration, page):
    """
    文档步骤（预置图片）：
      1. 进入图库  2. 验证：是否进入
      3. 进入一个相册  4. 点击打开图片
      5. 滑动浏览图片，持续 1 分钟
      6. 返回主界面
    """
    from pages.gallery_page import GalleryPage

    gallery = GalleryPage(page.driver, page.adb, page.artifact_dir)
    gallery.log.info("Stability_11 图库  第 %d 次循环", iteration)

    # ---- 前置条件：有图片 ----
    count = gallery.ensure_media()
    gallery.log.info("设备图片数量: %s", count)

    # ---- 步骤 1-2 ----
    gallery.open()
    gallery.log.info("检查点通过：已进入图库")

    # ---- 步骤 3-4 ----
    gallery.open_first_album()
    gallery.open_first_photo()
    gallery.log.info("已打开一张图片")

    # ---- 步骤 5：滑动浏览 1 分钟 ----
    gallery.browse_photos(config.duration("gallery_browse"))

    # ---- 步骤 6 ----
    gallery.exit_to_home()
    gallery.log.info("检查点通过：浏览图片无异常")


# ----------------------------------------------------------------
# Stability_12 图库照片删除
# ----------------------------------------------------------------
@case("Stability_12")
@skip_on_missing_env
def test_gallery_delete(iteration, page):
    """
    文档步骤（预置图片）：
      1. 进入图库  2. 验证：是否进入  3. 进入一个相册
      4. 删除 5 张照片  5. 退出图库返回主界面
    """
    from pages.gallery_page import GalleryPage

    gallery = GalleryPage(page.driver, page.adb, page.artifact_dir)
    gallery.log.info("Stability_12 图库照片删除  第 %d 次循环", iteration)

    # ---- 前置条件 ----
    if gallery.ensure_media(minimum=5) < 5:
        import pytest
        pytest.skip("设备图片少于 5 张，无法执行删除 5 张照片的用例")

    # ---- 步骤 1-3 ----
    gallery.open()
    gallery.open_first_album()
    gallery.log.info("检查点通过：已进入图库相册")

    # ---- 步骤 4：删除 5 张 ----
    deleted = gallery.delete_photos(count=5)
    gallery.log.info("检查点通过：删除照片无异常，共删除 %d 张", deleted)

    # ---- 步骤 5 ----
    gallery.exit_to_home()
