# -*- coding: utf-8 -*-
"""
浏览器相关用例
================================================================
Stability_18 浏览器（浏览网页）      循环 20
Stability_19 浏览器（播放在线视频）  循环 1（需联网）
前置条件：https://www.baidu.com / https://www.bilibili.com
"""
import config

from tests._support import case, require_network, skip_on_missing_env


# ----------------------------------------------------------------
# Stability_18 浏览器（浏览网页）
# ----------------------------------------------------------------
@case("Stability_18")
@skip_on_missing_env
def test_browser_webpage(iteration, page):
    """
    文档步骤：
      1. 通过浏览器打开前提条件中的网页  2. 验证是否进入
      3. 点击任意超链接  4. 上下滚动 5 次，每次间隔 10s
      5. 新建标签页  6. 打开前提条件中的网页
      7. 上下滚动 5 次，每次间隔 10s  8. 关闭新建标签页
      9. 退出浏览器
    """
    from pages.browser_page import BrowserPage

    browser = BrowserPage(page.driver, page.adb, page.artifact_dir)
    browser.log.info("Stability_18 浏览器浏览网页  第 %d 次循环", iteration)

    url = config.BROWSER_URLS[iteration % len(config.BROWSER_URLS)]
    url2 = config.BROWSER_URLS[(iteration + 1) % len(config.BROWSER_URLS)]

    # ---- 步骤 1-2：打开网页并验证 ----
    browser.open()
    browser.open_url(url)
    browser.verify_web_opened(url)
    browser.log.info("检查点通过：网页已打开 %s", url)

    # ---- 步骤 3：点击任意超链接 ----
    browser.click_any_link()

    # ---- 步骤 4：上下滚动 5 次，间隔 10s ----
    browser.scroll_times(5, gap=config.duration("browser_scroll_gap"))
    browser.log.info("第一次滚动浏览完成")

    # ---- 步骤 5-6：新建标签页并打开网页 ----
    if browser.new_tab():
        browser.open_url(url2)
        browser.log.info("已在新标签页打开 %s", url2)
    else:
        browser.log.warning("未能新建标签页，继续在当前页操作")

    # ---- 步骤 7：再次滚动 ----
    browser.scroll_times(5, gap=config.duration("browser_scroll_gap"))

    # ---- 步骤 8：关闭新建标签页 ----
    browser.close_tab()

    # ---- 步骤 9 ----
    browser.exit_to_home()
    browser.log.info("检查点通过：打开/浏览网页无异常")


# ----------------------------------------------------------------
# Stability_19 浏览器（播放在线视频）
# ----------------------------------------------------------------
@case("Stability_19")
@skip_on_missing_env
def test_browser_online_video(iteration, page):
    """
    文档步骤（前置：连接 WiFi）：
      1. 进入浏览器  2. 验证是否进入
      3. 打开网页 https://www.bilibili.com
      4. 选择一个视频进行播放  5. 播放 5 分钟
      6. 退出浏览器并返回主界面
    """
    from pages.browser_page import BrowserPage

    browser = BrowserPage(page.driver, page.adb, page.artifact_dir)
    browser.log.info("Stability_19 浏览器在线视频  第 %d 次循环", iteration)

    # ---- 前置条件：网络 ----
    require_network(page)

    # ---- 步骤 1-3 ----
    browser.open()
    url = config.BROWSER_URLS[-1]
    browser.open_url(url)
    browser.verify_web_opened(url)
    browser.log.info("检查点通过：浏览器可正常打开")

    # ---- 步骤 4：点开一个视频 ----
    if not browser.click_until_video():
        browser.log.warning("没有点开视频，继续按时长观察")

    # ---- 步骤 5：播放 5 分钟 ----
    browser.log.info("在线视频播放 %.0f 秒", config.duration("video_browser"))
    browser.sleep(config.duration("video_browser"))

    # ---- 步骤 6 ----
    browser.exit_to_home()
