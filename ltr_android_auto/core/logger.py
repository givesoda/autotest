# -*- coding: utf-8 -*-
"""日志：同时输出到控制台与文件，每个测试会话一个日志文件。"""
import logging
import os
import sys
from datetime import datetime

import config

_LOGGER_NAME = "ltr"
_initialized = False


def setup(level=None, logfile=None):
    """初始化日志（重复调用安全）。"""
    global _initialized
    logger = logging.getLogger(_LOGGER_NAME)
    if _initialized:
        return logger

    level_name = (level or config.LOG_LEVEL).upper()
    logger.setLevel(getattr(logging, level_name, logging.INFO))
    logger.propagate = False

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(message)s", datefmt="%H:%M:%S"
    )

    if config.LOG_TO_CONSOLE:
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        logger.addHandler(sh)

    try:
        config.ensure_dirs()
        if logfile is None:
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            logfile = os.path.join(config.LOG_DIR, "ltr_%s.log" % stamp)
        fh = logging.FileHandler(logfile, encoding="utf-8")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
        logger.info("日志文件: %s", logfile)
    except Exception as exc:  # 日志本身不应让测试中断
        logger.warning("无法创建日志文件: %s", exc)

    _initialized = True
    return logger


def get(name=None):
    """取 logger；name 会作为前缀方便定位模块。"""
    base = logging.getLogger(_LOGGER_NAME)
    if not base.handlers:
        setup()
    return base.getChild(name) if name else base


def step(msg, *args):
    """打印步骤标题，报告里更易读。"""
    get().info("▶ " + msg, *args)
