# -*- coding: utf-8 -*-
"""
设备预置条件准备
================================================================
对应用例文档开头的"预置条件"：

  1. Settings-Display，设置永不灭屏
  2. Language & Input 设为 English(US)        <- 需要系统权限，默认不执行
  3. 把 10086 / 10000 / 10010 存为联系人      <- 可用 adb 插入
  4. 日期时间设为当前（开自动时间）
  5. 开发者选项：保持唤醒 + USB 调试

用法
----
    python tools/prepare_device.py            # 只做安全项（灭屏/时间/联系人）
    python tools/prepare_device.py --check    # 只打印当前状态，不修改
    python tools/prepare_device.py --english  # 额外尝试切英文（多数机器需 root）
    python tools/prepare_device.py --stay-awake-legacy   # 老接口兜底

说明：这些是"设备环境"设置，不属于被测产品行为，
所以本工具独立于测试用例，按需手动执行。
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.adb import Adb          # noqa: E402
from core import logger as logger_mod  # noqa: E402

log = logger_mod.get("prepare")

# 文档要求预置的三个客服号码
PRESET_CONTACTS = [
    ("移动客服", "10086"),
    ("电信客服", "10000"),
    ("联通客服", "10010"),
]


def device_exists(adb, number):
    try:
        return adb.has_contact(number) or adb.has_contact(PRESET_CONTACTS[0][0])
    except Exception:
        return False


def add_contact(adb, name, number):
    """
    用 adb 直接写入联系人。
    注意：content insert 需要能写 contacts 提供者，
    部分机器会因权限失败，此时请手动添加。
    """
    cmd = (
        'content insert --uri content://com.android.contacts/raw_contacts '
        '--bind account_type:s: --bind account_name:s:'
    )
    adb.shell(cmd)
    # 取刚插入的 raw_contact id
    out = adb.out(
        "content query --uri content://com.android.contacts/raw_contacts "
        "--projection _id --sort '_id DESC'")
    raw_id = None
    for line in out.splitlines():
        if "_id=" in line:
            raw_id = line.split("_id=")[1].split(",")[0].strip()
            break
    if not raw_id:
        return False, "无法创建 raw_contact（可能需要系统权限）"

    adb.shell(
        'content insert --uri content://com.android.contacts/data '
        '--bind raw_contact_id:i:%s --bind mimetype:s:vnd.android.cursor.item/name '
        '--bind data1:s:"%s"' % (raw_id, name))
    adb.shell(
        'content insert --uri content://com.android.contacts/data '
        '--bind raw_contact_id:i:%s --bind mimetype:s:vnd.android.cursor.item/phone_v2 '
        '--bind data1:s:"%s" --bind data2:i:2' % (raw_id, number))
    return True, "已插入 %s / %s" % (name, number)


def main(argv=None):
    parser = argparse.ArgumentParser(description="LTR 设备预置条件准备")
    parser.add_argument("--check", action="store_true", help="只打印状态")
    parser.add_argument("--english", action="store_true",
                        help="尝试把系统语言切到英文（多数机器需要 root）")
    parser.add_argument("--no-contacts", action="store_true", help="不预置客服联系人")
    parser.add_argument("--udid", default=None, help="设备序列号")
    args = parser.parse_args(argv)

    udid = Adb.resolve_udid(args.udid)
    adb = Adb(udid=udid)
    info = adb.device_info()

    print("=" * 62)
    print("设备: %s %s  Android %s (SDK %s)" % (
        info["brand"], info["model"], info["release"], info["sdk"]))
    print("系统语言:", ", ".join(adb.system_languages()) or "(未知)")
    print("灭屏时间: %s ms" % adb.screen_timeout())
    print("屏幕状态:", "亮" if adb.is_screen_on() else "灭")
    print("WiFi    :", "开" if adb.wifi_enabled() else "关",
          "| 已连接:", adb.connected_wifi_ssid() or "(未连接)")
    print("蓝牙    :", "开" if adb.bluetooth_enabled() else "关")
    print("网络    :", "可用" if adb.is_network_available() else "不可用")
    media = adb.media_counts()
    print("媒体    : 图片 %s / 视频 %s / 音频 %s" % (
        media.get("image"), media.get("video"), media.get("audio")))
    print("=" * 62)

    if args.check:
        return 0

    # 1) 永不灭屏
    adb.set_screen_timeout(2147483647)
    print("[OK] 已设置屏幕永不灭屏")

    # 2) 自动时间
    adb.out("settings put global auto_time 1")
    adb.out("settings put global auto_time_zone 1")
    print("[OK] 已开启自动日期时间")

    # 3) 保持唤醒
    adb.keep_awake(True)
    print("[OK] 已尝试开启保持唤醒（需充电时生效）")

    # 4) 语言
    if args.english:
        cur = ", ".join(adb.system_languages())
        adb.out("settings put system system_locales en-US")
        new = ", ".join(adb.system_languages())
        if new and new != cur:
            print("[OK] 系统语言已切换为: %s（部分界面需重启应用生效）" % new)
        else:
            print("[WARN] 切换系统语言失败，通常需要 root 或手动在设置里改。"
                  "建议手动改：Settings -> System -> Languages & input")

    # 5) 预置客服联系人
    if not args.no_contacts:
        for name, number in PRESET_CONTACTS:
            if adb.has_contact(number):
                print("[SKIP] 联系人已存在: %s / %s" % (name, number))
                continue
            ok, msg = add_contact(adb, name, number)
            print("[%s] %s" % ("OK" if ok else "WARN", msg))

    print("预置完成。若个别项目失败，请手动在设备上设置。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
