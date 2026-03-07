"""akamaru - Discord AI議事録Bot のエントリポイント。

CUDAライブラリはfaster-whisperの初回推論より前にロードする必要があるため、
Bot起動前に _load_cuda_libraries() を実行する。
"""

import ctypes
import os

import discord

from config import DISCORD_TOKEN, VERSION
from modules.logger import setup_logger

logger = setup_logger()


def _load_cuda_libraries():
    """pip installされたNVIDIA CUDAライブラリを事前ロードする。

    faster-whisperが依存するcuBLAS/cuDNNを、
    Pythonパッケージのインストールパスから直接ロードする。
    """
    _load_cublas()
    _load_cudnn()


def _load_cublas():
    """nvidia-cublas-cu12パッケージからcuBLASライブラリをロードする。"""
    try:
        import nvidia.cublas.lib
    except ImportError:
        return
    lib_dir = nvidia.cublas.lib.__path__[0]
    for name in ["libcublas.so.12", "libcublasLt.so.12"]:
        path = os.path.join(lib_dir, name)
        if os.path.exists(path):
            ctypes.cdll.LoadLibrary(path)


def _load_cudnn():
    """nvidia-cudnn-cu12パッケージからcuDNNライブラリをロードする。"""
    try:
        import nvidia.cudnn.lib
    except ImportError:
        return
    lib_dir = nvidia.cudnn.lib.__path__[0]
    for name in sorted(os.listdir(lib_dir)):
        if name.startswith("libcudnn") and name.endswith(".so.9"):
            try:
                ctypes.cdll.LoadLibrary(os.path.join(lib_dir, name))
            except OSError:
                pass


def create_bot() -> discord.Bot:
    """Botインスタンスを生成し、拡張機能を読み込む。"""
    bot = discord.Bot(intents=discord.Intents.default())

    @bot.event
    async def on_ready():
        logger.info(f"v{VERSION} Botが起動しました: {bot.user} (ID: {bot.user.id})")

    bot.load_extension("modules.cogs.rec")
    return bot


def main():
    """Botを起動する。"""
    if not DISCORD_TOKEN:
        logger.error("DISCORD_TOKENが設定されていません。.envファイルを確認してください。")
        raise SystemExit(1)

    _load_cuda_libraries()
    bot = create_bot()
    bot.run(DISCORD_TOKEN)


if __name__ == "__main__":
    main()
