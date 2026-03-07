import time
from unittest.mock import patch

from modules.session import SessionManager, RecordingSession


def test_create_session():
    """セッションを作成し、各フィールドが正しく設定される。"""
    mgr = SessionManager()
    session = mgr.create(guild_id=1, channel_id=10, started_by=100)
    assert isinstance(session, RecordingSession)
    assert session.guild_id == 1
    assert session.channel_id == 10
    assert session.started_by == 100


def test_get_session_exists():
    """存在するセッションをguild_idで取得できる。"""
    mgr = SessionManager()
    mgr.create(guild_id=1, channel_id=10, started_by=100)
    session = mgr.get(1)
    assert session is not None
    assert session.guild_id == 1


def test_get_session_not_exists():
    """存在しないguild_idではNoneが返る。"""
    mgr = SessionManager()
    assert mgr.get(999) is None


def test_remove_session():
    """セッションを削除し、以降取得できなくなる。"""
    mgr = SessionManager()
    mgr.create(guild_id=1, channel_id=10, started_by=100)
    removed = mgr.remove(1)
    assert removed is not None
    assert mgr.get(1) is None


def test_remove_session_not_exists():
    """存在しないセッションの削除はNoneを返す。"""
    mgr = SessionManager()
    assert mgr.remove(999) is None


def test_exists():
    """セッションの存在をboolで確認できる。"""
    mgr = SessionManager()
    assert mgr.exists(1) is False
    mgr.create(guild_id=1, channel_id=10, started_by=100)
    assert mgr.exists(1) is True


def test_elapsed():
    """経過秒数が正しく計算される。"""
    session = RecordingSession(guild_id=1, channel_id=10, started_by=100, started_at=time.time() - 5)
    elapsed = session.elapsed()
    assert 4.5 <= elapsed <= 6.0


def test_elapsed_formatted():
    """経過時間が'分秒'形式でフォーマットされる。"""
    session = RecordingSession(guild_id=1, channel_id=10, started_by=100, started_at=time.time() - 125)
    formatted = session.elapsed_formatted()
    assert "2分" in formatted
    assert "秒" in formatted


def test_elapsed_formatted_zero():
    """開始直後の経過時間が'0分0秒'になる。"""
    session = RecordingSession(guild_id=1, channel_id=10, started_by=100, started_at=time.time())
    formatted = session.elapsed_formatted()
    assert formatted == "0分0秒"
