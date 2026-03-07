from unittest.mock import patch, MagicMock

import modules.transcriber
from modules.transcriber import Segment


def test_segment_creation():
    """Segmentの各フィールドが正しく設定される。"""
    seg = Segment(speaker="Alice", start=0.0, end=1.5, text="こんにちは")
    assert seg.speaker == "Alice"
    assert seg.start == 0.0
    assert seg.end == 1.5
    assert seg.text == "こんにちは"


def test_segment_equality():
    """同じ値を持つSegment同士が等価になる。"""
    seg1 = Segment(speaker="Alice", start=0.0, end=1.5, text="こんにちは")
    seg2 = Segment(speaker="Alice", start=0.0, end=1.5, text="こんにちは")
    assert seg1 == seg2


class FakeSegment:
    """Whisperのセグメントを模したテスト用クラス。"""
    def __init__(self, start, end, text):
        self.start = start
        self.end = end
        self.text = text


def test_transcribe_wav_returns_segments():
    """WAVデータからSegmentのリストが返る。"""
    mock_model = MagicMock()
    fake_segments = [
        FakeSegment(0.0, 1.5, "こんにちは"),
        FakeSegment(1.5, 3.0, "今日は"),
    ]
    mock_model.transcribe.return_value = (iter(fake_segments), MagicMock())

    modules.transcriber._model = mock_model

    result = modules.transcriber.transcribe_wav(b"\x00" * 100, "Alice")
    assert len(result) == 2
    assert result[0].speaker == "Alice"
    assert result[0].text == "こんにちは"
    assert result[1].text == "今日は"

    modules.transcriber._model = None


def test_transcribe_wav_filters_empty_text():
    """空白のみのセグメントはフィルタされる。"""
    mock_model = MagicMock()
    fake_segments = [
        FakeSegment(0.0, 1.0, "  "),
        FakeSegment(1.0, 2.0, "有効なテキスト"),
        FakeSegment(2.0, 3.0, ""),
    ]
    mock_model.transcribe.return_value = (iter(fake_segments), MagicMock())

    modules.transcriber._model = mock_model

    result = modules.transcriber.transcribe_wav(b"\x00" * 100, "Bob")
    assert len(result) == 1
    assert result[0].text == "有効なテキスト"

    modules.transcriber._model = None


def test_get_model_singleton():
    """get_modelは同一インスタンスを返す（シングルトン）。"""
    with patch("modules.transcriber.WhisperModel") as MockWhisper:
        mock_instance = MagicMock()
        MockWhisper.return_value = mock_instance
        modules.transcriber._model = None

        model1 = modules.transcriber.get_model()
        model2 = modules.transcriber.get_model()

        assert model1 is model2
        MockWhisper.assert_called_once()

        modules.transcriber._model = None


def test_get_model_cuda_device():
    """WHISPER_DEVICE=cudaでCUDA float16が使われる。"""
    with patch("modules.transcriber.WHISPER_DEVICE", "cuda"), \
         patch("modules.transcriber.WhisperModel") as MockWhisper:
        mock_instance = MagicMock()
        MockWhisper.return_value = mock_instance
        modules.transcriber._model = None

        modules.transcriber.get_model()
        MockWhisper.assert_called_once_with("large-v3", device="cuda", compute_type="float16")

        modules.transcriber._model = None


def test_get_model_cpu_device():
    """WHISPER_DEVICE=cpuでCPU int8が使われる。"""
    with patch("modules.transcriber.WHISPER_DEVICE", "cpu"), \
         patch("modules.transcriber.WhisperModel") as MockWhisper:
        mock_instance = MagicMock()
        MockWhisper.return_value = mock_instance
        modules.transcriber._model = None

        modules.transcriber.get_model()
        MockWhisper.assert_called_once_with("large-v3", device="cpu", compute_type="int8")

        modules.transcriber._model = None


def test_get_model_auto_uses_cuda():
    """WHISPER_DEVICE=autoでCUDAが選択される。"""
    with patch("modules.transcriber.WHISPER_DEVICE", "auto"), \
         patch("modules.transcriber.WhisperModel") as MockWhisper:
        mock_instance = MagicMock()
        MockWhisper.return_value = mock_instance
        modules.transcriber._model = None

        modules.transcriber.get_model()
        MockWhisper.assert_called_once_with("large-v3", device="cuda", compute_type="float16")

        modules.transcriber._model = None
