# -*- coding: utf-8 -*-
"""
adb 辅助模块
================================================================
用于 Appium 不方便处理的场景：
  * 读取设备信息、系统语言、屏幕尺寸
  * 开关 WiFi / 蓝牙（用例 27、28 校验状态）
  * 判断当前前台应用（确认页面跳转）
  * 强制停止应用、亮屏、锁屏
  * 截图 / 拉取文件
"""
import re
import subprocess

import config
from core import logger

log = logger.get("adb")


class AdbError(RuntimeError):
    pass


class Adb(object):
    """一个薄封装，所有命令都带上 -s <udid>。"""

    def __init__(self, adb_path=None, udid=None):
        self.adb_path = adb_path or config.ADB_PATH
        self.udid = udid or ""

    # ------------------------------------------------------------
    # 基础执行
    # ------------------------------------------------------------
    def run(self, *args, timeout=60, check=False):
        cmd = [self.adb_path]
        if self.udid:
            cmd += ["-s", self.udid]
        cmd += [str(a) for a in args]
        try:
            proc = subprocess.run(
                cmd, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=timeout,
            )
        except FileNotFoundError:
            raise AdbError(
                "找不到 adb 可执行文件: %s\n"
                "请在 config.py 里把 ADB_PATH 改成 adb 的完整路径，"
                "或把 platform-tools 目录加入 PATH。" % self.adb_path
            )
        except subprocess.TimeoutExpired:
            raise AdbError("adb 命令超时: %s" % " ".join(cmd))

        if check and proc.returncode != 0:
            raise AdbError("adb 执行失败(%d): %s\n%s"
                           % (proc.returncode, " ".join(cmd), proc.stderr.strip()))
        return proc

    def shell(self, command, timeout=60, check=False):
        return self.run("shell", command, timeout=timeout, check=check)

    def out(self, command, timeout=60):
        """只取 stdout，去掉首尾空白。"""
        return self.shell(command, timeout=timeout).stdout.strip()

    # ------------------------------------------------------------
    # 设备发现与信息
    # ------------------------------------------------------------
    @classmethod
    def list_devices(cls, adb_path=None):
        """返回在线设备序列号列表。"""
        adb_path = adb_path or config.ADB_PATH
        proc = subprocess.run([adb_path, "devices"], capture_output=True,
                              text=True, encoding="utf-8", errors="replace",
                              timeout=30)
        devices = []
        for line in proc.stdout.splitlines()[1:]:
            line = line.strip()
            if not line or "\t" not in line:
                continue
            serial, state = line.split("\t", 1)
            if state.strip() == "device":
                devices.append(serial.strip())
        return devices

    @classmethod
    def resolve_udid(cls, configured=None, adb_path=None):
        """确定要用的设备：优先配置值，否则取唯一在线设备。"""
        configured = configured if configured is not None else config.DEVICE_UDID
        if configured:
            return configured
        devices = cls.list_devices(adb_path)
        if not devices:
            raise AdbError(
                "没有检测到在线 Android 设备。\n"
                "请确认：1) USB 已连接  2) 已开启 USB 调试  3) 手机上点了\"允许调试\"\n"
                "可用 `adb devices` 自行检查。"
            )
        if len(devices) > 1:
            log.warning("检测到多台设备 %s，使用第一台；建议在 config.py 里填写 DEVICE_UDID",
                        devices)
        return devices[0]

    def device_info(self):
        """一次性拿常用设备信息。"""
        raw = self.out(
            "getprop ro.build.version.release; "
            "getprop ro.build.version.sdk; "
            "getprop ro.product.model; "
            "getprop ro.product.brand; "
            "getprop persist.sys.locale; "
            "getprop ro.product.locale"
        ).splitlines()
        raw += [""] * (6 - len(raw))
        return {
            "release": raw[0],
            "sdk": raw[1],
            "model": raw[2],
            "brand": raw[3],
            "locale": raw[4] or raw[5],
            "sdk_int": int(raw[1]) if raw[1].isdigit() else 0,
        }

    def system_languages(self):
        """返回系统语言列表（小写），如 ['zh-hans-cn', 'en-us']。"""
        out = self.out("settings get system system_locales")
        if out and out != "null":
            return [x.strip().lower() for x in out.split(",") if x.strip()]
        locale = self.device_info().get("locale", "")
        return [locale.lower()] if locale else []

    def primary_language(self):
        """主语言前两位，如 'zh' / 'en'。"""
        langs = self.system_languages()
        return langs[0][:2] if langs else ""

    def screen_size(self):
        out = self.out("wm size")
        m = re.search(r"(\d+)x(\d+)", out)
        return (int(m.group(1)), int(m.group(2))) if m else (1080, 1920)

    # ------------------------------------------------------------
    # 前后台应用
    # ------------------------------------------------------------
    def current_package(self):
        """当前前台包名。"""
        for cmd in ("dumpsys window displays", "dumpsys window windows"):
            out = self.shell(cmd).stdout
            for line in out.splitlines():
                if "mCurrentFocus" in line or "mFocusedApp" in line:
                    m = re.search(r"([A-Za-z0-9_.]+)/([A-Za-z0-9_.$]+)", line)
                    if m:
                        return m.group(1)
        # 兜底
        out = self.out("dumpsys activity activities")
        m = re.search(r"mResumedActivity.*?([A-Za-z0-9_.]+)/", out)
        return m.group(1) if m else ""

    def current_activity(self):
        for cmd in ("dumpsys window displays", "dumpsys window windows"):
            out = self.shell(cmd).stdout
            for line in out.splitlines():
                if "mCurrentFocus" in line or "mFocusedApp" in line:
                    m = re.search(r"([A-Za-z0-9_.]+)/([A-Za-z0-9_.$]+)", line)
                    if m:
                        return (m.group(2) or "").strip()
        return ""

    def is_app_foreground(self, package):
        return self.current_package() == package

    # ------------------------------------------------------------
    # 应用控制
    # ------------------------------------------------------------
    def force_stop(self, package):
        self.shell("am force-stop %s" % package)

    def start_activity(self, package, activity=""):
        """显式启动；activity 为空时用 monkey 走 LAUNCHER。"""
        if activity:
            comp = "%s/%s" % (package, activity)
            if activity.startswith("."):
                comp = "%s/%s" % (package, activity)
            elif activity and not activity.startswith(package):
                comp = "%s/%s" % (package, activity)
            res = self.shell('am start -n "%s"' % comp)
            text = (res.stdout or "") + (res.stderr or "")
            if "Error" in text or "Exception" in text:
                log.warning("am start 失败(%s): %s", comp, text.strip()[:200])
                return False
            return True
        res = self.shell(
            "monkey -p %s -c android.intent.category.LAUNCHER 1" % package
        )
        text = (res.stdout or "") + (res.stderr or "")
        return "No activities found" not in text and "Aborted" not in text

    def start_url(self, url, package="com.android.chrome"):
        """用指定浏览器打开网址。"""
        self.shell('-am start -a android.intent.action.VIEW -d "%s" -p %s' % (url, package))

    def clear_app_data(self, package):
        self.shell("pm clear %s" % package)

    def keyevent(self, code):
        self.shell("input keyevent %s" % code)

    def home(self):
        self.keyevent("KEYCODE_HOME")

    def back(self):
        self.keyevent("KEYCODE_BACK")

    def recents(self):
        self.keyevent("KEYCODE_APP_SWITCH")

    def screen_on(self):
        self.shell("input keyevent KEYCODE_WAKEUP")

    def unlock(self):
        """唤醒并尝试上滑解锁（无密码时有效）。"""
        self.screen_on()
        self.shell("input swipe 360 1200 360 400 200")

    # ------------------------------------------------------------
    # WiFi / 蓝牙
    # ------------------------------------------------------------
    def wifi_enabled(self):
        """读 WiFi 开关状态；兼容不同 Android 版本。"""
        out = self.out("dumpsys wifi | grep -m1 'Wi-Fi is'")
        if "enabled" in out:
            return True
        if "disabled" in out:
            return False
        # 老版本 / 无 wifi 输出时看全局设置
        val = self.out("settings get global wifi_on")
        return val.strip() == "1"

    def set_wifi(self, enable):
        self.shell("svc wifi %s" % ("enable" if enable else "disable"))

    def connected_wifi_ssid(self):
        """当前连接的 SSID，未连接返回空串。"""
        # Android 11+ 的 cmd wifi status 最直接
        out = self.out("cmd wifi status")
        m = re.search(r'SSID:\s*"?([^",\n]+)"?', out)
        if m:
            ssid = m.group(1).strip()
            if ssid and ssid not in ("<unknown ssid>", "<none>", "0x"):
                return ssid

        # 兼容旧版本
        out = self.out("dumpsys wifi | grep -m5 -E 'mWifiInfo|SSID:'")
        m = re.search(r'SSID:\s*"?([^",\n]+)"?', out)
        if m:
            ssid = m.group(1).strip()
            if ssid and ssid not in ("<unknown ssid>", "<none>", "0x"):
                return ssid
        return ""

    def bluetooth_enabled(self):
        val = self.out("settings get global bluetooth_on").strip()
        if val in ("0", "1"):
            return val == "1"
        out = self.out("dumpsys bluetooth_manager | grep -m1 -i 'state:'")
        return "ON" in out.upper()

    def set_bluetooth(self, enable):
        """部分系统需要 root；失败时记录日志交给页面兜底。"""
        if enable:
            self.out("cmd bluetooth_manager enable")
        else:
            self.out("cmd bluetooth_manager disable")

    # ------------------------------------------------------------
    # 电源 / 锁屏（预置条件相关）
    # ------------------------------------------------------------
    def keep_awake(self, enable=True):
        """设置"保持唤醒状态"（开发者选项），需要充电才生效。"""
        self.out("svc power stayon %s" % ("true" if enable else "false"))

    def screen_timeout(self):
        return self.out("settings get system screen_off_timeout").strip()

    def set_screen_timeout(self, ms):
        self.out("settings put system screen_off_timeout %d" % int(ms))

    def is_screen_on(self):
        out = self.out("dumpsys power | grep -m1 -E 'mWakefulness='")
        return "Awake" in out

    # ------------------------------------------------------------
    # 截图 / 文件
    # ------------------------------------------------------------
    def screencap(self, local_path):
        """通过 /sdcard 中转截图，避免二进制流被终端改写。"""
        remote = "/sdcard/_ltr_shot.png"
        self.shell("screencap -p %s" % remote)
        self.run("pull", remote, local_path)
        self.shell("rm -f %s" % remote)
        return local_path

    def push(self, local_path, remote_path):
        return self.run("push", local_path, remote_path)

    def uiautomator_dump(self, local_path):
        remote = "/sdcard/_ltr_ui.xml"
        self.shell("uiautomator dump %s" % remote)
        self.run("pull", remote, local_path)
        self.shell("rm -f %s" % remote)
        return local_path

    # ------------------------------------------------------------
    # 媒体文件（图库 / 视频 / 音乐用例的前置数据）
    # ------------------------------------------------------------
    def media_counts(self):
        """统计设备上图片、视频、音频数量（用于判断能否执行媒体用例）。"""
        paths = {
            "image": [
                "/sdcard/DCIM/Camera",
                "/sdcard/Pictures",
                "/sdcard/DCIM",
            ],
            "video": ["/sdcard/DCIM/Camera", "/sdcard/Movies"],
            "audio": ["/sdcard/Music", "/sdcard/Recordings"],
        }
        exts = {
            "image": "jpg jpeg png webp",
            "video": "mp4 3gp mkv",
            "audio": "mp3 m4a wav aac ogg",
        }
        result = {}
        for kind, dirs in paths.items():
            total = 0
            pattern = exts[kind]
            for d in dirs:
                cmd = "find %s -maxdepth 3 -type f 2>/dev/null | grep -icE '\\.(%s)$'" % (
                    d, pattern.replace(" ", "|"))
                out = self.out(cmd)
                try:
                    total += int(out.splitlines()[-1]) if out else 0
                except ValueError:
                    pass
            result[kind] = total
        return result

    def storage_available(self):
        out = self.out("df /sdcard | tail -1")
        return out

    def trigger_media_scan(self):
        self.out("am broadcast -a android.intent.action.MEDIA_MOUNTED "
                 "-d file:///sdcard 2>/dev/null")

    # ------------------------------------------------------------
    # 文件管理用例：直接在测试路径下准备一个文件
    # ------------------------------------------------------------
    def prepare_file(self, name="ltr_test_file.txt", content="LTR stability test"):
        """在 /sdcard/Download 下创建测试文件，供文件管家用例使用。"""
        path = "/sdcard/Download/%s" % name
        self.shell('echo "%s" > %s' % (content, path))
        self.trigger_media_scan()
        return path

    # ------------------------------------------------------------
    # 联系人数据（用于校验新建/删除是否真的成功）
    # ------------------------------------------------------------
    # 通讯录列表是虚拟化列表，不可见的条目不在 UI 树里，
    # 因此"新建/删除是否成功"直接查联系人数据库最准确。
    def count_contacts_matching(self, name):
        """
        统计联系人数据库里 display_name 含 name 的条数。
        name 会被当作普通字符串（grep -F），不会当正则。
        """
        if not name:
            return -1
        safe = str(name).replace('"', '').replace("'", "")
        out = self.shell(
            'content query --uri content://com.android.contacts/contacts '
            '--projection display_name | grep -cF "%s"' % safe
        ).stdout.strip()
        try:
            return int(out.splitlines()[-1])
        except (ValueError, IndexError):
            return -1

    def has_contact(self, name):
        return self.count_contacts_matching(name) > 0

    def list_contacts(self, limit=200):
        """返回联系人 display_name 列表（调试用）。"""
        out = self.out(
            "content query --uri content://com.android.contacts/contacts "
            "--projection display_name")
        names = []
        for line in out.splitlines():
            if "display_name=" in line:
                names.append(line.split("display_name=", 1)[1].strip())
        return names[:limit]

    def delete_test_contacts(self, marker="LTR"):
        """清理自动化产生的测试联系人（按名称包含 marker 匹配）。"""
        out = self.out(
            "content query --uri content://com.android.contacts/contacts "
            "--projection _id:display_name")
        removed = 0
        for line in out.splitlines():
            if "display_name=" not in line:
                continue
            name = line.split("display_name=", 1)[1].strip()
            if marker not in name:
                continue
            m = re.search(r"_id=(\d+)", line)
            if not m:
                continue
            self.shell("content delete --uri content://com.android.contacts/contacts/%s"
                       % m.group(1))
            removed += 1
        return removed

    # ------------------------------------------------------------
    # 日历数据（校验新建/删除日程）
    # ------------------------------------------------------------
    def count_events_matching(self, title):
        """
        统计日历数据库里标题包含 title 的日程条数。
        月视图里日程文字不一定渲染出来，查库更可靠。
        """
        if not title:
            return -1
        safe = str(title).replace('"', '').replace("'", "")
        out = self.shell(
            'content query --uri content://com.android.calendar/events '
            '--projection title | grep -cF "%s"' % safe
        ).stdout.strip()
        try:
            return int(out.splitlines()[-1])
        except (ValueError, IndexError):
            return -1

    def has_event(self, title):
        return self.count_events_matching(title) > 0

    # ------------------------------------------------------------
    # 网络连通性
    # ------------------------------------------------------------
    def is_network_available(self):
        """简单判断：能否 ping 通公网 DNS。"""
        out = self.out("ping -c 1 -W 2 8.8.8.8 2>&1 | grep -c 'bytes from'")
        try:
            return int(out.strip()) > 0
        except (ValueError, TypeError):
            return False
