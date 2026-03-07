import os
import logging
from datetime import datetime

from modules.transcriber import Segment

logger = logging.getLogger("akamaru")

TRANSCRIPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "transcripts")


def format_timestamp(seconds: float) -> str:
    """秒数を [MM:SS] 形式に変換する。"""
    m = int(seconds) // 60
    s = int(seconds) % 60
    return f"[{m:02d}:{s:02d}]"


def merge_segments(all_segments: list[Segment]) -> list[Segment]:
    """全ユーザーのセグメントを時系列でマージする。"""
    return sorted(all_segments, key=lambda seg: seg.start)


def format_transcript(segments: list[Segment]) -> str:
    """セグメントリストを議事録テキストに変換する。"""
    lines = []
    for seg in segments:
        ts = format_timestamp(seg.start)
        lines.append(f"{ts} {seg.speaker}: {seg.text}")
    return "\n".join(lines)


def save_transcript(text: str, timestamp: datetime | None = None) -> str:
    """議事録テキストをファイルに保存し、ファイルパスを返す。"""
    os.makedirs(TRANSCRIPTS_DIR, exist_ok=True)
    if timestamp is None:
        timestamp = datetime.now()
    filename = f"議事録_{timestamp.strftime('%Y-%m-%d_%H%M')}.txt"
    filepath = os.path.join(TRANSCRIPTS_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(text)
    logger.info(f"議事録保存: {filepath}")
    return filepath
