import time
from dataclasses import dataclass, field


@dataclass
class RecordingSession:
    """1つの録音セッションを表すデータクラス。"""
    guild_id: int
    channel_id: int
    started_by: int
    started_at: float = field(default_factory=time.time)

    def elapsed(self) -> float:
        """経過秒数を返す。"""
        return time.time() - self.started_at

    def elapsed_formatted(self) -> str:
        """経過時間を '分秒' 形式で返す。"""
        elapsed = int(self.elapsed())
        minutes = elapsed // 60
        seconds = elapsed % 60
        return f"{minutes}分{seconds}秒"


class SessionManager:
    """サーバーごとの録音セッションを管理する。"""

    def __init__(self):
        self._sessions: dict[int, RecordingSession] = {}

    def create(self, guild_id: int, channel_id: int, started_by: int) -> RecordingSession:
        """新しい録音セッションを作成する。"""
        session = RecordingSession(
            guild_id=guild_id,
            channel_id=channel_id,
            started_by=started_by,
        )
        self._sessions[guild_id] = session
        return session

    def get(self, guild_id: int) -> RecordingSession | None:
        """指定サーバーのセッションを取得する。"""
        return self._sessions.get(guild_id)

    def remove(self, guild_id: int) -> RecordingSession | None:
        """指定サーバーのセッションを削除する。"""
        return self._sessions.pop(guild_id, None)

    def exists(self, guild_id: int) -> bool:
        """指定サーバーでセッションが存在するか確認する。"""
        return guild_id in self._sessions
