# -*- coding: utf-8 -*-
"""
LTR 稳定性自动化测试 —— 元素定位【配置区】
================================================================
这里的每一条都是"元素名 -> 候选定位列表"。
查找时按列表顺序依次尝试，第一个找到的就用，所以：

  * 想优先用哪个定位，就把它放到前面
  * 中文文案在前、英文文案在后 —— 切换系统语言也能用
  * 机器差异大、定位失败时，只需在本文件补一条候选即可
    不需要改任何用例代码

定位优先级建议
--------------
1. resource-id      —— 最稳定，与语言无关      rid("...:id/xxx")
2. content-desc     —— 较稳定                  d("...")
3. text（中英文）   —— 兜底                    t("中文", "English")
4. XPath 结构       —— 最后手段                x(...)

出问题时的排查方法
------------------
运行后看 output/pagesource/ 里保存的 XML，把里面的
resource-id / text / content-desc 复制过来加一条候选即可。
================================================================
"""

from appium.webdriver.common.appiumby import AppiumBy
import config


# ----------------------------------------------------------------
# 内部工具：把中英文候选按设备语言排好序
# ----------------------------------------------------------------
def _lang_order():
    lang = (config.UI_LANGUAGE or "auto").lower()
    if lang.startswith("zh"):
        return ["zh", "en"]
    if lang.startswith("en"):
        return ["en", "zh"]
    return ["zh", "en"]


_ORDER = _lang_order()


def T(zh, en=None):
    """返回按语言排好序的文案候选列表。T("保存", "Save")"""
    if en is None:
        en = zh
    pair = {"zh": zh, "en": en}
    return [pair[k] for k in _ORDER if pair.get(k)]


def _quote(value: str) -> str:
    """XPath 字符串安全转义。"""
    if '"' not in value:
        return '"%s"' % value
    if "'" not in value:
        return "'%s'" % value
    parts = value.split('"')
    return "concat(%s)" % ", '\"', ".join('"%s"' % p for p in parts)


def rid(resource_id: str):
    """按完整 resource-id 定位。"""
    return (AppiumBy.ID, resource_id)


def rid_contains(partial: str):
    """按 resource-id 片段定位（包名不同的机型也能用）。"""
    return (AppiumBy.XPATH, "//*[contains(@resource-id, %s)]" % _quote(partial))


def d(text: str):
    """按 content-desc 定位。"""
    return (AppiumBy.ACCESSIBILITY_ID, text)


def d_contains(partial: str):
    return (AppiumBy.XPATH, "//*[contains(@content-desc, %s)]" % _quote(partial))


def t(*texts: str):
    """按文字（text 或 content-desc）定位，可传多个候选。"""
    conds = []
    for v in texts:
        conds.append("@text=%s" % _quote(v))
        conds.append("@content-desc=%s" % _quote(v))
    return (AppiumBy.XPATH, "//*[%s]" % " or ".join(conds))


def t_contains(*texts: str):
    conds = []
    for v in texts:
        conds.append("contains(@text, %s)" % _quote(v))
        conds.append("contains(@content-desc, %s)" % _quote(v))
    return (AppiumBy.XPATH, "//*[%s]" % " or ".join(conds))


def t_any(labels):
    """T(...) 的结果可以直接展开成多个候选定位。"""
    return [t(v) for v in labels]


def x(expr: str):
    """自定义 XPath（expr 是 // 开头的完整表达式）。"""
    return (AppiumBy.XPATH, expr)


def cls_rid(class_name: str, resource_id: str):
    """类名 + id 组合，防止 id 重复。"""
    return (AppiumBy.XPATH,
            "//android.widget.%s[@resource-id=%s]" % (class_name, _quote(resource_id)))


# ================================================================
# ===== 定位配置区开始 ==========================================
# ================================================================

