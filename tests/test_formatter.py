import os
import tempfile
from datetime import datetime
from unittest.mock import patch

from modules.transcriber import Segment
from modules.formatter import format_timestamp, merge_segments, format_transcript, save_transcript


def test_format_timestamp():
    """秒数が[MM:SS]形式に変換される。"""
    assert format_timestamp(0.0) == "[00:00]"
    assert format_timestamp(65.0) == "[01:05]"
    assert format_timestamp(3599.0) == "[59:59]"


def test_format_timestamp_fractional():
    """小数秒は切り捨てて変換される。"""
    assert format_timestamp(1.7) == "[00:01]"


def test_merge_segments_sorted():
    """複数話者のセグメントが開始時刻順にソートされる。"""
    segs = [
        Segment(speaker="B", start=2.0, end=3.0, text="b"),
        Segment(speaker="A", start=0.0, end=1.0, text="a"),
        Segment(speaker="C", start=1.0, end=2.0, text="c"),
    ]
    merged = merge_segments(segs)
    assert [s.speaker for s in merged] == ["A", "C", "B"]


def test_merge_segments_empty():
    """空リストをマージしても空リストが返る。"""
    assert merge_segments([]) == []


def test_format_transcript():
    """セグメントが'[MM:SS] 話者: テキスト'形式に変換される。"""
    segs = [
        Segment(speaker="Alice", start=0.0, end=1.0, text="こんにちは"),
        Segment(speaker="Bob", start=1.0, end=2.0, text="おはよう"),
    ]
    result = format_transcript(segs)
    assert "[00:00] Alice: こんにちは" in result
    assert "[00:01] Bob: おはよう" in result


def test_format_transcript_empty():
    """空リストからは空文字列が返る。"""
    assert format_transcript([]) == ""


def test_save_transcript():
    """指定タイムスタンプでファイルが保存される。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        with patch("modules.formatter.TRANSCRIPTS_DIR", tmpdir):
            ts = datetime(2026, 3, 7, 14, 30)
            filepath = save_transcript("テスト内容", timestamp=ts)
            assert os.path.exists(filepath)
            assert "議事録_2026-03-07_1430.txt" in filepath
            with open(filepath, encoding="utf-8") as f:
                assert f.read() == "テスト内容"


def test_save_transcript_default_timestamp():
    """タイムスタンプ省略時は現在時刻が使われる。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        with patch("modules.formatter.TRANSCRIPTS_DIR", tmpdir):
            filepath = save_transcript("テスト")
            assert os.path.exists(filepath)
            assert "議事録_" in os.path.basename(filepath)


def test_save_transcript_creates_directory():
    """保存先ディレクトリが存在しない場合は自動作成される。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        new_dir = os.path.join(tmpdir, "subdir")
        with patch("modules.formatter.TRANSCRIPTS_DIR", new_dir):
            filepath = save_transcript("テスト")
            assert os.path.isdir(new_dir)
            assert os.path.exists(filepath)
