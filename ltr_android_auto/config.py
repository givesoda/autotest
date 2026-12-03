# -*- coding: utf-8 -*-
"""
LTR 稳定性自动化测试 —— 全局配置
================================================================
本文件是【配置区】。日常使用时，绝大多数情况下只需要修改本文件。

修改建议
--------
1. 换手机 / 换 Appium 服务地址   -> 修改【一、设备与 Appium】与【七、应用包名】
2. 换系统语言（中文机 / 英文机）  -> 修改【二、界面语言】
3. 想先快速跑通再加长           -> 修改【四、循环与时长】
4. 用例依赖 SIM / 登录账号       -> 修改【五、依赖跳过开关】
5. 换测试数据（联系人、WiFi 等） -> 修改【六、测试数据】
6. 改元素定位                    -> 修改 locators.py（定位专用配置区）
================================================================
"""
import os

# ================================================================
# ===== 一、设备与 Appium（常用） ================================
# ================================================================

# Appium 服务地址。Appium 2/3/4 默认不带 /wd/hub 后缀
APPIUM_SERVER_URL = "http://127.0.0.1:4723"

# 目标设备 UDID（adb devices 里的序列号）。
# 留空字符串表示自动使用当前唯一在线的那台设备；有多台时请务必填写。
DEVICE_UDID = "127.0.0.1:16384"

# 设备名称（仅用于能力声明，可随意填）
DEVICE_NAME = "Android"

# 平台版本，留空则自动从设备读取
PLATFORM_VERSION = ""

# 自动化引擎，Android 用 UiAutomator2
AUTOMATION_NAME = "UiAutomator2"

# 单次会话无操作超时（秒）。稳定性用例耗时长，不要设太小
NEW_COMMAND_TIMEOUT = 600

# adb 可执行文件。若已加入 PATH 就保持 "adb"；否则填绝对路径，
# 例如 r"F:\2026\download\platform-tools\adb.exe"
ADB_PATH = os.environ.get("LTR_ADB_PATH", "adb")

# Appium 会话是否重置应用状态。
# 稳定性测试通常不希望每次重置，保持 True（=noReset，保留数据）
NO_RESET = True

# 是否在每条用例开始前强制停止被测应用（更接近冷启动）
FORCE_STOP_BEFORE_EACH_CASE = True


# ================================================================
# ===== 二、界面语言（常用） ====================================
# ================================================================

# 被测设备的界面语言，决定定位时优先尝试哪种文案。
#   "auto" -> 自动读取设备语言（推荐）
#   "zh"   -> 优先中文文案
#   "en"   -> 优先英文文案（用例预置条件要求 English(US) 时用这个）
# 两种语言的候选文案都写在 locators.py 里，本开关只影响"先试哪个"。
UI_LANGUAGE = "auto"


# ================================================================
# ===== 三、等待时间（秒，偶尔需要调大） ========================
# ================================================================

# Appium 隐式等待。保持较小值，查找主要靠下面的显式轮询
IMPLICIT_WAIT = 3

# 单个元素查找的超时（显式等待）
EXPLICIT_WAIT = 15

# 冷启动应用后等待界面就绪
APP_LAUNCH_WAIT = 4

# 一般操作后的短暂停顿
SHORT_WAIT = 1.0

# 页面切换后等待
PAGE_SETTLE_WAIT = 2.0

# 等待输入法弹出 / 收起
IME_WAIT = 1.0

# 用例失败时额外截图张数（失败现场留存）
FAILURE_SCREENSHOTS = 1


# ================================================================
# ===== 四、循环与时长（常用：调试时先缩小） ====================
# ================================================================

# 各用例的循环次数，来自用例文档"循环次数"列
LOOP_COUNTS = {
    "Stability_01": 2,   # 联系人
    "Stability_02": 2,   # 通话
    "Stability_03": 1,   # 通话记录中拨打电话
    "Stability_04": 1,   # 信息
    "Stability_08": 2,   # 相机/拍照
    "Stability_09": 5,    # 相机分享照片
    "Stability_10": 2,   # 相机/摄像
    "Stability_11": 2,    # 图库
    "Stability_12": 3,    # 图库照片删除
    "Stability_13": 1,   # 视频（默认播放器）
    "Stability_14": 1,    # 视频（在线视频）
    "Stability_15": 1,   # 音乐播放
    "Stability_17": 2,    # 音乐后台播放
    "Stability_18": 2,   # 浏览器（浏览网页）
    "Stability_19": 1,    # 浏览器（播放在线视频）
    "Stability_24": 1,   # 发送邮件
    "Stability_25": 5,    # 查看邮件
    "Stability_26": 2,    # 地图
    "Stability_27": 1,   # wifi 连接
    "Stability_28": 2,   # 蓝牙 wifi 开关
    "Stability_29": 5,    # 通话过程中浏览网页
    "Stability_30": 1,   # 文件管家
    "Stability_31": 5,    # 日历
    "Stability_32": 5,    # 时钟
    "Stability_33": 5,    # 录音机
    "Stability_34": 5,    # 主题
    "Stability_35": 2,   # 应用启动
    "Stability_36": 2,   # 应用切换
}

