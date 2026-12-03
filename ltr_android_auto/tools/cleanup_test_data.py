# -*- coding: utf-8 -*-
"""
清理自动化测试留下的数据
================================================================
用例执行过程中会创建联系人、日程、文件等测试数据。
正常跑完会自己删除；如果中途被打断，用本工具清理。

用法
----
    python tools/cleanup_test_data.py            # 清理默认标记 LTR 的数据
    python tools/cleanup_test_data.py --check    # 只看有哪些，不删除
    python tools/cleanup_test_data.py --marker LTR --udid <序列号>
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.adb import Adb          # noqa: E402


def find_contact_ids(adb, marker):
    out = adb.out(
        "content query --uri content://com.android.contacts/contacts "
        "--projection _id:display_name")
    ids = []
    for line in out.splitlines():
        if "display_name=" not in line:
            continue
        name = line.split("display_name=", 1)[1].strip()
        if marker in name:
            import re
            m = re.search(r"_id=(\d+)", line)
            if m:
                ids.append((m.group(1), name))
    return ids


def find_event_ids(adb, marker):
    out = adb.out(
        "content query --uri content://com.android.calendar/events "
        "--projection _id:title")
    ids = []
    for line in out.splitlines():
        if "title=" not in line:
            continue
        title = line.split("title=", 1)[1].strip()
        if marker in title:
            import re
            m = re.search(r"_id=(\d+)", line)
            if m:
                ids.append((m.group(1), title))
    return ids


def main(argv=None):
    parser = argparse.ArgumentParser(description="清理测试数据")
    parser.add_argument("--marker", default="LTR", help="按此关键字匹配测试数据")
    parser.add_argument("--check", action="store_true", help="只检查不删除")
    parser.add_argument("--udid", default=None)
    args = parser.parse_args(argv)

    udid = Adb.resolve_udid(args.udid)
    adb = Adb(udid=udid)
    marker = args.marker

    contacts = find_contact_ids(adb, marker)
    events = find_event_ids(adb, marker)

    print("找到联系人 %d 个、日程 %d 个（关键字: %s）" % (
        len(contacts), len(events), marker))
    for cid, name in contacts[:20]:
        print("  联系人 _id=%-6s %s" % (cid, name))
    for eid, title in events[:20]:
        print("  日程   _id=%-6s %s" % (eid, title))

    if args.check:
        return 0

    removed_c = 0
    for cid, _ in contacts:
        adb.shell("content delete --uri content://com.android.contacts/contacts/%s" % cid)
        removed_c += 1
    removed_e = 0
    for eid, _ in events:
        adb.shell("content delete --uri content://com.android.calendar/events/%s" % eid)
        removed_e += 1

    # 测试文件
    adb.shell("rm -f /sdcard/Download/ltr_test_file.txt")
    adb.shell("rm -rf /sdcard/Download/LTR_Test*")

    print("已删除联系人 %d 个、日程 %d 个，并清理测试文件" % (removed_c, removed_e))
    return 0


if __name__ == "__main__":
    sys.exit(main())
