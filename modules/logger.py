import logging
import os
from config import LOG_LEVEL


def setup_logger() -> logging.Logger:
    """コンソールとファイル出力のロガーを初期化して返す。"""
    logger = logging.getLogger("akamaru")
    logger.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))

    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )

    # コンソール出力
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)

    # ファイル出力
    log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
    os.makedirs(log_dir, exist_ok=True)
    file_handler = logging.FileHandler(
        os.path.join(log_dir, "akamaru.log"), encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
