import importlib
import os
from unittest.mock import patch


def test_default_values():
    """環境変数未設定時にデフォルト値が使われる。"""
    env = {"DISCORD_TOKEN": ""}  # load_dotenvの影響を排除
    with patch.dict(os.environ, env, clear=True), \
         patch("dotenv.load_dotenv"):
        import config
        importlib.reload(config)
        assert config.LOG_LEVEL == "INFO"
        assert config.WHISPER_MODEL == "large-v3"
        assert config.WHISPER_LANGUAGE == "ja"
        assert config.WHISPER_DEVICE == "auto"


def test_env_override():
    """環境変数でデフォルト値を上書きできる。"""
    env = {
        "DISCORD_TOKEN": "test_token",
        "LOG_LEVEL": "DEBUG",
        "WHISPER_MODEL": "small",
        "WHISPER_LANGUAGE": "en",
        "WHISPER_DEVICE": "cuda",
    }
    with patch.dict(os.environ, env, clear=True), \
         patch("dotenv.load_dotenv"):
        import config
        importlib.reload(config)
        assert config.DISCORD_TOKEN == "test_token"
        assert config.LOG_LEVEL == "DEBUG"
        assert config.WHISPER_MODEL == "small"
        assert config.WHISPER_LANGUAGE == "en"
        assert config.WHISPER_DEVICE == "cuda"