# 循环次数整体缩放系数：
#   1.0 = 按文档执行；0.1 = 只跑十分之一（快速验证脚本用）
LOOP_SCALE = 1.0

# 单用例循环次数上限。0 表示不限制（按 LOOP_COUNTS）。
# 调试定位问题时设成 1，跑一遍就停，非常省时间。
MAX_LOOP_PER_CASE = 0

# 时长缩放系数，影响所有"保持 N 秒 / 播放 N 分钟"的步骤。
#   1.0 = 按文档执行；0.05 = 全部缩短到 5%（快速验证用）
DURATION_SCALE = 1.0

# 各步骤时长（秒），对应用例文档里的"保持通话 30s""播放 3 分钟"等
DURATIONS = {
    "call_hold": 30,             # 通话保持
    "call_hold_short": 10,       # 通话记录拨号后保持
    "video_record": 30,          # 摄像
    "video_play": 180,           # 本地视频播放 3 分钟
    "video_online": 1800,        # 在线视频播放 30 分钟
    "video_browser": 300,        # 浏览器在线视频 5 分钟
    "music_background": 1200,    # 音乐后台播放 20 分钟
    "music_gap": 5,              # 音乐上一首/下一首之间等待
    "gallery_browse": 60,        # 图库滑动浏览 1 分钟
    "browser_scroll_gap": 10,    # 浏览器每次滚动间隔
    "maps_scroll_gap": 5,        # 地图每次滑动间隔
    "record_audio": 20,          # 录音时长
    "photo_interval": 1.5,       # 连拍间隔
}


def duration(key: str) -> float:
    """按 DURATION_SCALE 折算后的时长（秒）。"""
    return float(DURATIONS.get(key, 0)) * DURATION_SCALE


# ================================================================
# ===== 五、依赖跳过开关（常用） ================================
# ================================================================
# 用例文档里部分用例需要插 SIM 卡或登录账号。
# 按需求"暂时跳过"，默认 True = 跳过。
# 等 SIM 卡/账号准备好后，改成 False 即可放开执行。

# 需要 SIM 卡才能完成的用例（拨号、通话、发短信等）
SKIP_REQUIRE_SIM = True

# 需要登录账号才能完成的用例（邮件、第三方分享等）
SKIP_REQUIRE_LOGIN = True

# 需要联网的用例是否执行。设备无网络时会自动跳过并给出原因。
RUN_NETWORK_CASES = True

# 需要预先放入媒体文件的用例（图库照片、视频、音频）。
# False 时若设备上没有可用于操作的媒体，会自动跳过而不是失败。
MEDIA_REQUIRED_FOR_GALLERY = True


# ================================================================
# ===== 六、测试数据（按需修改） ================================
# ================================================================

# ---- 联系人用例 ----
# 注意：姓名不要带空格。Google 通讯录会把"LTR Auto"拆成
# 名=LTR、姓=Auto，列表里显示成"Auto, LTR"，会导致按名字校验失败。
TEST_CONTACT_NAME = "LTRAuto"
# 新建联系人时输入的电话号码（本机号码，不会被真的拨打）
TEST_CONTACT_PHONE = "13800138000"
# 第二个联系人的姓名（用于"存储在账号/SIM卡中"的重复步骤）
TEST_CONTACT_NAME_2 = "LTRAuto2"

# 新建联系人时是否去点"存储位置"（手机 / 账号 / SIM卡）。
# 多数机型默认存储位置就是手机或已登录账号，界面里没有独立的选择入口；
# 强行去找容易点错控件，所以默认关闭。
# 若你的机器确实需要在新建页面选择存储位置，把它改成 True。
CONTACTS_SELECT_STORAGE = False

