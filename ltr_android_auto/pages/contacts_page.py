# -*- coding: utf-8 -*-
"""
联系人页面  com.google.android.contacts
对应用例：Stability_01 联系人

实现要点
--------
1. 通讯录列表是"虚拟化列表"，没滚动到的条目不在 UI 树里，
   所以"新建/删除是否成功"优先用联系人数据库校验（adb content query），
   比在界面里找更准，也不受列表是否滚动到影响。
2. 每个关键动作都验证结果（编辑页是否真的打开、保存后是否真的多了一条），
   避免"点了但没生效"被当成成功。
"""
import config
import locators
from core.base_page import BasePage, ElementNotFound
from core import logger

log = logger.get("contacts")


class ContactsPage(BasePage):
    MARKER = "contacts.fab_create"

    # ------------------------------------------------------------
    # 进入 / 退出
    # ------------------------------------------------------------
    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("contacts")
        self.wait_page(name="联系人界面")
        return self

    def exit_to_home(self):
        self.home()

    # ------------------------------------------------------------
    # 列表页 / 搜索
    # ------------------------------------------------------------
    def ensure_list(self, tries=3):
        """确保回到联系人列表（能看到右下角新建按钮）。"""
        for _ in range(tries):
            if self.exists("contacts.fab_create", timeout=2):
                return True
            # 可能处于搜索结果页 / 详情页 / 编辑页
            if self.exists("contacts.editor_name", timeout=1):
                if not self.tap("contacts.editor_cancel", timeout=2, required=False):
                    self.back(settle=1.0)
            else:
                self.back(settle=1.0)
        ok = self.exists("contacts.fab_create", timeout=3)
        if not ok:
            self.log.warning("未能回到联系人列表")
        return ok

    def search(self, name):
        """用通讯录搜索框筛选联系人。"""
        if not self.tap("contacts.search_bar", timeout=5, required=False):
            return False
        self.sleep(config.PAGE_SETTLE_WAIT)
        # 搜索页的输入框（id 带 open_search_view_edit_text）
        field = self.find("contacts.search_field", timeout=4)
        if field is None:
            field = self.find("contacts.search_bar", timeout=2)
        if field is None:
            return False
        try:
            field.click()
        except Exception:
            self.tap_element(field)
        self.sleep(config.IME_WAIT)
        self.clear_text(field)
        try:
            field.send_keys(name)
        except Exception:
            try:
                self.driver.execute_script("mobile: type", {"text": name})
            except Exception:
                return False
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    def clear_search(self):
        """退出搜索，回到完整列表。"""
        for _ in range(2):
            if self.exists("contacts.fab_create", timeout=1):
                return True
            self.back(settle=0.8)
        return self.exists("contacts.fab_create", timeout=2)

    # ------------------------------------------------------------
    # 查找联系人
    # ------------------------------------------------------------
    @staticmethod
    def contact_locator(name):
        """按姓名精确定位联系人条目。"""
        return locators.t(name)

    @staticmethod
    def contact_locator_loose(name):
        """按姓名模糊定位（机型可能把姓名重排/加后缀）。"""
        return locators.t_contains(name)

    @staticmethod
    def _result_locator(name, loose=False):
        """
        搜索结果里的联系人条目。

        关键点：搜索时输入的姓名会显示在搜索输入框里，
        如果直接按文字匹配，第一个命中的往往是那个输入框本身
        （点它没有任何反应）。所以这里排除 EditText。
        """
        q = locators._quote(name)
        if loose:
            expr = ('//*[contains(@text, %s) and not(self::android.widget.EditText)]' % q)
        else:
            expr = ('//*[( @text=%s or @content-desc=%s ) '
                    'and not(self::android.widget.EditText)]' % (q, q))
        return locators.x(expr)

    def contact_exists(self, name):
        """界面里是否看得到该联系人（只看当前可见区域）。"""
        if self.exists(self.contact_locator(name), timeout=3):
            return True
        return self.exists(self.contact_locator_loose(name), timeout=2)

    def contact_in_database(self, name):
        """联系人数据库里是否有该联系人（最可靠的判断）。"""
        if not self.adb:
            return None
        try:
            return self.adb.has_contact(name)
        except Exception as exc:
            self.log.debug("查询联系人数据库失败: %s", exc)
            return None

    def find_contact(self, name, timeout=None, required=False):
        """在界面上找联系人条目；当前列表没有就自动搜索。"""
        timeout = config.EXPLICIT_WAIT if timeout is None else timeout

        el = self.find(self._result_locator(name), timeout=timeout)
        if el is None:
            el = self.find(self._result_locator(name, loose=True), timeout=3)

        if el is None and self.search(name):
            el = self.find(self._result_locator(name), timeout=6)
            if el is None:
                el = self.find(self._result_locator(name, loose=True), timeout=3)

        if el is None and required:
            raise ElementNotFound("联系人列表里找不到【%s】" % name)
        return el

    def open_contact(self, name, required=True):
        """点开联系人详情。"""
        el = self.find_contact(name, required=required)
        if el is None:
            return False
        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    # ------------------------------------------------------------
    # 新建联系人
    # ------------------------------------------------------------
    def tap_create(self, verify=True):
        """点击"创建联系人"并确认编辑页真的打开了。"""
        before = self.exists("contacts.editor_name", timeout=1)

        if not self.tap("contacts.fab_create", timeout=config.EXPLICIT_WAIT):
            size = self.driver.get_window_size()
            self.tap_xy(size["width"] * 0.85, size["height"] * 0.80)
        self.sleep(config.PAGE_SETTLE_WAIT)

        if not verify:
            return True

        # 编辑页标志：出现"姓名"输入框
        if self.exists("contacts.editor_name", timeout=8):
            return True

        # 再试一次（有时第一次点击被列表动画吃掉）
        self.log.warning("单击新建按钮没有打开编辑页，重试")
        self.tap("contacts.fab_create", timeout=5, required=False)
        self.sleep(config.PAGE_SETTLE_WAIT)
        if self.exists("contacts.editor_name", timeout=8):
            return True

        raise AssertionError(
            "点了【创建联系人】但编辑页没有打开。\n"
            "请检查 locators.py 里 contacts.fab_create / contacts.editor_name 的定位。")

    def create_contact(self, name=None, phone=None, save_to=None):
        """
        新建联系人并保存，返回 (姓名, 是否确认已入库)。

        save_to: None       -> 用系统默认存储位置（推荐）
                 "phone"    -> 选择"手机"
                 "account"  -> 选择已登录账号
        """
        name = name or config.TEST_CONTACT_NAME
        phone = phone or config.TEST_CONTACT_PHONE

        self.ensure_list()
        self.tap_create()

        # 姓名
        self.type_text("contacts.editor_name", name, clear_first=True)
        self.hide_keyboard()

        # 电话：输入框自带国家码前缀，直接追加数字
        if self.type_text("contacts.editor_phone", phone, clear_first=False):
            self.hide_keyboard()

        # 存储位置（默认不选，见 config.CONTACTS_SELECT_STORAGE）
        if save_to and config.CONTACTS_SELECT_STORAGE:
            self.select_save_location(save_to)

        self._save_editor()
        self.dismiss_popups(rounds=2)

        if not self._wait_in_database(name):
            raise AssertionError(
                "点了【保存】但没有在联系人数据库里查到【%s】。\n"
                "可能原因：保存按钮没点中、被弹窗挡住、或存到了需要同步的账号。\n"
                "请查看 output/pagesource 下保存的页面做定位排查。" % name)
        return name

    def _save_editor(self, attempts=2):
        """点击保存，直到编辑页关闭。"""
        for i in range(attempts):
            if self.tap("contacts.editor_save", timeout=config.EXPLICIT_WAIT, required=False):
                self.log.info("已点击保存（第 %d 次）", i + 1)
            else:
                self.tap_by_text("保存", "Save", required=False)
            self.sleep(config.PAGE_SETTLE_WAIT)

            # 编辑页消失 = 保存动作生效
            if not self.exists("contacts.editor_name", timeout=2):
                return True
            self.log.warning("保存后仍停在编辑页，重试")
        raise AssertionError("保存联系人失败：点了【保存】后仍停留在编辑页面")

    def _wait_in_database(self, name, timeout=10):
        """等待联系人出现在数据库里（保存是异步写库）。"""
        import time
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.contact_in_database(name):
                return True
            time.sleep(1)
        return False

    def select_save_location(self, target):
        """切换"保存到"位置。找不到入口时视为使用默认值。"""
        key = {"phone": "contacts.save_location_phone",
               "account": "contacts.save_location_account"}.get(target)
        if not key:
            return False
        el = self.find(key, timeout=3)
        if el is None:
            self.log.info("未找到存储位置选项，使用系统默认位置")
            return False
        self.tap_element(el)
        self.sleep(config.SHORT_WAIT)
        self.log.info("已选择存储位置: %s", target)
        return True

    # ------------------------------------------------------------
    # 拨打联系人
    # ------------------------------------------------------------
    def call_contact(self, name, required=True):
        """
        在联系人详情页点击拨号。
        需要电话能力（插卡）；required=False 时失败只记日志。
        """
        if not self.open_contact(name, required=required):
            return False
        called = False
        el = self.find("contacts.call_button", timeout=5)
        if el is not None:
            self.tap_element(el)
            self.sleep(config.PAGE_SETTLE_WAIT)
            called = True
        if not called:
            if required:
                raise ElementNotFound(
                    "联系人详情页没有找到拨号按钮。"
                    "若不想在联系人用例里验证通话，请把 config.SKIP_REQUIRE_SIM 设为 True。")
            self.log.info("未找到拨号按钮，跳过拨号步骤")
        return called

    def end_call(self):
        from pages.dialer_page import DialerPage
        return DialerPage(self.driver, self.adb, self.artifact_dir).end_call()

    # ------------------------------------------------------------
    # 删除联系人
    # ------------------------------------------------------------
    def delete_contact(self, name):
        """
        删除联系人。

        实测 Google 通讯录的"查看页"没有溢出菜单，
        删除入口在"修改联系人"（编辑页）的右上角菜单里，
        所以这里先进入编辑页再删。
        """
        self.ensure_list()
        if not self.open_contact(name, required=False):
            self.log.warning("要删除的联系人不存在: %s", name)
            return False

        # 进入编辑页
        if not self.tap("contacts.detail_edit", timeout=6, required=False):
            self.log.warning("详情页没有找到【修改联系人】按钮，尝试长按删除")
            return self._delete_by_long_press(name)
        self.sleep(config.PAGE_SETTLE_WAIT)

        # 编辑页右上角菜单 -> 删除
        if not self.tap("contacts.editor_more", timeout=6, required=False):
            self.log.warning("编辑页没有找到更多选项")
            return False
        self.sleep(config.SHORT_WAIT)

        if not self.tap("contacts.delete_menu", timeout=5, required=False):
            self.log.warning("菜单里没有【删除】")
            return False
        self.sleep(config.SHORT_WAIT)
        self._confirm_delete()
        self.log.info("已触发删除联系人: %s", name)
        return True

    def _delete_by_long_press(self, name):
        """备选：在列表/搜索结果里长按联系人进入多选后删除。"""
        self.clear_search()
        el = self.find_contact(name, required=False)
        if el is None:
            return False
        rect = el.rect
        x = int(rect["x"] + rect["width"] / 2)
        y = int(rect["y"] + rect["height"] / 2)
        self.driver.tap([(x, y)], duration=1300)
        self.sleep(config.PAGE_SETTLE_WAIT)
        if not self.tap("contacts.delete_menu", timeout=5, required=False):
            return False
        self.sleep(config.SHORT_WAIT)
        self._confirm_delete()
        return True

    def _confirm_delete(self):
        """删除确认对话框。"""
        if not self.tap("contacts.delete_confirm", timeout=4, required=False):
            self.tap_by_text("删除", "Delete", required=False)
        self.sleep(config.PAGE_SETTLE_WAIT)
        self.dismiss_popups(rounds=1)

    def verify_deleted(self, name, timeout=10):
        """校验联系人确实被删除了。"""
        import time
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.contact_in_database(name) is False:
                self.clear_search()
                return True
            time.sleep(1)
        raise AssertionError("联系人【%s】删除后仍然存在于联系人数据库中" % name)

    # ------------------------------------------------------------
    # 辅助
    # ------------------------------------------------------------
    def verify_created(self, name):
        """校验联系人已创建成功。"""
        if self.contact_in_database(name):
            return True
        el = self.find_contact(name, timeout=config.EXPLICIT_WAIT)
        if el is None:
            raise AssertionError(
                "新建联系人【%s】校验失败：数据库和列表里都没有。\n"
                "提示：若通讯录把姓名重排（如【姓, 名】），"
                "请把 config.TEST_CONTACT_NAME 改成不含空格的单个词。" % name)
        return True

    def contact_count(self):
        """当前列表里可见的联系人条目数（粗略）。"""
        return len(self.find_all("contacts.list", timeout=4))
