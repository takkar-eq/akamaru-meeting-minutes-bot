import io
import struct
from unittest.mock import MagicMock

from modules.recorder import MultiUserSink, pcm_to_wav, SAMPLE_RATE, CHANNELS, SAMPLE_WIDTH


def _make_audio_data(data: bytes):
    """py-cordのAudioDataを模したモックを作成する。"""
    mock = MagicMock()
    mock.file = io.BytesIO(data)
    mock.write = lambda d: mock.file.write(d)
    return mock


def test_sink_inherits_from_discord_sink():
    """MultiUserSinkがdiscord.sinks.Sinkを継承している。"""
    import discord.sinks
    sink = MultiUserSink()
    assert isinstance(sink, discord.sinks.Sink)


def test_get_user_ids():
    """録音済みユーザーのIDリストを取得できる。"""
    sink = MultiUserSink()
    sink.audio_data[10] = _make_audio_data(b"\x00")
    sink.audio_data[20] = _make_audio_data(b"\x00")
    ids = sink.get_user_ids()
    assert set(ids) == {10, 20}


def test_get_user_ids_empty():
    """録音データがない場合は空リストが返る。"""
    sink = MultiUserSink()
    assert sink.get_user_ids() == []


def test_get_wav_valid():
    """PCMデータがWAV形式に変換される。"""
    sink = MultiUserSink()
    pcm_data = b"\x00" * 100
    sink.audio_data[1] = _make_audio_data(pcm_data)
    wav = sink.get_wav(1)
    assert wav is not None
    assert wav[:4] == b"RIFF"
    assert wav[8:12] == b"WAVE"


def test_get_wav_invalid_user():
    """存在しないユーザーIDではNoneが返る。"""
    sink = MultiUserSink()
    assert sink.get_wav(999) is None


def test_get_wav_empty_data():
    """空のPCMデータではNoneが返る。"""
    sink = MultiUserSink()
    sink.audio_data[1] = _make_audio_data(b"")
    assert sink.get_wav(1) is None


def test_pcm_to_wav_header():
    """WAVヘッダーのRIFF/fmt/dataチャンクが正しく構成される。"""
    pcm_data = b"\x00" * 48000
    wav = pcm_to_wav(pcm_data)

    # RIFFヘッダー
    assert wav[:4] == b"RIFF"
    file_size = struct.unpack("<I", wav[4:8])[0]
    assert file_size == 36 + len(pcm_data)
    assert wav[8:12] == b"WAVE"

    # fmtチャンク
    assert wav[12:16] == b"fmt "
    fmt_size = struct.unpack("<I", wav[16:20])[0]
    assert fmt_size == 16
    audio_format = struct.unpack("<H", wav[20:22])[0]
    assert audio_format == 1  # PCM
    channels = struct.unpack("<H", wav[22:24])[0]
    assert channels == CHANNELS
    sample_rate = struct.unpack("<I", wav[24:28])[0]
    assert sample_rate == SAMPLE_RATE

    # dataチャンク
    assert wav[36:40] == b"data"
    data_size = struct.unpack("<I", wav[40:44])[0]
    assert data_size == len(pcm_data)


def test_pcm_to_wav_empty():
    """空のPCMデータでもWAVヘッダーが正しく生成される。"""
    wav = pcm_to_wav(b"")
    assert wav[:4] == b"RIFF"
    data_size = struct.unpack("<I", wav[40:44])[0]
    assert data_size == 0
