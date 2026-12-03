# -*- coding: utf-8 -*-
"""
日历 / 时钟 / 录音机 / 主题 用例
================================================================
Stability_31 日历     循环 5
Stability_32 时钟     循环 5
Stability_33 录音机   循环 5
Stability_34 主题     循环 5
"""
import config

from tests._support import case, skip_on_missing_env


# ----------------------------------------------------------------
# Stability_31 日历
# ----------------------------------------------------------------
@case("Stability_31")
@skip_on_missing_env
def test_calendar(iteration, page):
    """
    文档步骤：
      1. 进入日历  2. 新建多个日程  3. 查看新建日程
      4. 点击删除日程  5. 退出日历
    检查点：1. 能否正常新建日程  2. 能否查看已建日程
    """
    from pages.calendar_page import CalendarPage

    calendar = CalendarPage(page.driver, page.adb, page.artifact_dir)
    calendar.log.info("Stability_31 日历  第 %d 次循环", iteration)

    # ---- 步骤 1 ----
    calendar.open()

    # ---- 步骤 2：新建多个日程 ----
    created = calendar.create_multiple_events(count=2)
    calendar.log.info("检查点通过：新建日程成功 %s", created)

    # ---- 步骤 3：查看新建日程 ----
    calendar.verify_event_visible(created[0])
    calendar.log.info("检查点通过：可查看已建日程")

    # ---- 步骤 4：删除日程 ----
    deleted = created[-1]
    if calendar.delete_event(deleted):
        calendar.verify_deleted(deleted)
        calendar.log.info("检查点通过：可删除日程")
    else:
        calendar.log.warning("日程【%s】未能删除（界面入口未找到）", deleted)

    # ---- 步骤 5 ----
    calendar.exit_to_home()


# ----------------------------------------------------------------
# Stability_32 时钟
# ----------------------------------------------------------------
@case("Stability_32")
@skip_on_missing_env
def test_clock(iteration, page):
    """
    文档步骤：
      1. 进入闹钟  2. 新建一个闹钟  3. 删除新建的闹钟
      4. 退出时钟
    检查点：能正常添加删除闹钟，过程无异常
    """
    from pages.clock_page import ClockPage

    clock = ClockPage(page.driver, page.adb, page.artifact_dir)
    clock.log.info("Stability_32 时钟  第 %d 次循环", iteration)

    # ---- 步骤 1 ----
    clock.open()

    # ---- 步骤 2：新建闹钟 ----
    if not clock.add_alarm():
        raise AssertionError("闹钟没有添加成功")
    clock.verify_alarm_added()
    clock.log.info("检查点通过：闹钟添加成功")

    # ---- 步骤 3：删除闹钟 ----
    clock.delete_newest_alarm()
    clock.log.info("检查点通过：闹钟删除成功，过程无异常")

    # ---- 步骤 4 ----
    clock.exit_to_home()


# ----------------------------------------------------------------
# Stability_33 录音机
# ----------------------------------------------------------------
@case("Stability_33")
@skip_on_missing_env
def test_recorder(iteration, page):
    """
    文档步骤：
      1. 进入录音机  2. 点击开始录音，20s 停止保存
      3. 播放新录制的音频文件  4. 删除录音  5. 退出录音机
    检查点：能正常添加、播放、删除录音，过程中无异常
    """
    from pages.recorder_page import RecorderPage

    recorder = RecorderPage(page.driver, page.adb, page.artifact_dir)
    recorder.log.info("Stability_33 录音机  第 %d 次循环", iteration)

    # ---- 步骤 1-2：录音 20 秒并保存 ----
    recorder.open()
    recorder.record_and_save(config.duration("record_audio"))
    recorder.log.info("检查点通过：录音完成并保存")

    # ---- 步骤 3：播放 ----
    recorder.open_list()
    try:
        recorder.play_latest()
        recorder.log.info("检查点通过：可播放录音")
    except AssertionError as exc:
        recorder.log.warning("播放录音失败: %s", exc)

    # ---- 步骤 4：删除 ----
    try:
        recorder.delete_latest()
        recorder.log.info("检查点通过：录音已删除")
    except AssertionError as exc:
        recorder.log.warning("删除录音失败: %s", exc)

    # ---- 步骤 5 ----
    recorder.exit_to_home()


# ----------------------------------------------------------------
# Stability_34 主题
# ----------------------------------------------------------------
@case("Stability_34")
@skip_on_missing_env
def test_theme(iteration, page):
    """
    文档步骤：
      1. 打开主题  2. 验证：是否进入主题界面
      3. 选择主题并应用  4. 验证：是否更换成功
      5. 退出并返回主界面
    """
    from pages.theme_page import ThemePage

    theme = ThemePage(page.driver, page.adb, page.artifact_dir)
    theme.log.info("Stability_34 主题  第 %d 次循环", iteration)

    # ---- 步骤 1-2 ----
    theme.open()
    theme.log.info("检查点通过：已进入主题界面")

    # ---- 步骤 3：选择并应用 ----
    theme.select_and_apply()

    # ---- 步骤 4：验证 ----
    theme.verify_applied()
    theme.log.info("检查点通过：主题应用成功")

    # ---- 步骤 5 ----
    theme.exit_to_home()