LOCATORS = {

    # ------------------------------------------------------------
    # 通用：系统弹窗 / 授权 / 引导
    # ------------------------------------------------------------
    # 只放"点了没有副作用"的按钮，避免误关应用
    "popup.confirm_buttons": [
        t(*T("允许", "Allow")),
        t(*T("确定", "OK")),
        t(*T("同意", "Agree")),
        t(*T("知道了", "Got it")),
        t(*T("开始使用", "Get started")),
        t(*T("继续", "Continue")),
        t(*T("以后再说", "Not now")),
        t(*T("稍后", "Later")),
        t(*T("跳过", "Skip")),
        t(*T("不再提醒", "Don't show again")),
        t("Show me", "No thanks", "Got it", "Dismiss"),
        t(*T("允许所有", "Allow all")),
        t(*T("仅在使用中允许", "While using the app")),
        t(*T("始终允许", "Allow all the time")),
    ],

    # 应用崩溃 / 无响应对话框
    "popup.crash_buttons": [
        t(*T("关闭应用", "Close app"), *T("确定", "OK")),
    ],

    # ------------------------------------------------------------
    # 通用：桌面 / 最近任务
    # ------------------------------------------------------------
    # 桌面搜索栏（判断是否回到桌面）
    "home.search_bar": [
        rid_contains("launcher3:id/search_container"),
        rid_contains("launcher:id/search_container"),
        t_contains("搜索"),
    ],
    # 最近任务界面的"全部清除"
    "recents.clear_all": [
        t(*T("全部清除", "Clear all")),
        t(*T("清除全部", "Clear all")),
        rid_contains("clear_all"),
        rid_contains("btn_clear_all"),
        d_contains("Clear all"),
    ],

    # ------------------------------------------------------------
    # 联系人  com.google.android.contacts
    # ------------------------------------------------------------
    "contacts.fab_create": [
        rid("com.google.android.contacts:id/floating_action_button"),
        t(*T("创建联系人", "Create contact")),
    ],
    "contacts.list": [
        rid("com.google.android.contacts:id/contact_list"),
        rid_contains("contacts:id/recycler_view"),
    ],
    "contacts.bottom_nav_contacts": [
        rid("com.google.android.contacts:id/contacts"),
        t(*T("通讯录", "Contacts")),
    ],
    # 搜索：列表页的搜索条 + 搜索页里的输入框
    "contacts.search_bar": [
        rid("com.google.android.contacts:id/open_search_bar"),
        rid_contains("open_search_view_edit_text"),
        t(*T("搜索联系人", "Search contacts")),
    ],
    "contacts.search_field": [
        rid_contains("open_search_view_edit_text"),
        rid("com.google.android.contacts:id/open_search_bar"),
        x('//android.widget.EditText'),
    ],
    "contacts.editor_name": [
        x('//android.widget.EditText[@text=%s or @text=%s]' % (_quote("姓名"), _quote("Name"))),
        x('//android.widget.EditText[contains(@text, %s) or contains(@text, %s)]'
          % (_quote("姓名"), _quote("Name"))),
        x('(//android.widget.EditText)[1]'),
    ],
    "contacts.editor_phone": [
        x('//android.widget.EditText[@text=%s or @text=%s]'
          % (_quote("+86"), _quote("+1"))),
        x('(//android.widget.EditText)[2]'),
        x('//*[contains(@text, %s)]/following::android.widget.EditText[1]' % _quote("电话")),
    ],
    "contacts.editor_save": [
        t(*T("保存", "Save")),
        d("Save"),
    ],
    "contacts.editor_cancel": [
        t(*T("取消", "Cancel")),
    ],
    "contacts.editor_more": [
        t(*T("联系人菜单的更多选项", "More options")),
        d_contains("更多选项"),
    ],
    # 联系人详情页（查看页）上的按钮 —— 实测描述如下
    "contacts.detail_edit": [
        rid("com.google.android.contacts:id/menu_insert_or_edit"),
        t(*T("修改联系人", "Edit contact")),
        d_contains("修改联系人"),
    ],
    "contacts.detail_settings": [
        rid("com.google.android.contacts:id/menu_settings"),
        d_contains("联系人设置"),
    ],
    # 详情页顶部的"打电话"按钮（注意是"打电话"，不是"拨打电话"）
    "contacts.call_button": [
        t(*T("打电话", "Call")),
        d_contains("打电话"),
        d_contains("Call"),
    ],
    # 存储位置选择：手机 / 账号 / SIM 卡
    "contacts.save_location_phone": [
        t(*T("手机", "Phone")),
        t(*T("仅保存在此手机", "This device only")),
    ],
    "contacts.save_location_account": [
        t(*T("账号", "Account")),
    ],
    "contacts.row_by_name": None,   # 运行时按姓名生成，见 pages/contacts_page.py
    "contacts.delete_menu": [
        t(*T("删除", "Delete")),
    ],
    # 删除确认框：实测 Google 通讯录的文案是
    #   "要移至“回收站”吗？"  按钮有 取消 / 移至“回收站”
    # 标题里同样含"回收站"，所以只点"可点击"的那个，避免点到标题上。
    "contacts.delete_confirm": [
        x('//*[contains(@text, %s) and @clickable="true"]' % _quote("回收站")),
        x('//*[contains(@text, %s) and @clickable="true"]' % _quote("Trash")),
        x('//*[contains(@text, %s) and @clickable="true"]' % _quote("删除")),
        x('//*[contains(@text, %s) and @clickable="true"]' % _quote("Delete")),
        t(*T("删除", "Delete")),
        t(*T("确定", "OK")),
    ],

    # ------------------------------------------------------------
    # 电话  com.google.android.dialer
    # ------------------------------------------------------------
    "dialer.tab_keypad": [
        rid("com.google.android.dialer:id/tab_dialpad"),
        t(*T("拨号键盘", "Keypad")),
    ],
    "dialer.tab_call_log": [
        rid("com.google.android.dialer:id/tab_call_history"),
        t(*T("主屏幕", "Home")),
    ],
    "dialer.call_log_list": [
        rid("com.google.android.dialer:id/call_log_recycler_view"),
    ],
    "dialer.call_log_entry": [
        rid("com.google.android.dialer:id/call_log_entry_card"),
        rid_contains("call_log_entry_card"),
    ],
    "dialer.call_button": [
        rid("com.google.android.dialer:id/call_button"),
        d_contains("拨打电话"),
        d_contains("Call"),
    ],
    # 拨号键盘上的数字键（0-9 * #）
    "dialer.key": None,             # 运行时生成，见 pages/dialer_page.py
    "dialer.dial_fab": [
        t(*T("拨号", "Call")),
        rid_contains("dialpad_voicemail"),
        rid_contains("floating_action_button"),
        t("Call"),
    ],
    # 通话中界面
    "dialer.in_call_end": [
        t(*T("结束通话", "End call")),
        rid_contains("incall_end_call"),
        rid("com.google.android.dialer:id/incall_end_call"),
    ],
    "dialer.in_call_screen": [
        t(*T("结束通话", "End call")),
        rid_contains("incall_end_call"),
    ],

    # ------------------------------------------------------------
    # 信息  com.google.android.apps.messaging
    # ------------------------------------------------------------
    "messaging.start_chat_fab": [
        rid("com.google.android.apps.messaging:id/start_chat_fab"),
        t(*T("开始聊天", "Start chat")),
    ],
    "messaging.recipient_field": [
        rid_contains("ContactSearchField"),
        x('//android.widget.EditText'),
    ],
    "messaging.recipient_row": [
        x('//*[contains(@resource-id, "contact_row")]'),
        x('//*[contains(@content-desc, "接收人")]'),
    ],
    "messaging.compose_field": [
        rid("com.google.android.apps.messaging:id/compose_message_text"),
        rid_contains("compose_message_text"),
        x('//android.widget.EditText[contains(@text, %s) or contains(@text, %s)]'
          % (_quote("短信"), _quote("Text"))),
    ],
    "messaging.send_button": [
        rid("com.google.android.apps.messaging:id/send_message_button_icon"),
        rid_contains("send_message_button"),
        t(*T("发送", "Send")),
    ],
    "messaging.sent_bubble": [
        rid_contains("message_text"),
        x('//*[contains(@text, "%s")]' % "LTR"),
    ],

    # ------------------------------------------------------------
    # 相机  com.android.camera2
    # ------------------------------------------------------------
    "camera.shutter": [
        rid("com.android.camera2:id/shutter_button"),
        t(*T("快门", "Shutter")),
    ],
    "camera.switch": [
        rid("com.android.camera2:id/btn_camera_switch"),
        d_contains("摄像头"),
        d_contains("camera"),
    ],
    "camera.thumbnail": [
        rid("com.android.camera2:id/rounded_thumbnail_view"),
        t(*T("图库", "Gallery")),
    ],
    "camera.mode_photo": [
        t(*T("拍照", "Photo")),
        x('//*[@resource-id="com.android.camera2:id/mode_scroll_text"][@text=%s]' % _quote("拍照")),
    ],
    "camera.mode_video": [
        t(*T("视频", "Video")),
        x('//*[@resource-id="com.android.camera2:id/mode_scroll_text"][@text=%s]' % _quote("视频")),
    ],
    # 录像中/录像按钮
    "camera.recording_indicator": [
        t_contains("00:0"),
        rid_contains("recording_time"),
    ],
    # 相机权限/引导
    "camera.allow": [
        t(*T("允许", "Allow")),
        t(*T("仅在使用中允许", "While using the app")),
        t(*T("知道了", "Got it")),
        t(*T("开始使用", "Get started")),
    ],

    # ------------------------------------------------------------
    # 图库  com.google.android.apps.photos / gallery3d
    # ------------------------------------------------------------
    "gallery.tab_photos": [
        t(*T("照片", "Photos")),
        t(*T("图片","Pictures")),
    ],
    "gallery.first_item": [
        x('(//android.widget.ImageView[contains(@content-desc, "照片")])[1]'),
        x('(//android.widget.ImageView[@clickable="true"])[1]'),
        x('(//*[contains(@content-desc, "Photo")])[1]'),
    ],
    "gallery.item_any": [
        x('//android.widget.ImageView[@clickable="true"]'),
        x('//android.widget.ImageView[contains(@content-desc, "照片") or contains(@content-desc, "Photo")]'),
    ],
    "gallery.more_options": [
        t(*T("更多选项", "More options")),
        rid_contains("action_bar_more"),
    ],
    # Google 相册的大图页底部直接有"移至回收站"图标按钮，不用进菜单
    "gallery.delete_menu": [
        t(*T("移至回收站", "Move to trash")),
        t_contains("回收站"),
        t_contains("Trash"),
        t(*T("删除", "Delete")),
        rid_contains("delete"),
    ],
    "gallery.delete_confirm": [
        x('//*[contains(@text, %s) and @clickable="true"]' % _quote("回收站")),
        x('//*[contains(@text, %s) and @clickable="true"]' % _quote("Trash")),
        x('//*[contains(@text, %s) and @clickable="true"]' % _quote("删除")),
        t(*T("允许", "Allow")),
        t(*T("确定", "OK")),
        t(*T("删除", "Delete")),
    ],
    # 大图浏览（点击进入详情）
    "gallery.photo_view": [
        x('//*[@resource-id="com.google.android.apps.photos:id/photo_view"]'),
        x('//*[contains(@content-desc, "照片")]'),
        x('(//android.widget.ImageView)[1]'),
    ],

    # ------------------------------------------------------------
    # 视频 / 音乐（媒体播放）
    # ------------------------------------------------------------
    "media.play_button": [
        rid_contains("play_pause"),
        t(*T("播放", "Play")),
        rid_contains("play_button"),
    ],
    "media.pause_button": [
        rid_contains("play_pause"),
        t(*T("暂停", "Pause")),
    ],
    "media.next": [
        t(*T("下一首", "Next")),
        rid_contains("next"),
    ],
    "media.previous": [
        t(*T("上一首", "Previous")),
        rid_contains("prev"),
    ],
    "media.progress_bar": [
        rid_contains("progress"),
        x('//android.widget.SeekBar'),
    ],
    "media.delete_confirm": [
        t(*T("删除", "Delete")),
        t(*T("确定", "OK")),
        t(*T("移到回收站", "Move to trash")),
    ],

    # ------------------------------------------------------------
    # 浏览器  com.android.chrome
    # ------------------------------------------------------------
    "browser.url_bar": [
        rid("com.android.chrome:id/url_bar"),
        rid_contains("url_bar"),
        x('//android.widget.EditText'),
    ],
    "browser.menu": [
        t(*T("打开菜单", "Open menu")),
        rid("com.android.chrome:id/menu_button"),
    ],
    "browser.new_tab": [
        rid("com.android.chrome:id/new_tab_button"),
        t(*T("新建标签页", "New tab")),
    ],
    "browser.close_tab": [
        rid_contains("tab_close"),
        t(*T("关闭标签页", "Close tab")),
    ],
    "browser.page_content": [
        rid("com.android.chrome:id/scroll_view"),
        x('//android.webkit.WebView'),
    ],
    # Chrome 首次运行的引导页
    "browser.first_run_positive": [
        rid("com.android.chrome:id/positive_button"),
        t("Show me", "Got it", "接受并继续", "Accept & continue"),
        t(*T("使用", "Use")),
    ],
    "browser.first_run_negative": [
        rid("com.android.chrome:id/negative_button"),
        t(*T("不用了", "No thanks"), "No thanks"),
    ],
    "browser.send_feedback_ok": [
        t(*T("不用了", "No thanks")),
    ],

    # ------------------------------------------------------------
    # 邮件  com.google.android.gm
    # ------------------------------------------------------------
    "email.compose": [
        t(*T("写邮件", "Compose")),
        rid_contains("compose_button"),
        rid("com.google.android.gm:id/compose_button"),
    ],
    "email.to_field": [
        rid("com.google.android.gm:id/to"),
        x('//*[@resource-id="com.google.android.gm:id/to"]'),
    ],
    "email.subject_field": [
        rid("com.google.android.gm:id/subject"),
    ],
    "email.body_field": [
        rid("com.google.android.gm:id/body"),
    ],
    "email.send_button": [
        t(*T("发送", "Send")),
        rid("com.google.android.gm:id/send"),
        t(*T("发送", "Send")),
    ],
    "email.conversation_list": [
        rid("com.google.android.gm:id/conversation_list"),
        rid_contains("conversation_list"),
    ],
    "email.first_mail": [
        x('(//*[contains(@resource-id, "conversation_list")]//android.widget.LinearLayout)[1]'),
        x('(//*[contains(@resource-id, "conversation_list")]/android.widget.FrameLayout)[1]'),
    ],

    # ------------------------------------------------------------
    # 地图  com.google.android.apps.maps
    # ------------------------------------------------------------
    "maps.search_box": [
        rid("com.google.android.apps.maps:id/search_omnibox_text_box"),
        t(*T("搜索此处", "Search here")),
        t(*T("搜索", "Search")),
    ],
    "maps.search_result": [
        x('(//*[contains(@resource-id, "search_result")])[1]'),
        x('(//android.widget.LinearLayout[contains(@content-desc, "南站")])[1]'),
    ],
    "maps.map_view": [
        rid("com.google.android.apps.maps:id/map_frame"),
        x('//*[contains(@resource-id, "map")]'),
    ],

    # ------------------------------------------------------------
    # 设置  com.android.settings
    # ------------------------------------------------------------
    # 一级菜单
    "settings.network_internet": [
        t(*T("网络和互联网", "Network & internet")),
        t(*T("互联网", "Internet")),
    ],
    "settings.connected_devices": [
        t(*T("已连接的设备", "Connected devices")),
        t(*T("蓝牙", "Bluetooth")),
    ],
    "settings.display": [
        t(*T("显示", "Display")),
    ],
    "settings.system": [
        t(*T("系统", "System")),
    ],
    "settings.about_phone": [
        t(*T("关于手机", "About phone")),
    ],
    # 二级：互联网 / WLAN
    "settings.internet_entry": [
        t(*T("互联网", "Internet")),
        t(*T("WLAN", "Wi-Fi")),
        t(*T("WLAN", "Wi‑Fi")),
    ],
    "settings.wifi_toggle": [
        rid("com.android.settings:id/switchWidget"),
        x('//*[@resource-id="com.android.settings:id/switchWidget"]'),
        x('//android.widget.Switch'),
    ],
    "settings.wifi_switch_widget": [
        x('(//android.widget.Switch)[1]'),
        rid_contains("switchWidget"),
    ],
    "settings.wifi_entry_network": [
        x('//*[contains(@resource-id, "preference")]'),
    ],
    "settings.wifi_add_network": [
        t(*T("添加网络", "Add network")),
    ],
    "settings.wifi_password": [
        rid_contains("password"),
        x('//android.widget.EditText'),
    ],
    "settings.wifi_connect": [
        t(*T("连接", "Connect")),
    ],
    "settings.wifi_forget": [
        t(*T("清除", "Forget")),
        t(*T("忘记", "Forget")),
    ],
    # 蓝牙
    "settings.bluetooth_toggle": [
        rid("com.android.settings:id/switchWidget"),
        x('//android.widget.Switch[1]'),
    ],
    "settings.bluetooth_switch": [
        x('(//android.widget.Switch)[1]'),
        rid_contains("switchWidget"),
        rid_contains("bt_switch"),
    ],
    # 开发者选项 / 语言（预置条件用）
    "settings.developer_options": [
        t(*T("开发者选项", "Developer options")),
    ],
    "settings.stay_awake": [
        t(*T("保持唤醒状态", "Stay awake")),
    ],
    "settings.system_language": [
        t(*T("语言和输入法", "Languages & input")),
        t(*T("语言和输入法", "Language & input")),
    ],
    "settings.never_sleep": [
        t(*T("休眠", "Screen timeout")),
        t(*T("屏幕超时", "Screen timeout")),
    ],

    # ------------------------------------------------------------
    # 文件管家  com.google.android.apps.nbu.files
    # ------------------------------------------------------------
    "files.search_bar": [
        rid("com.google.android.apps.nbu.files:id/search_bar"),
    ],
    "files.category_images": [
        t(*T("图片", "Images")),
        rid_contains("image_category_item_view"),
        rid_contains("category_item_view"),
    ],
    "files.any_file": [
        x('(//*[contains(@resource-id, "file_item")])[1]'),
        x('(//android.widget.TextView[contains(@text, ".")])[1]'),
        x('(//*[contains(@content-desc, "文件")])[1]'),
    ],
    "files.more_menu": [
        t(*T("显示文件操作", "Show file actions")),
        t(*T("更多选项", "More options")),
        t_contains("更多选项"),
        t_contains("More options"),
        rid_contains("overflow"),
    ],
    "files.copy_menu": [
        t(*T("复制到", "Copy to")),
        t(*T("复制", "Copy")),
    ],
    "files.paste_menu": [
        t(*T("粘贴", "Paste")),
        t(*T("粘贴到此文件夹", "Paste here")),
        t(*T("移动到", "Move to")),
    ],
    "files.new_folder": [
        t(*T("新建文件夹", "New folder")),
        t_contains("新建文件夹"),
        t_contains("New folder"),
    ],
    "files.storage_root": [
        t(*T("所有存储空间", "All storage")),
        t_contains("内部存储"),
        t_contains("Internal storage"),
    ],

    # ------------------------------------------------------------
    # 日历  com.google.android.calendar
    # ------------------------------------------------------------
    "calendar.fab_create": [
        rid("com.google.android.calendar:id/floating_action_button"),
        d_contains("创建菜单"),
        d_contains("Create menu"),
        d_contains("新建活动"),
        d_contains("Create event"),
    ],
    # 点"创建菜单"后弹出的选项：生日 / 任务 / 活动
    "calendar.menu_event": [
        t(*T("活动", "Event")),
        t(*T("事件", "Event")),
    ],
    "calendar.event_title": [
        rid("com.google.android.calendar:id/title"),
        x('//android.widget.EditText[contains(@text, %s) or contains(@text, %s)]'
          % (_quote("添加标题"), _quote("Add title"))),
        x('(//android.widget.EditText)[1]'),
    ],
    "calendar.event_save": [
        t(*T("保存", "Save")),
    ],
    "calendar.event_more": [
        t(*T("更多选项", "More options")),
    ],
    "calendar.event_delete": [
        t(*T("删除", "Delete")),
    ],
    "calendar.event_row": None,     # 运行时按标题生成
    "calendar.date_picker": [
        rid("com.google.android.calendar:id/date_picker_button"),
        d_contains("十二月"),
        d_contains("月"),
    ],
    "calendar.today": [
        rid("com.google.android.calendar:id/action_today"),
        d_contains("跳转到今天"),
    ],
    "calendar.month_view": [
        t(*T("月", "Month")),
        t(*T("切换到月视图", "Switch to month view")),
    ],

    # ------------------------------------------------------------
    # 时钟  com.google.android.deskclock
    # ------------------------------------------------------------
    "clock.tab_alarm": [
        rid("com.google.android.deskclock:id/tab_menu_alarm"),
        t(*T("闹钟", "Alarm")),
    ],
    "clock.fab_add": [
        rid("com.google.android.deskclock:id/fab"),
        t(*T("添加闹钟", "Add alarm")),
    ],
    "clock.timepicker_ok": [
        rid("com.google.android.deskclock:id/material_timepicker_ok_button"),
        t(*T("确定", "OK")),
    ],
    "clock.timepicker_cancel": [
        rid("com.google.android.deskclock:id/material_timepicker_cancel_button"),
        t(*T("取消", "Cancel")),
    ],
    "clock.timepicker_hour": [
        rid("com.google.android.deskclock:id/material_hour_tv"),
    ],
    "clock.timepicker_minute": [
        rid("com.google.android.deskclock:id/material_minute_tv"),
    ],
    "clock.alarm_card": [
        rid("com.google.android.deskclock:id/alarm_card"),
    ],
    "clock.alarm_switch": [
        rid("com.google.android.deskclock:id/onoff"),
    ],
    "clock.alarm_delete": [
        t(*T("删除", "Delete")),
    ],

    # ------------------------------------------------------------
    # 录音机  com.android.soundrecorder
    # ------------------------------------------------------------
    "recorder.record_button": [
        rid("com.android.soundrecorder:id/recordButton"),
        t(*T("开始录音", "Start recording")),
    ],
    "recorder.stop_button": [
        rid("com.android.soundrecorder:id/stopButton"),
        t(*T("列表", "List")),
    ],
    "recorder.timer": [
        rid("com.android.soundrecorder:id/timerView"),
    ],
    "recorder.list_item": [
        rid_contains("file_name"),
        x('(//*[contains(@resource-id, "list")]//android.widget.TextView)[1]'),
    ],
    "recorder.play_item": [
        t(*T("播放", "Play")),
        rid_contains("play"),
    ],
    "recorder.delete_item": [
        t(*T("删除", "Delete")),
    ],

    # ------------------------------------------------------------
    # 主题  （走 设置 -> 显示 -> 壁纸和风格）
    # ------------------------------------------------------------
    "theme.open_from_settings": [
        t(*T("壁纸和风格", "Wallpaper & style")),
        t(*T("壁纸与个性化", "Wallpaper & style")),
        t(*T("主题", "Theme")),
    ],
    "theme.option": [
        x('(//*[contains(@content-desc, "壁纸")])[1]'),
        x('(//*[contains(@resource-id, "thumbnail")])[1]'),
    ],
    "theme.apply": [
        t(*T("应用", "Apply")),
        t(*T("设置壁纸", "Set wallpaper")),
        t(*T("确定", "OK")),
        t(*T("更换壁纸","CHANGE WALLPAPER") ),
    ],

    # ------------------------------------------------------------
    # 系统崩溃/ANR 检测
    # ------------------------------------------------------------
    "system.anr_dialog": [
        t(*T("无响应", "isn't responding")),
        t_contains("无响应"),
        t_contains("isn't responding"),
    ],
}

