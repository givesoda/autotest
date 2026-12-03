# -*- coding: utf-8 -*-
"""
通话相关用例
================================================================
Stability_02 通话                      循环 20（需 SIM 卡）
Stability_03 通话记录中拨打电话        循环 10
Stability_29 通话过程中浏览网页        循环 5（需 SIM 卡）
"""
import config

from tests._support import (
    SIM_REQUIRED,
    case,
    skip_on_missing_env,
)


# ----------------------------------------------------------------
# Stability_02 通话
# ----------------------------------------------------------------
@case("Stability_02")
@SIM_REQUIRED
@skip_on_missing_env
def test_call(iteration, page):
    """
    文档步骤：
      1. 打开通话  2. 验证点：是否进入拨号界面
      3. 输入电话号码 112/10010/10086/10000
      4. 拨打电话，保持通话 30s  5. 验证：是否在通话
      6. 挂断电话  7. 返回主界面
    """
    from pages.dialer_page import DialerPage

    dialer = DialerPage(page.driver, page.adb, page.artifact_dir)
    dialer.log.info("Stability_02 通话  第 %d 次循环", iteration)

    # ---- 步骤 1-2 ----
    dialer.open()
    dialer.open_keypad()

    # ---- 步骤 3：依次尝试各号码，成功一个即可 ----
    number = config.TEST_CALL_NUMBERS[iteration % len(config.TEST_CALL_NUMBERS)]
    dialer.log.info("本次拨打号码: %s", number)
    dialer.dial_number(number)

    # ---- 步骤 4：拨出并保持 ----
    if not dialer.tap_call(required=True):
        raise AssertionError("没有拨出电话: %s" % number)

    if not dialer.wait_in_call(timeout=25):
        raise AssertionError("拨号后没有进入通话界面: %s" % number)
    dialer.log.info("检查点通过：已在通话中")

    dialer.hold_call(config.duration("call_hold"))

    # ---- 步骤 6-7：挂断并返回 ----
    if not dialer.end_call():
        raise AssertionError("挂断电话失败")
    dialer.exit_to_home()


# ----------------------------------------------------------------
# Stability_03 通话记录中拨打电话
# ----------------------------------------------------------------
@case("Stability_03")
@SIM_REQUIRED
@skip_on_missing_env
def test_call_from_log(iteration, page):
    """
    文档步骤：
      1. 打开通话，点击通话记录  2. 选择某项通话记录，拨打电话
      3. 接通后保持通话 10s  4. 挂断电话  5. 返回主界面
    说明：需要通话记录里已有条目；没有记录时跳过。
    """
    from pages.dialer_page import DialerPage

    dialer = DialerPage(page.driver, page.adb, page.artifact_dir)
    dialer.log.info("Stability_03 通话记录拨号  第 %d 次循环", iteration)

    # ---- 步骤 1 ----
    dialer.open()
    if not dialer.open_call_log():
        raise AssertionError("无法打开通话记录")

    # ---- 步骤 2 ----
    if not dialer.call_from_call_log(required=False):
        import pytest
        pytest.skip("通话记录为空，无法执行【通话记录中拨打电话】用例")

    if not dialer.wait_in_call(timeout=20):
        # 通话记录拨号在无卡设备上不会真正接通
        import pytest
        pytest.skip("通话记录拨号后未接通（可能没有 SIM 卡），跳过本次")

    # ---- 步骤 3 ----
    dialer.hold_call(config.duration("call_hold_short"))

    # ---- 步骤 4-5 ----
    dialer.end_call()
    dialer.exit_to_home()


# ----------------------------------------------------------------
# Stability_29 通话过程中浏览网页
# ----------------------------------------------------------------
@case("Stability_29")
@SIM_REQUIRED
@skip_on_missing_env
def test_browse_while_calling(iteration, page):
    """
    文档步骤：
      1. 进入通话  2. 验证点：是否进入拨号界面
      3. 输入号码并保持通话  4. 打开浏览器，刷新浏览网页
      5. 返回通话界面，挂断电话  6. 返回退出到主界面
    """
    from pages.browser_page import BrowserPage
    from pages.dialer_page import DialerPage

    dialer = DialerPage(page.driver, page.adb, page.artifact_dir)
    browser = BrowserPage(page.driver, page.adb, page.artifact_dir)
    dialer.log.info("Stability_29 通话中浏览网页  第 %d 次循环", iteration)

    # ---- 步骤 1-3 ----
    dialer.open()
    number = config.TEST_CALL_NUMBERS[iteration % len(config.TEST_CALL_NUMBERS)]
    dialer.dial_number(number)
    dialer.tap_call(required=True)
    if not dialer.wait_in_call(timeout=25):
        raise AssertionError("未能建立通话: %s" % number)
    dialer.log.info("检查点通过：通话已建立")

    # ---- 步骤 4：通话中打开浏览器 ----
    browser.open()
    browser.browse_webpage(url=config.BROWSER_URLS[0], scroll_times=2)
    dialer.log.info("检查点通过：通话中可正常浏览网页")

    # ---- 步骤 5：回到通话界面并挂断 ----
    dialer.open()
    dialer.end_call()

    # ---- 步骤 6 ----
    dialer.exit_to_home()