# ---- 通话用例（需 SIM 卡） ----
# 紧急号码 / 运营商客服号码，用例文档列出的是：112/10010/10086/10000
# 112 无需 SIM 即可拨打；其余需要插卡。
TEST_CALL_NUMBERS = ["112", "10086", "10010", "10000"]

# ---- 短信用例（需 SIM 卡） ----
TEST_SMS_TEXT = "LTR Auto Test Message"

# ---- WiFi 用例 ----
# 目标 WiFi 名称与密码；留空则从"已保存网络"里挑一个已连接的使用
TEST_WIFI_SSID = ""
TEST_WIFI_PASSWORD = ""

# ---- 浏览器用例 ----
BROWSER_URLS = [
    "https://www.baidu.com",
    "https://www.bilibili.com",
]

# ---- 地图用例 ----
MAP_SEARCH_KEYWORD = "深圳北站"

# ---- 邮件用例（需登录） ----
EMAIL_RECIPIENT = "test@example.com"
EMAIL_SUBJECT = "LTR Auto Test"
EMAIL_BODY = "This is an automated stability test mail."

# ---- 日历用例 ----
CALENDAR_EVENT_TITLE = "LTR Auto Event"

# ---- 通用 ----
# 每个动作之间的最短间隔，避免操作过快导致界面没反应过来
ACTION_INTERVAL = 0.6


# ================================================================
# ===== 七、应用包名与启动 Activity（换机型时需要改） ==========
# ================================================================
# 不同厂商的定制系统包名不同。若换机器后某条用例一直提示
# "应用启动失败"，请把对应包名改成新机器上的包名。
#
# 查看本机包名：  adb shell pm list packages
# 查看启动入口：  adb shell cmd package query-activities --brief \
#                     -a android.intent.action.MAIN \
#                     -c android.intent.category.LAUNCHER

APPS = {
    "contacts": {
        "package": "com.google.android.contacts",
        "activity": "com.android.contacts.activities.PeopleActivity",
    },
    "dialer": {
        "package": "com.google.android.dialer",
        "activity": "com.google.android.dialer.extensions.GoogleDialtactsActivity",
    },
    "messaging": {
        "package": "com.google.android.apps.messaging",
        "activity": "com.google.android.apps.messaging.ui.ConversationListActivity",
    },
    "camera": {
        "package": "com.android.camera2",
        "activity": "com.android.camera.CameraLauncher",
    },
    # 图库：优先 Google 相册；若机器上是别的图库，改这里
    "gallery": {
        "package": "com.android.gallery3d",
        "activity": ".app.GalleryActivity",
        # 候选包（第一个失败时依次尝试）
        "fallbacks": [
            {"package": "com.android.gallery3d", "activity": ".app.GalleryActivity"},
        ],
    },
    # 默认视频播放器：优先 Google 图库（可播放本地视频）
    "video": {
        "package": "com.google.android.apps.photos",
        "activity": "com.google.android.apps.photos.home.HomeActivity",
        "fallbacks": [
            {"package": "com.android.gallery3d", "activity": ""},
            {"package": "com.google.android.videos", "activity": ""},
        ],
    },
    # 在线视频（三方）
    "youtube": {
        "package": "com.google.android.youtube",
        "activity": "com.google.android.youtube.app.honeycomb.Shell$HomeActivity",
    },
    # 音乐：机器上没有独立本地播放器时使用 YouTube Music
    "music": {
        "package": "com.google.android.apps.youtube.music",
        "activity": "com.google.android.apps.youtube.music.activities.MusicActivity",
        "fallbacks": [
            {"package": "com.google.android.apps.youtube.music", "activity": ""},
            {"package": "com.sec.android.app.music", "activity": ""},
        ],
    },
    "browser": {
        "package": "com.android.chrome",
        "activity": "com.google.android.apps.chrome.Main",
        "fallbacks": [
            {"package": "com.android.chrome", "activity": "com.google.android.apps.chrome.IntentDispatcher"},
        ],
    },
    "email": {
        "package": "com.google.android.gm",
        "activity": "com.google.android.gm.ConversationListActivityGmail",
    },
    "maps": {
        "package": "com.google.android.apps.maps",
        "activity": "com.google.android.maps.MapsActivity",
    },
    "settings": {
        "package": "com.android.settings",
        "activity": "com.android.settings.Settings",
    },
    "files": {
        "package": "com.google.android.apps.nbu.files",
        "activity": "com.google.android.apps.nbu.files.home.HomeActivity",
        "fallbacks": [
            {"package": "com.android.documentsui", "activity": ""},
            {"package": "com.google.android.documentsui", "activity": ""},
        ],
    },
    "calendar": {
        "package": "com.google.android.calendar",
        "activity": "com.android.calendar.AllInOneActivity",
    },
    "clock": {
        "package": "com.google.android.deskclock",
        "activity": "com.android.deskclock.DeskClock",
    },
    "recorder": {
        "package": "com.android.soundrecorder",
        "activity": "com.sprd.soundrecorder.RecorderActivity",
    },
    "launcher": {
        "package": "com.android.launcher3",
        "activity": "",
    },
    # 主题 / 壁纸和风格。
    # 大多数机器没有独立"主题"App，实际入口是系统壁纸应用
    # com.android.wallpaper（设置里的"壁纸和风格"）。
    # 若你的机器有独立主题 Store，把 package/activity 换成它即可。
    "theme": {
        "package": "com.android.wallpaper",
        "activity": ".picker.CustomizationPickerActivity",
        "fallbacks": [
            {"package": "com.android.wallpaper", "activity": ""},
            {"package": "com.android.customization.themes", "activity": ""},
            {"package": "com.android.settings", "activity": "com.android.settings.Settings"},
        ],
    },
}

