# -*- coding: utf-8 -*-
"""
邮件相关用例（都需要已登录邮箱账号，默认跳过）
================================================================
Stability_24 发送邮件   循环 10
Stability_25 查看邮件   循环 5
"""
import config

from tests._support import LOGIN_REQUIRED, case, skip_on_missing_env


# ----------------------------------------------------------------
# Stability_24 发送邮件
# ----------------------------------------------------------------
@case("Stability_24")
@LOGIN_REQUIRED
@skip_on_missing_env
def test_send_email(iteration, page):
    """
    文档步骤（前置：手动登录邮箱）：
      1. 进入邮箱  2. 验证是否进入邮箱  3. 新建邮件
      4. 输入联系人  5. 输入内容  6. 插入附件图片
      7. 发送邮件  8. 退出并返回主界面
    """
    from pages.email_page import EmailPage

    email = EmailPage(page.driver, page.adb, page.artifact_dir)
    email.log.info("Stability_24 发送邮件  第 %d 次循环", iteration)

    # ---- 步骤 1-2 ----
    email.open()
    if not email.is_logged_in():
        import pytest
        pytest.skip("邮箱未登录，跳过【发送邮件】用例（请先手动登录）")
    email.log.info("检查点通过：已进入邮箱")

    # ---- 步骤 3-6 ----
    email.compose()
    email.fill_recipient(config.EMAIL_RECIPIENT)
    email.fill_subject("%s #%d" % (config.EMAIL_SUBJECT, iteration))
    email.fill_body(config.EMAIL_BODY)

    # 插入附件图片（可选，找不到入口就跳过）
    if not email.attach_image():
        email.log.info("没有找到插入附件的入口，跳过插图步骤")

    # ---- 步骤 7 ----
    if not email.send():
        raise AssertionError("邮件发送按钮不可用")
    email.log.info("检查点通过：邮件已发送")

    # ---- 步骤 8 ----
    email.exit_to_home()


# ----------------------------------------------------------------
# Stability_25 查看邮件
# ----------------------------------------------------------------
@case("Stability_25")
@LOGIN_REQUIRED
@skip_on_missing_env
def test_view_email(iteration, page):
    """
    文档步骤：
      1. 进入 email  2. 验证是否进入 email
      3. 点击任意邮件查看看详情  4. 查看下一封邮件
      5. 退出并返回主界面
    """
    from pages.email_page import EmailPage

    email = EmailPage(page.driver, page.adb, page.artifact_dir)
    email.log.info("Stability_25 查看邮件  第 %d 次循环", iteration)

    # ---- 步骤 1-2 ----
    email.open()
    if not email.is_logged_in():
        import pytest
        pytest.skip("邮箱未登录，跳过【查看邮件】用例（请先手动登录）")
    email.log.info("检查点通过：已进入 email")

    # ---- 步骤 3 ----
    email.open_first_mail()
    email.log.info("检查点通过：可正常查看邮件详情")

    # ---- 步骤 4 ----
    email.open_next_mail()

    # ---- 步骤 5 ----
    email.exit_to_home()
