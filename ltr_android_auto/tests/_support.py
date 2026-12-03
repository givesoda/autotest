# -*- coding: utf-8 -*-
"""
用例公共辅助
================================================================
集中处理：
  * SIM 卡 / 登录 依赖的跳过标记（对应 config 里的开关）
  * 媒体资源缺失时把"失败"降级为"跳过"
  * 网络不可用时跳过联网用例
"""
import functools

import pytest

import config
from core.base_page import ElementNotFound
from core.driver import AppLaunchError
from pages.gallery_page import NoMediaError
from pages.music_page import NoMusicError
from pages.theme_page import NoThemeError
from pages.video_page import NoVideoError


# ----------------------------------------------------------------
# 用例编号标记
# ----------------------------------------------------------------
def case(case_id):
    """
    标注用例对应的文档编号，例如：
        @case("Stability_01")
        def test_...(iteration, page): ...
    循环次数会按 config.LOOP_COUNTS[case_id] 自动展开成多个测试项。
    """
    return pytest.mark.case_id(case_id)


# ----------------------------------------------------------------
# 依赖跳过标记
# ----------------------------------------------------------------
SIM_REQUIRED = pytest.mark.skipif(
    config.SKIP_REQUIRE_SIM,
    reason="需要插入 SIM 卡（config.SKIP_REQUIRE_SIM=True 时跳过）",
)

LOGIN_REQUIRED = pytest.mark.skipif(
    config.SKIP_REQUIRE_LOGIN,
    reason="需要登录账号（config.SKIP_REQUIRE_LOGIN=True 时跳过）",
)

# 资源/环境类异常 -> 跳过而不是失败
ENVIRONMENT_ERRORS = (
    NoMediaError,
    NoVideoError,
    NoMusicError,
    NoThemeError,
    AppLaunchError,
)


def skip_on_missing_env(func):
    """
    装饰器：把"设备上缺资源/应用不存在"这类环境问题转成 skip。
    这样报告里能清楚区分"环境不具备"和"产品缺陷"。
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ENVIRONMENT_ERRORS as exc:
            pytest.skip(str(exc).splitlines()[0])
        except ElementNotFound as exc:
            # 找不到界面上某个入口，也视为环境/定位问题，单独提示
            raise AssertionError(str(exc))
    return wrapper


def require_network(page):
    """联网用例前置检查：没网直接跳过。"""
    if not config.RUN_NETWORK_CASES:
        pytest.skip("config.RUN_NETWORK_CASES=False，跳过联网用例")
    if not page.network_available():
        pytest.skip("设备当前没有可用网络，跳过联网用例")


def ensure_awake(page):
    """用例开始前确保屏幕亮着（防止边跑边休眠）。"""
    try:
        if page.adb and not page.adb.is_screen_on():
            page.adb.unlock()
    except Exception:
        pass
