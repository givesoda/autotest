# -*- coding: utf-8 -*-
"""
pytest 公共装置
================================================================
职责：
  * 命令行参数：--udid / --loops / --duration-scale / --smoke
  * 会话级 driver、adb
  * 按用例文档的"循环次数"自动参数化迭代
  * 失败时自动截图 + 保存页面源码，并挂到 HTML 报告里
"""
import os
import sys
import time

import pytest

# 让 tests/ 下的用例能 import 到项目根目录的 config / core / pages
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config as ltr_config        # noqa: E402
from core import driver as driver_mod   # noqa: E402
from core import logger as logger_mod   # noqa: E402
from core.adb import Adb           # noqa: E402

log = logger_mod.get("conftest")


# ----------------------------------------------------------------
# 命令行参数
# ----------------------------------------------------------------
def pytest_addoption(parser):
    group = parser.getgroup("ltr", "LTR 稳定性测试参数")
    group.addoption("--udid", action="store", default=None,
                    help="指定设备序列号，覆盖 ltr_config.DEVICE_UDID")
    group.addoption("--loops", action="store", type=int, default=None,
                    help="统一覆盖每条用例的循环次数（调试用，如 --loops 1）")
    group.addoption("--duration-scale", action="store", type=float, default=None,
                    help="时长缩放系数，如 0.05 把所有等待缩短到 5%%")
    group.addoption("--smoke", action="store_true", default=False,
                    help="快速验证模式：每条用例只跑 1 次，所有等待缩短到 5%%")
    group.addoption("--language", action="store", default=None,
                    choices=["auto", "zh", "en"],
                    help="界面语言，覆盖 ltr_config.UI_LANGUAGE")


def pytest_configure(config):
    """把命令行参数写回 config，并初始化日志。"""
    opt = config.option

    if getattr(opt, "udid", None):
        ltr_config.DEVICE_UDID = opt.udid
    if getattr(opt, "language", None):
        ltr_config.UI_LANGUAGE = opt.language
    if getattr(opt, "smoke", False):
        # 快速验证：每条用例只跑 1 次 + 所有时长缩到 5%
        ltr_config.MAX_LOOP_PER_CASE = 1
        ltr_config.DURATION_SCALE = 0.05
    if getattr(opt, "loops", None):
        ltr_config.MAX_LOOP_PER_CASE = max(1, opt.loops)
    if getattr(opt, "duration_scale", None) is not None:
        ltr_config.DURATION_SCALE = opt.duration_scale

    ltr_config.ensure_dirs()
    logger_mod.setup()

    # 报告里显示当前配置，便于回溯
    log.info("=" * 70)
    log.info("LTR Android 稳定性自动化测试")
    log.info("设备 UDID   : %s", ltr_config.DEVICE_UDID or "(自动选择)")
    log.info("Appium      : %s", ltr_config.APPIUM_SERVER_URL)
    log.info("界面语言    : %s", ltr_config.UI_LANGUAGE)
    log.info("循环缩放    : %.2f  单用例上限: %s",
             ltr_config.LOOP_SCALE, ltr_config.MAX_LOOP_PER_CASE or "不限")
    log.info("时长缩放    : %.2f", ltr_config.DURATION_SCALE)
    log.info("跳过SIM用例 : %s   跳过登录用例: %s",
             ltr_config.SKIP_REQUIRE_SIM, ltr_config.SKIP_REQUIRE_LOGIN)
    log.info("=" * 70)


# ----------------------------------------------------------------
# 迭代参数化：按用例文档里的循环次数自动展开
# ----------------------------------------------------------------
def pytest_generate_tests(metafunc):
    """
    给打了 @case("Stability_xx") 标记的用例自动加上 iteration 参数。
    循环次数取自 ltr_config.LOOP_COUNTS，可用 --loops / --smoke 覆盖。
    """
    if "iteration" not in metafunc.fixturenames:
        return
    marker = metafunc.definition.get_closest_marker("case_id")
    if marker is None:
        return
    case_id = marker.args[0]
    loops = ltr_config.loops_for(case_id)
    metafunc.parametrize(
        "iteration", list(range(1, loops + 1)),
        # 把用例编号放进测试 id，这样可以 pytest -k Stability_01 精确筛选
        ids=["%s-loop%02d" % (case_id, i) for i in range(1, loops + 1)],
    )


# ----------------------------------------------------------------
# 会话级 fixture
# ----------------------------------------------------------------
@pytest.fixture(scope="session")
def session_info(request):
    return {"started_at": time.time(), "case": None}


@pytest.fixture(scope="session")
def adb():
    udid = Adb.resolve_udid()
    helper = Adb(udid=udid)
    info = helper.device_info()
    log.info("设备信息: %s %s | Android %s (SDK %s) | 语言 %s",
             info["brand"], info["model"], info["release"], info["sdk"], info["locale"])
    # 开始前把设备唤醒，避免锁屏导致全部用例失败
    try:
        helper.unlock()
    except Exception:
        pass
    return helper


