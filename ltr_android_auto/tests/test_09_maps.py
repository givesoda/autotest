# -*- coding: utf-8 -*-
"""
Stability_26 地图
================================================================
文档步骤（前置：GPS 打开）：
  1. 进入地图软件  2. 验证是否进入
  3. 搜索如"上海南站"并选择
  4. 上下滑动 5 次，每次间隔 5s
  5. 返回主界面
循环次数：2
"""
import config

from tests._support import case, require_network, skip_on_missing_env


@case("Stability_26")
@skip_on_missing_env
def test_maps(iteration, page):
    from pages.maps_page import MapsPage

    maps = MapsPage(page.driver, page.adb, page.artifact_dir)
    maps.log.info("Stability_26 地图  第 %d 次循环", iteration)

    # ---- 前置条件：GPS / 网络 ----
    require_network(page)

    # ---- 步骤 1-2 ----
    maps.open()
    maps.log.info("检查点通过：已进入地图")

    # ---- 步骤 3：搜索并选择地点 ----
    maps.search(config.MAP_SEARCH_KEYWORD)
    maps.select_first_result()

    # ---- 步骤 4：上下滑动 5 次，间隔 5s ----
    maps.scroll_map(5, gap=config.duration("maps_scroll_gap"))

    # ---- 校验运行正常 ----
    maps.verify_running()
    maps.log.info("检查点通过：地图运行无异常")

    # ---- 步骤 5 ----
    maps.exit_to_home()
