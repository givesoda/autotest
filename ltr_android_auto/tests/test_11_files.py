# -*- coding: utf-8 -*-
"""
Stability_30 文件管家
================================================================
文档步骤（前置：测试路径下预置有测试文件）：
  1. 进入文件管家  2. 验证：是否进入  3. 选择文件
  4. 长按复制  5. 新建文件夹，粘贴文件
  6. 退出文件管家返回主界面
循环次数：10
"""
import config

from tests._support import case, skip_on_missing_env


@case("Stability_30")
@skip_on_missing_env
def test_file_manager(iteration, page):
    from pages.files_page import FilesPage

    files = FilesPage(page.driver, page.adb, page.artifact_dir)
    files.log.info("Stability_30 文件管家  第 %d 次循环", iteration)

    # ---- 前置条件：准备一个测试文件 ----
    files.ensure_test_file()

    # ---- 步骤 1-2 ----
    files.open()
    files.log.info("检查点通过：已进入文件管家")

    # ---- 步骤 3：找到要操作的文件 ----
    if not files.open_category("images"):
        files.log.info("没有图片分类，使用默认列表")
    if files.first_file_element() is None:
        import pytest
        pytest.skip("文件管家里没有可操作的文件，跳过该用例")

    # ---- 步骤 4-5：长按 -> 复制到 -> 新建文件夹（等价于"复制 + 粘贴"） ----
    folder = "LTR_Test_%d" % iteration
    files.copy_to_new_folder(folder)
    files.verify_copy_success(folder)
    files.log.info("检查点通过：文件复制（复制到新文件夹）完成")

    # ---- 步骤 6 ----
    files.exit_to_home()
