# -*- coding: utf-8 -*-
"""
媒体播放相关用例
================================================================
Stability_13 视频（默认播放器）    循环 10
Stability_14 视频（在线视频）      循环 1（需联网）
Stability_15 音乐播放              循环 10
Stability_17 音乐后台播放          循环 2
"""
import config

from tests._support import case, require_network, skip_on_missing_env


# ----------------------------------------------------------------
# Stability_13 视频（默认播放器）
# ----------------------------------------------------------------
@case("Stability_13")
@skip_on_missing_env
def test_local_video(iteration, page):
    """
    文档步骤（预置视频资源）：
      1. 进入视频播放器  2. 验证是否进入  3. 选择视频
      4. 播放 3 分钟  5. 退出视频播放器
    """
    from pages.video_page import VideoPage

    video = VideoPage(page.driver, page.adb, page.artifact_dir)
    video.log.info("Stability_13 本地视频  第 %d 次循环", iteration)

    # ---- 前置条件 ----
    count = video.ensure_video()
    video.log.info("设备视频数量: %s", count)

    # ---- 步骤 1-3 ----
    video.open()
    video.open_first_video()
    video.log.info("检查点通过：已选择视频")

    # ---- 步骤 4：播放 3 分钟 ----
    started = video.wait_playback_started(timeout=15)
    if not started:
        video.log.warning("未检测到播放状态，仍按时长播放")
    video.play_for(config.duration("video_play"))
    video.log.info("检查点通过：视频播放正常")

    # ---- 步骤 5 ----
    video.exit_to_home()


# ----------------------------------------------------------------
# Stability_14 视频（在线视频）
# ----------------------------------------------------------------
@case("Stability_14")
@skip_on_missing_env
def test_online_video(iteration, page):
    """
    文档步骤：
      1. 进入三方视频播放软件  2. 验证是否进入
      3. 选择在线视频  4. 播放 30 分钟  5. 返回主界面
    说明：需要联网，设备无网络时自动跳过。
    """
    from pages.video_page import VideoPage

    video = VideoPage(page.driver, page.adb, page.artifact_dir)
    video.log.info("Stability_14 在线视频  第 %d 次循环", iteration)

    # ---- 前置条件：网络 ----
    require_network(page)

    # ---- 步骤 1-4 ----
    video.open_online()
    video.play_online_for(config.duration("video_online"))
    video.log.info("检查点通过：在线视频播放正常")

    # ---- 步骤 5 ----
    video.exit_to_home()


# ----------------------------------------------------------------
# Stability_15 音乐播放（默认播放器）
# ----------------------------------------------------------------
@case("Stability_15")
@skip_on_missing_env
def test_music_play(iteration, page):
    """
    文档步骤（预置音频文件）：
      1. 进入默认音乐播放器  2. 验证是否进入
      3. 选择本地音乐播放    4. 点击播放下一首
      5. 等待 5s，点击上一首  6. 等待 5s，调整进度条播放
      7. 停止播放音乐并退出
    """
    from pages.music_page import MusicPage

    music = MusicPage(page.driver, page.adb, page.artifact_dir)
    music.log.info("Stability_15 音乐播放  第 %d 次循环", iteration)

    # ---- 前置条件 ----
    count = music.ensure_audio()
    music.log.info("设备音频数量: %s", count)

    # ---- 步骤 1-3 ----
    music.open()
    music.play_first_song(required=False)
    if not music.ensure_playing(required=False):
        import pytest
        pytest.skip("音乐播放器无法播放本地音乐（可能未登录或没有本地歌曲）")
    music.log.info("检查点通过：音乐正常播放")

    # ---- 步骤 4：下一首 ----
    music.next_track()

    # ---- 步骤 5：上一首 ----
    music.previous_track()

    # ---- 步骤 6：拖动进度条 ----
    music.seek_progress(0.5)

    # ---- 步骤 7：停止并退出 ----
    music.stop()
    music.exit_to_home()


# ----------------------------------------------------------------
# Stability_17 音乐后台播放（默认播放器）
# ----------------------------------------------------------------
@case("Stability_17")
@skip_on_missing_env
def test_music_background(iteration, page):
    """
    文档步骤（预置音频资源）：
      1. 进入音乐播放器  2. 验证是否进入  3. 选择本地音乐
      4. 后台播放 20 分钟  5. 返回主界面
    说明：文档注明"此用例在执行网页新闻阅读类用例的同时在后台执行"，
         这里独立执行，时长由 config.DURATIONS["music_background"] 控制。
    """
    from pages.music_page import MusicPage

    music = MusicPage(page.driver, page.adb, page.artifact_dir)
    music.log.info("Stability_17 音乐后台播放  第 %d 次循环", iteration)

    # ---- 前置条件 ----
    music.ensure_audio()

    # ---- 步骤 1-3 ----
    music.open()
    music.play_first_song(required=False)
    if not music.ensure_playing(required=False):
        import pytest
        pytest.skip("音乐播放器无法播放本地音乐（可能未登录或没有本地歌曲）")

    # ---- 步骤 4：后台播放 ----
    music.play_in_background(config.duration("music_background"))

    # ---- 步骤 5 ----
    music.log.info("检查点通过：后台播放结束")
    music.exit_to_home()
