# -*- coding: utf-8 -*-
"""
LTR Android 稳定性自动化测试 —— 一键运行入口
================================================================
用法示例
--------
  # 完整执行（按用例文档的循环次数，耗时长）
  python run.py

  # 快速验证：每条用例只跑 1 次，所有等待缩短到 5%
  python run.py --smoke

  # 只跑某几条用例
  python run.py -k Stability_01
  python run.py -k "Stability_01 or Stability_08"

  # 指定设备
  python run.py --udid <序列号>

  # 只跑需要 SIM 卡的用例（需先把 config.SKIP_REQUIRE_SIM 改成 False）
  python run.py -k Stability_02

  # 调整循环次数 / 时长
  python run.py --loops 3
  python run.py --duration-scale 0.2
"""
import argparse
import os
import sys
from datetime import datetime


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="LTR Android 稳定性自动化测试",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="参数会原样传给 pytest，例如 -k / -m / --lf 等。",
    )
    parser.add_argument("--udid", default=None, help="设备序列号（覆盖 config.DEVICE_UDID）")
    parser.add_argument("--smoke", action="store_true",
                        help="快速验证模式：每条用例 1 次，等待缩短到 5%%")
    parser.add_argument("--loops", type=int, default=None,
                        help="统一覆盖循环次数")
    parser.add_argument("--duration-scale", type=float, default=None,
                        help="时长缩放系数，如 0.1")
    parser.add_argument("--language", default=None, choices=["auto", "zh", "en"],
                        help="界面语言")
    parser.add_argument("--no-report", action="store_true", help="不生成 HTML 报告")
    parser.add_argument("--report", default=None, help="指定报告输出路径")
    parser.add_argument("--appium-url", default=None, help="覆盖 config.APPIUM_SERVER_URL")
    # 其余参数（如 -k / -m / --lf）在这里不声明，用 parse_known_args 收集后转给 pytest
    return parser.parse_known_args(argv)


def preflight(args):
    """开工前先检查环境，避免跑到一半才发现连不上。"""
    ok = True
    print("-" * 66)
    print("环境自检")

    # 1) adb 与设备
    try:
        from core.adb import Adb
        import config
        if args.udid:
            config.DEVICE_UDID = args.udid
        adb_path = config.ADB_PATH
        devices = Adb.list_devices(adb_path)
        if devices:
            print("  [OK]  检测到设备: %s" % ", ".join(devices))
        else:
            print("  [FAIL] 没有检测到在线设备，请检查 USB 连接与 USB 调试授权")
            ok = False
    except Exception as exc:
        print("  [FAIL] adb 不可用: %s" % exc)
        print("         请在 config.py 里把 ADB_PATH 改成 adb 的完整路径")
        ok = False

    # 2) Appium 服务
    try:
        import urllib.request
        import json
        import config
        url = (args.appium_url or config.APPIUM_SERVER_URL).rstrip("/") + "/status"
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        ready = data.get("value", {}).get("ready")
        build = data.get("value", {}).get("build", {}).get("version", "?")
        print("  [OK]  Appium 服务可访问 (v%s, ready=%s)" % (build, ready))
    except Exception as exc:
        print("  [FAIL] 连不上 Appium 服务: %s" % exc)
        print("         请先启动：Appium --address 127.0.0.1 --port 4723")
        ok = False

    print("-" * 66)
    return ok


def main(argv=None):
    args, unknown_args = parse_args(argv)

    if args.appium_url:
        import config
        config.APPIUM_SERVER_URL = args.appium_url

    if not preflight(args):
        print("环境自检未通过，已中止。修好上面的问题后重试。")
        return 2

    import pytest

    os.makedirs(os.path.join(BASE_DIR, "output"), exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    pytest_args = ["tests"]

    # 项目自带参数
    if args.udid:
        pytest_args += ["--udid", args.udid]
    if args.smoke:
        pytest_args += ["--smoke"]
    if args.loops:
        pytest_args += ["--loops", str(args.loops)]
    if args.duration_scale is not None:
        pytest_args += ["--duration-scale", str(args.duration_scale)]
    if args.language:
        pytest_args += ["--language", args.language]

    # HTML 报告
    if not args.no_report:
        report = args.report or os.path.join(BASE_DIR, "output", "report_%s.html" % stamp)
        pytest_args += ["--html", report, "--self-contained-html"]
        print("报告将输出到: %s" % report)

    # 用户追加的参数（-k / -m / --lf 等）
    extra = [a for a in (unknown_args or []) if a != "--"]
    pytest_args += extra

    print("执行命令: pytest %s" % " ".join(pytest_args))
    print("-" * 66)
    return pytest.main(pytest_args)


if __name__ == "__main__":
    sys.exit(main())