# ===== 定位配置区结束 ==========================================


# ----------------------------------------------------------------
# 弹窗自动关闭用的"安全按钮"文案
# ----------------------------------------------------------------
# 只放点了没有副作用的中性按钮（不会误退出应用）。
# 这里用纯文本列表，配合页面源码做一次"是否存在"预筛，
# 避免为了找一个不存在的弹窗反复遍历界面（否则非常慢）。
POPUP_TEXTS = [
    ("允许", "Allow"),
    ("确定", "OK"),
    ("同意", "Agree"),
    ("知道了", "Got it"),
    ("开始使用", "Get started"),
    ("继续", "Continue"),
    ("以后再说", "Not now"),
    ("稍后", "Later"),
    ("跳过", "Skip"),
    ("不再提醒", "Don't show again"),
    ("允许所有", "Allow all"),
    ("仅在使用中允许", "While using the app"),
    ("始终允许", "Allow all the time"),
    ("不用了", "No thanks"),
    ("接受并继续", "Accept & continue"),
    ("完成", "Done"),
]


def popup_labels():
    """按当前语言顺序返回弹窗按钮的文案候选（纯文本）。"""
    labels = []
    for zh, en in POPUP_TEXTS:
        labels.extend(T(zh, en))
    return labels


def popup_locator(label):
    """为某个弹窗按钮文案生成候选定位。"""
    return t(label)


# ----------------------------------------------------------------
# 去重：同一个定位写成多条候选时只保留第一个（不影响使用）
# ----------------------------------------------------------------
def _dedupe(candidates):
    seen = set()
    result = []
    for by, value in candidates:
        key = (by, value)
        if key in seen:
            continue
        seen.add(key)
        result.append((by, value))
    return result


for _key, _value in list(LOCATORS.items()):
    if isinstance(_value, list):
        LOCATORS[_key] = _dedupe(_value)
