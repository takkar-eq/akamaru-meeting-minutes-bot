import io
import struct
import logging

import discord

logger = logging.getLogger("akamaru")

# PCMパラメータ（py-cordのデフォルト）
SAMPLE_RATE = 48000
CHANNELS = 2
SAMPLE_WIDTH = 2  # 16-bit


class MultiUserSink(discord.sinks.Sink):
    """ユーザーごとにPCMデータを蓄積するカスタムSink。

    親クラスのSink.writeをそのまま利用し、audio_data（AudioDataオブジェクト）から
    PCMデータを取得してWAV変換を行う。
    """

    def __init__(self):
        super().__init__()

    def format_audio(self, audio):
        """PCMデータはそのまま保持する（WAV変換はget_wavで行う）。"""
        pass

    def get_user_ids(self) -> list[int]:
        """録音されたユーザーIDのリストを返す。"""
        return list(self.audio_data.keys())

    def get_wav(self, user_id: int) -> bytes | None:
        """指定ユーザーのPCMデータをWAV形式に変換して返す。"""
        audio_data = self.audio_data.get(user_id)
        if audio_data is None:
            return None
        # AudioData.fileはBytesIOオブジェクト
        audio_data.file.seek(0)
        pcm_data = audio_data.file.read()
        if not pcm_data:
            return None
        return pcm_to_wav(pcm_data)


def pcm_to_wav(pcm_data: bytes) -> bytes:
    """PCMデータをWAV形式に変換する。"""
    data_size = len(pcm_data)
    wav_buffer = io.BytesIO()

    # WAVヘッダーの書き込み
    wav_buffer.write(b"RIFF")
    wav_buffer.write(struct.pack("<I", 36 + data_size))
    wav_buffer.write(b"WAVE")

    # fmtチャンク
    wav_buffer.write(b"fmt ")
    wav_buffer.write(struct.pack("<I", 16))  # チャンクサイズ
    wav_buffer.write(struct.pack("<H", 1))   # PCMフォーマット
    wav_buffer.write(struct.pack("<H", CHANNELS))
    wav_buffer.write(struct.pack("<I", SAMPLE_RATE))
    byte_rate = SAMPLE_RATE * CHANNELS * SAMPLE_WIDTH
    wav_buffer.write(struct.pack("<I", byte_rate))
    block_align = CHANNELS * SAMPLE_WIDTH
    wav_buffer.write(struct.pack("<H", block_align))
    wav_buffer.write(struct.pack("<H", SAMPLE_WIDTH * 8))

    # dataチャンク
    wav_buffer.write(b"data")
    wav_buffer.write(struct.pack("<I", data_size))
    wav_buffer.write(pcm_data)

    return wav_buffer.getvalue()