@pytest.fixture(scope="session")
def driver_holder(request, adb):
    """
    会话级 driver 持有者。

    为什么不是直接返回 driver：
    浏览器/WebView 类用例有可能把 uiautomator2 的 instrumentation 弄崩，
    此时整个 Appium 会话失效。持有者可以在下一条用例开始前
    重建会话，避免后面全部用例连锁失败。
    """
    holder = {"driver": None, "adb": adb, "restarts": 0}

    def new_driver():
        old = holder["driver"]
        if old is not None:
            driver_mod.quit_driver(old)
        holder["driver"] = driver_mod.create_driver(udid=adb.udid or None)
        return holder["driver"]

    new_driver()
    request.session.__dict__["_ltr_holder"] = holder
    yield holder
    log.info("会话结束，共重建 %d 次", holder["restarts"])
    driver_mod.quit_driver(holder["driver"])


def ensure_driver_alive(holder):
    """探测会话是否还能用；不能就重建。"""
    drv = holder["driver"]
    if drv is None:
        return _rebuild(holder)

    try:
        drv.current_package        # 最轻的一次调用，用来探活
        return drv
    except Exception as exc:
        log.warning("Appium 会话已失效（%s），正在重建会话", str(exc)[:120])
        return _rebuild(holder)


def _rebuild(holder):
    holder["restarts"] += 1
    log.info("重建 Appium 会话（第 %d 次）", holder["restarts"])
    holder["driver"] = driver_mod.create_driver(
        udid=holder["adb"].udid or None, max_attempts=2)
    return holder["driver"]


@pytest.fixture()
def appium_driver(driver_holder):
    """当前可用的 driver（必要时自动重建）。"""
    return ensure_driver_alive(driver_holder)


@pytest.fixture(scope="session")
def common(driver_holder):
    """通用页面对象，用例里可直接用。"""
    from pages.common_page import CommonPage
    return CommonPage(ensure_driver_alive(driver_holder),
                      driver_holder["adb"], ltr_config.SCREENSHOT_DIR)


@pytest.fixture()
def artifacts(request):
    """为每个用例迭代准备独立产物目录。"""
    case_id = _case_id_of(request.node)
    node = request.node.name.replace("[", "_").replace("]", "") \
        .replace("/", "_").replace("\\", "_")
    directory = os.path.join(ltr_config.SCREENSHOT_DIR, case_id, node)
    os.makedirs(directory, exist_ok=True)
    return directory


def _case_id_of(node):
    """从 case_id 标记里取用例编号。"""
    marker = node.get_closest_marker("case_id")
    if marker is not None:
        return marker.args[0]
    return getattr(getattr(node, "module", None), "CASE_ID", "unknown")


@pytest.fixture()
def page(appium_driver, adb, artifacts):
    """带产物目录的通用页面对象。"""
    from pages.common_page import CommonPage
    return CommonPage(appium_driver, adb, artifacts)


# ----------------------------------------------------------------
# 失败时自动留存现场，并挂进 HTML 报告
# ----------------------------------------------------------------
@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield

    if report.when == "call" and report.failed:
        holder = getattr(item.session, "__dict__", {}).get("_ltr_holder") or {}
        drv = holder.get("driver")
        if drv is not None:
            _attach_failure_artifacts(item, report, drv)
        if holder.get("restarts"):
            report.sections.append(
                ("Appium 会话重建次数", str(holder["restarts"])))
    return report


def _attach_failure_artifacts(item, report, driver):
    """截图 + 页面源码，并尝试作为图片附加到报告。"""
    try:
        case_id = _case_id_of(item)
        node = item.name.replace("[", "_").replace("]", "")
        directory = os.path.join(ltr_config.SCREENSHOT_DIR, case_id, node)
        os.makedirs(directory, exist_ok=True)

        stamp = time.strftime("%H%M%S")
        shot = os.path.join(directory, "FAILED_%s.png" % stamp)
        try:
            driver.save_screenshot(shot)
        except Exception as exc:
            shot = None
            report.sections.append(("截图失败", str(exc)))

        if ltr_config.PAGE_SOURCE_ON_FAILURE:
            try:
                os.makedirs(ltr_config.PAGE_SOURCE_DIR, exist_ok=True)
                xml = os.path.join(ltr_config.PAGE_SOURCE_DIR, "FAILED_%s_%s.xml"
                                   % (case_id, stamp))
                with open(xml, "w", encoding="utf-8") as fh:
                    fh.write(driver.page_source)
                report.sections.append(("页面源码", xml))
            except Exception as exc:
                report.sections.append(("页面源码保存失败", str(exc)))

        if shot and os.path.exists(shot):
            report.sections.append(("失败截图", shot))
            # pytest-html：把截图内嵌进报告
            try:
                from pytest_html import extras
                extras_list = getattr(report, "extras", [])
                extras_list.append(extras.image(shot))
                report.extras = extras_list
            except Exception:
                pass
    except Exception as exc:  # 记录附件失败不能影响测试结论
        report.sections.append(("失败现场保存异常", str(exc)))