# "应用启动/应用切换"用例（Stability_35/36）要轮流打开的应用列表。
# 至少要 10 个，按需增删；顺序影响"按原顺序重新打开"的检查。
APP_SWITCH_LIST = [
    "camera",
    "dialer",
    "messaging",
    "contacts",
    "browser",
    "music",
    "calendar",
    "clock",
    "files",
    "settings",
    "maps",
    "recorder",
]


# ================================================================
# ===== 八、产物输出（截图 / 日志 / 报告） ======================
# ================================================================

# 项目根目录
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 输出根目录
OUTPUT_DIR = os.environ.get("LTR_OUTPUT_DIR", os.path.join(BASE_DIR, "output"))

# 截图目录
SCREENSHOT_DIR = os.path.join(OUTPUT_DIR, "screenshots")

# 日志目录
LOG_DIR = os.path.join(OUTPUT_DIR, "logs")

# 页面源码目录（排查定位问题用）
PAGE_SOURCE_DIR = os.path.join(OUTPUT_DIR, "pagesource")

# HTML 报告路径
REPORT_PATH = os.path.join(OUTPUT_DIR, "report.html")

# 是否每个用例都截图（会占用较多磁盘）
SCREENSHOT_EVERY_CASE = True

# 是否在失败时保存页面源码 XML（强烈建议开启，方便补定位）
PAGE_SOURCE_ON_FAILURE = True

# 日志级别：DEBUG / INFO / WARNING / ERROR
LOG_LEVEL = "INFO"

# 是否在控制台打印详细日志
LOG_TO_CONSOLE = True


# ================================================================
# ===== 九、断言策略（防止偶发弹窗导致误判） ====================
# ================================================================

# 关键步骤失败后的重试次数（不含首次）
RETRY_TIMES = 1

# 是否把"应用未响应(ANR)/崩溃"直接判为失败
FAIL_ON_CRASH = True

# 忽略的系统弹窗（自动化过程中自动点掉），见 pages/common_page.py
AUTO_DISMISS_POPUPS = True


# ================================================================
# ===== 内部计算：不需要改 ======================================
# ================================================================
def loops_for(case_id: str) -> int:
    """计算某条用例实际要执行的循环次数。"""
    base = LOOP_COUNTS.get(case_id, 1)
    count = max(1, int(round(base * LOOP_SCALE)))
    if MAX_LOOP_PER_CASE and count > MAX_LOOP_PER_CASE:
        count = MAX_LOOP_PER_CASE
    return count


def app(name: str) -> dict:
    """取应用配置（含候选包名列表）。"""
    return APPS[name]


def app_candidates(name: str) -> list:
    """返回某应用的候选 (package, activity) 列表，第一个为默认。"""
    conf = APPS[name]
    result = [(conf["package"], conf.get("activity") or "")]
    for fb in conf.get("fallbacks", []) or []:
        result.append((fb["package"], fb.get("activity") or ""))
    return result


def ensure_dirs() -> None:
    """创建输出目录。"""
    for path in (OUTPUT_DIR, SCREENSHOT_DIR, LOG_DIR, PAGE_SOURCE_DIR):
        os.makedirs(path, exist_ok=True)
