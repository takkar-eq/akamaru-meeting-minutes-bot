import io
import logging
from dataclasses import dataclass

from faster_whisper import WhisperModel

from config import WHISPER_MODEL, WHISPER_LANGUAGE, WHISPER_DEVICE


@dataclass
class Segment:
    """文字起こしの1セグメントを表すデータクラス。"""
    speaker: str
    start: float
    end: float
    text: str

logger = logging.getLogger("akamaru")

_model: WhisperModel | None = None


def get_model() -> WhisperModel:
    """Whisperモデルを取得する（遅延初期化・シングルトン）。"""
    global _model
    if _model is None:
        if WHISPER_DEVICE == "cpu":
            device, compute_type = "cpu", "int8"
        else:
            # auto/cuda: GPU実行
            device, compute_type = "cuda", "float16"
        logger.info(f"Whisperモデルを読み込み中: {WHISPER_MODEL} (device={device}, compute_type={compute_type})")
        _model = WhisperModel(WHISPER_MODEL, device=device, compute_type=compute_type)
        logger.info("Whisperモデルの読み込み完了")
    return _model


def transcribe_wav(wav_data: bytes, speaker: str) -> list[Segment]:
    """WAVデータを文字起こしし、Segmentのリストを返す。"""
    model = get_model()
    audio_stream = io.BytesIO(wav_data)

    segments_raw, info = model.transcribe(
        audio_stream,
        language=WHISPER_LANGUAGE,
        vad_filter=True,
    )

    segments = []
    for seg in segments_raw:
        text = seg.text.strip()
        if text:
            segments.append(Segment(
                speaker=speaker,
                start=seg.start,
                end=seg.end,
                text=text,
            ))

    logger.info(f"文字起こし完了: {speaker} ({len(segments)}セグメント)")
    return segments
