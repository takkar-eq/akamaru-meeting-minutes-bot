import logging
import os
import tempfile
from unittest.mock import patch

from modules.logger import setup_logger


def test_logger_name():
    """ロガー名が'akamaru'である。"""
    logger = setup_logger()
    assert logger.name == "akamaru"


def test_logger_has_console_handler():
    """コンソール用のStreamHandlerが登録される。"""
    logger = setup_logger()
    stream_handlers = [h for h in logger.handlers if isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler)]
    assert len(stream_handlers) >= 1


def test_logger_has_file_handler():
    """ファイル出力用のFileHandlerが登録される。"""
    logger = setup_logger()
    file_handlers = [h for h in logger.handlers if isinstance(h, logging.FileHandler)]
    assert len(file_handlers) >= 1


def test_log_directory_created():
    """setup_logger呼び出し時にlogsディレクトリが作成される。"""
    log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
    # setup_loggerを呼ぶとlogsディレクトリが作成される
    setup_logger()
    assert os.path.isdir(log_dir)
