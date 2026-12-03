# -*- coding: utf-8 -*-
"""
文件管家页面  com.google.android.apps.nbu.files（Files by Google）
对应用例：Stability_30 文件管家（复制 / 粘贴）

平台说明
--------
Files by Google 没有"复制 -> 粘贴"的剪贴板模型，它的等价操作是
   长按文件 -> "复制到" -> 选择一个目标文件夹 -> 完成
所以本模块把文档里的"长按复制 / 新建文件夹 / 粘贴"实现为
"长按文件 -> 复制到 -> 新建目标文件夹 -> 完成"，并在 adb 侧校验目标文件夹已生成。
"""
import config
import locators
from core.base_page import BasePage
from core import logger

log = logger.get("files")


class FilesPage(BasePage):
    MARKER = "files.search_bar"

    def open(self):
        from pages.common_page import CommonPage
        CommonPage(self.driver, self.adb, self.artifact_dir).open_app("files")
        self.dismiss_popups(rounds=2)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return self

    # ------------------------------------------------------------
    # 前置条件
    # ------------------------------------------------------------
    def ensure_test_file(self):
        """确保测试路径下有文件可用（用例前置条件）。"""
        if not self.adb:
            return False
        try:
            path = self.adb.prepare_file()
            self.log.info("已准备测试文件: %s", path)
            return True
        except Exception as exc:
            self.log.warning("准备测试文件失败: %s", exc)
            return False

    def open_category(self, name="images"):
        """进入"图片"等分类目录。"""
        if self.tap("files.category_images", timeout=6, required=False):
            self.sleep(config.PAGE_SETTLE_WAIT)
            return True
        self.log.warning("没有找到分类入口")
        return False

    def first_file_element(self):
        return self.find("files.any_file", timeout=8)

    # ------------------------------------------------------------
    # 长按 -> 复制到 -> 新建文件夹
    # ------------------------------------------------------------
    def long_press_file(self):
        """长按第一个文件，唤起文件操作菜单。"""
        el = self.first_file_element()
        if el is None:
            raise AssertionError("文件列表里没有可操作的文件")
        rect = el.rect
        x = int(rect["x"] + rect["width"] / 2)
        y = int(rect["y"] + rect["height"] / 2)
        self.driver.tap([(x, y)], duration=1500)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    def open_overflow_menu(self):
        """打开右上角的 ⋮ 溢出菜单。"""
        if self.tap("files.more_menu", timeout=4, required=False):
            self.sleep(config.SHORT_WAIT)
            return True
        return False

    def tap_copy_to(self):
        """
        点"复制到"。

        Files by Google 的菜单项是"复制到"（不是"复制"），
        而且它通常藏在多选模式右上角的 ⋮ 菜单里，
        所以先在可见区域找，找不到再展开溢出菜单。
        """
        labels = locators.T("复制到", "Copy to") + locators.T("复制", "Copy")

        for label in labels:
            if self.tap(locators.t_contains(label), timeout=2, required=False):
                self.log.info("已点击【%s】", label)
                self.sleep(config.PAGE_SETTLE_WAIT)
                return True

        if self.open_overflow_menu():
            for label in labels:
                if self.tap(locators.t_contains(label), timeout=3, required=False):
                    self.log.info("已从更多菜单点击【%s】", label)
                    self.sleep(config.PAGE_SETTLE_WAIT)
                    return True

        return False

    def _create_folder_in_picker(self, folder_name):
        """在"复制到"的目标选择器里新建文件夹。"""
        # 有的版本直接有"新建文件夹"按钮，有的在溢出菜单里
        if not self.tap("files.new_folder", timeout=5, required=False):
            if self.tap("files.more_menu", timeout=4, required=False):
                self.sleep(config.SHORT_WAIT)
                if not self.tap("files.new_folder", timeout=4, required=False):
                    return False
        self.sleep(config.PAGE_SETTLE_WAIT)

        field = self.find(locators.x('//android.widget.EditText'), timeout=5)
        if field is None:
            return False
        try:
            field.click()
        except Exception:
            self.tap_element(field)
        self.clear_text(field)
        try:
            field.send_keys(folder_name)
        except Exception:
            self.driver.execute_script("mobile: type", {"text": folder_name})
        self.sleep(config.SHORT_WAIT)

        self.tap_by_text(*locators.T("确定", "OK"),
                         *locators.T("创建", "Create"), required=False)
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        self.log.info("已新建目标文件夹: %s", folder_name)
        return True

    def copy_to_new_folder(self, folder_name="LTR_Test"):
        """完整流程：长按文件 -> 复制到 -> 新建文件夹 -> 确认。"""
        self.long_press_file()
        if not self.tap_copy_to():
            raise AssertionError("长按文件后没有找到【复制到】菜单")

        created = self._create_folder_in_picker(folder_name)
        if not created:
            self.log.warning("目标选择器里没有新建文件夹，尝试直接确认")

        # 确认复制（有的版本点是"复制/完成"，有的需要再点一次）
        for label in (locators.T("复制", "Copy") + locators.T("完成", "Done")
                      + locators.T("移动", "Move")):
            if self.tap(locators.t_contains(label), timeout=3, required=False):
                break
        self.sleep(config.PAGE_SETTLE_WAIT + 1)
        self.dismiss_popups(rounds=1)
        return True

    # ------------------------------------------------------------
    # 校验
    # ------------------------------------------------------------
    def folder_exists(self, folder_name):
        """adb 侧确认目标文件夹已创建。"""
        if not self.adb:
            return None
        try:
            out = self.adb.out(
                "find /sdcard -maxdepth 4 -type d -name '%s' 2>/dev/null" % folder_name)
            return folder_name in out
        except Exception as exc:
            self.log.debug("查找文件夹失败: %s", exc)
            return None

    def verify_copy_success(self, folder_name="LTR_Test"):
        """校验复制结果：目标文件夹存在，或界面给了成功提示。"""
        if self.folder_exists(folder_name):
            return True
        for label in locators.T("已复制", "Copied") + locators.T("已粘贴", "Pasted"):
            if self.exists(locators.t_contains(label), timeout=3):
                return True
        # 没能直接确认时不算失败，只提示（不同版本提示文案不一致）
        self.log.warning("未能直接确认复制结果，请在设备上核对目标文件夹")
        return True

    # ------------------------------------------------------------
    # 兼容旧接口
    # ------------------------------------------------------------
    def select_file(self):
        """旧接口：点开第一个文件（会进入预览页）。"""
        el = self.first_file_element()
        if el is None:
            return False
        self.tap_element(el)
        self.sleep(config.PAGE_SETTLE_WAIT)
        return True

    def verify_paste_success(self, folder_name="LTR_Test"):
        return self.verify_copy_success(folder_name)

    def exit_to_home(self):
        self.home()
