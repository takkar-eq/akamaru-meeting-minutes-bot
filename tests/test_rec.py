import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from modules.cogs.rec import Rec, session_manager


@pytest.fixture(autouse=True)
def clean_sessions():
    """各テスト前にセッションをクリアする。"""
    session_manager._sessions.clear()
    yield
    session_manager._sessions.clear()


def make_ctx(guild_id=1, author_id=100, in_vc=True, has_voice_client=False, is_recording=False):
    """テスト用のApplicationContextモックを作成する。"""
    ctx = AsyncMock()
    ctx.author = MagicMock()
    ctx.author.id = author_id
    ctx.guild = MagicMock()
    ctx.guild.id = guild_id
    ctx.guild.name = "TestGuild"

    if in_vc:
        ctx.author.voice = MagicMock()
        ctx.author.voice.channel = MagicMock()
        ctx.author.voice.channel.name = "TestVC"
        ctx.author.voice.channel.id = 10
        ctx.author.voice.channel.connect = AsyncMock()
    else:
        ctx.author.voice = None

    if has_voice_client:
        vc_mock = MagicMock()
        vc_mock.recording = is_recording
        vc_mock.disconnect = AsyncMock()
        vc_mock.stop_recording = MagicMock()
        vc_mock.start_recording = MagicMock()
        vc_mock.sink = MagicMock()
        ctx.guild.voice_client = vc_mock
    else:
        ctx.guild.voice_client = None

    ctx.channel = MagicMock()
    ctx.respond = AsyncMock()
    ctx.defer = AsyncMock()
    ctx.followup = AsyncMock()

    return ctx


@pytest.fixture
def cog():
    """テスト用のRecCogインスタンスを作成する。"""
    bot = MagicMock()
    return Rec(bot)


async def call_start(cog, ctx):
    """startコマンドのコールバックを直接呼び出す。"""
    await Rec.start.callback(cog, ctx)

async def call_stop(cog, ctx):
    """stopコマンドのコールバックを直接呼び出す。"""
    await Rec.stop.callback(cog, ctx)

async def call_cancel(cog, ctx):
    """cancelコマンドのコールバックを直接呼び出す。"""
    await Rec.cancel.callback(cog, ctx)


@pytest.mark.asyncio
async def test_start_not_in_vc(cog):
    """VC未参加でstartするとエラーメッセージが返る。"""
    ctx = make_ctx(in_vc=False)
    await call_start(cog, ctx)
    ctx.respond.assert_called_once()
    assert "ボイスチャンネルに参加" in ctx.respond.call_args[0][0]


@pytest.mark.asyncio
async def test_start_already_recording(cog):
    """既に録音中のサーバーでstartするとエラーメッセージが返る。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=100)
    ctx = make_ctx(has_voice_client=True, is_recording=True)
    await call_start(cog, ctx)
    ctx.respond.assert_called_once()
    assert "既に録音中" in ctx.respond.call_args[0][0]


@pytest.mark.asyncio
async def test_start_success_new_connection(cog):
    """新規VC接続で録音が開始される。"""
    ctx = make_ctx()
    vc_mock = MagicMock()
    vc_mock.start_recording = MagicMock()
    ctx.author.voice.channel.connect = AsyncMock(return_value=vc_mock)

    await call_start(cog, ctx)
    ctx.defer.assert_called_once()
    ctx.followup.send.assert_called_once()
    assert "録音を開始しました" in ctx.followup.send.call_args[0][0]
    assert session_manager.exists(1)


@pytest.mark.asyncio
async def test_start_success_existing_connection(cog):
    """既存のVC接続を使って録音が開始される。"""
    ctx = make_ctx(has_voice_client=True)
    await call_start(cog, ctx)
    ctx.defer.assert_called_once()
    assert "録音を開始しました" in ctx.followup.send.call_args[0][0]


@pytest.mark.asyncio
async def test_start_connection_failure(cog):
    """VC接続失敗時にエラーメッセージが返り、セッションが残らない。"""
    ctx = make_ctx()
    ctx.author.voice.channel.connect = AsyncMock(side_effect=Exception("Connection failed"))

    await call_start(cog, ctx)
    ctx.followup.send.assert_called_once()
    assert "接続に失敗" in ctx.followup.send.call_args[0][0]
    assert not session_manager.exists(1)


@pytest.mark.asyncio
async def test_stop_no_session(cog):
    """セッションが存在しない状態でstopするとエラーメッセージが返る。"""
    ctx = make_ctx()
    await call_stop(cog, ctx)
    ctx.respond.assert_called_once()
    assert "録音中ではありません" in ctx.respond.call_args[0][0]


@pytest.mark.asyncio
async def test_stop_wrong_user(cog):
    """録音開始者以外がstopするとエラーメッセージが返る。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=200)
    ctx = make_ctx(author_id=100)
    await call_stop(cog, ctx)
    ctx.respond.assert_called_once()
    assert "開始した人のみ" in ctx.respond.call_args[0][0]


@pytest.mark.asyncio
async def test_stop_no_voice_client(cog):
    """VoiceClientがない状態でstopするとセッションが削除される。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=100)
    ctx = make_ctx(has_voice_client=False)
    await call_stop(cog, ctx)
    ctx.respond.assert_called_once()
    assert "録音中ではありません" in ctx.respond.call_args[0][0]
    assert not session_manager.exists(1)


@pytest.mark.asyncio
async def test_stop_not_recording(cog):
    """VoiceClientが録音中でない場合にstopするとエラーメッセージが返る。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=100)
    ctx = make_ctx(has_voice_client=True, is_recording=False)
    await call_stop(cog, ctx)
    ctx.respond.assert_called_once()
    assert "録音中ではありません" in ctx.respond.call_args[0][0]


def _make_fake_to_thread(return_value=None, side_effect=None):
    """asyncio.to_threadの代替を作成する。"""
    async def fake_to_thread(func, *args, **kwargs):
        if side_effect is not None:
            raise side_effect
        return return_value
    return fake_to_thread


@pytest.mark.asyncio
async def test_stop_success(cog):
    """録音停止→文字起こし→ファイル送信が正常に完了する。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=100)
    ctx = make_ctx(has_voice_client=True, is_recording=True)

    sink_mock = MagicMock()
    sink_mock.get_user_ids.return_value = [100]
    sink_mock.get_wav.return_value = b"\x00" * 100
    ctx.guild.voice_client.sink = sink_mock

    member_mock = MagicMock()
    member_mock.display_name = "TestUser"
    ctx.guild.get_member.return_value = member_mock

    from modules.transcriber import Segment
    fake_segments = [Segment(speaker="TestUser", start=0.0, end=1.0, text="テスト")]

    with patch("asyncio.to_thread", new=_make_fake_to_thread(return_value=fake_segments)), \
         patch("modules.cogs.rec.save_transcript", return_value="/tmp/test.txt"):
        await call_stop(cog, ctx)

    ctx.defer.assert_called_once()
    assert ctx.followup.send.call_count == 2


@pytest.mark.asyncio
async def test_stop_no_segments(cog):
    """文字起こし結果が空の場合にエラーメッセージが返る。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=100)
    ctx = make_ctx(has_voice_client=True, is_recording=True)

    sink_mock = MagicMock()
    sink_mock.get_user_ids.return_value = [100]
    sink_mock.get_wav.return_value = b"\x00" * 100
    ctx.guild.voice_client.sink = sink_mock

    member_mock = MagicMock()
    member_mock.display_name = "TestUser"
    ctx.guild.get_member.return_value = member_mock

    with patch("asyncio.to_thread", new=_make_fake_to_thread(return_value=[])):
        await call_stop(cog, ctx)

    calls = ctx.followup.send.call_args_list
    assert any("文字起こし結果がありませんでした" in str(c) for c in calls)


@pytest.mark.asyncio
async def test_stop_transcription_error(cog):
    """文字起こし中に例外が発生するとエラーメッセージが返る。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=100)
    ctx = make_ctx(has_voice_client=True, is_recording=True)

    sink_mock = MagicMock()
    sink_mock.get_user_ids.return_value = [100]
    sink_mock.get_wav.return_value = b"\x00" * 100
    ctx.guild.voice_client.sink = sink_mock

    member_mock = MagicMock()
    member_mock.display_name = "TestUser"
    ctx.guild.get_member.return_value = member_mock

    with patch("asyncio.to_thread", new=_make_fake_to_thread(side_effect=Exception("Whisper error"))):
        await call_stop(cog, ctx)

    calls = ctx.followup.send.call_args_list
    assert any("エラーが発生しました" in str(c) for c in calls)


@pytest.mark.asyncio
async def test_cancel_no_session(cog):
    """セッションが存在しない状態でcancelするとエラーメッセージが返る。"""
    ctx = make_ctx()
    await call_cancel(cog, ctx)
    ctx.respond.assert_called_once()
    assert "録音中ではありません" in ctx.respond.call_args[0][0]


@pytest.mark.asyncio
async def test_cancel_wrong_user(cog):
    """録音開始者以外がcancelするとエラーメッセージが返る。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=200)
    ctx = make_ctx(author_id=100)
    await call_cancel(cog, ctx)
    ctx.respond.assert_called_once()
    assert "開始した人のみ" in ctx.respond.call_args[0][0]


@pytest.mark.asyncio
async def test_cancel_success(cog):
    """録音キャンセルが正常に完了し、データが破棄される。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=100)
    ctx = make_ctx(has_voice_client=True, is_recording=True)

    sink_mock = MagicMock()
    ctx.guild.voice_client.sink = sink_mock

    await call_cancel(cog, ctx)

    ctx.guild.voice_client.stop_recording.assert_called_once()
    sink_mock.cleanup.assert_called_once()
    ctx.respond.assert_called_once()
    assert "キャンセルしました" in ctx.respond.call_args[0][0]
    assert not session_manager.exists(1)


@pytest.mark.asyncio
async def test_cancel_no_voice_client(cog):
    """VoiceClientがない状態でもcancelが正常に完了する。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=100)
    ctx = make_ctx(has_voice_client=False)

    await call_cancel(cog, ctx)

    ctx.respond.assert_called_once()
    assert "キャンセルしました" in ctx.respond.call_args[0][0]
    assert not session_manager.exists(1)


@pytest.mark.asyncio
async def test_cleanup(cog):
    """_cleanupでセッション削除とVC切断が行われる。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=100)
    session = session_manager.get(1)

    guild = MagicMock()
    guild.id = 1
    guild.name = "TestGuild"
    guild.voice_client = MagicMock()
    guild.voice_client.disconnect = AsyncMock()

    await cog._cleanup(guild, session)

    assert not session_manager.exists(1)
    guild.voice_client.disconnect.assert_called_once()


@pytest.mark.asyncio
async def test_cleanup_no_voice_client(cog):
    """VoiceClientがなくても_cleanupが正常に完了する。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=100)
    session = session_manager.get(1)

    guild = MagicMock()
    guild.id = 1
    guild.name = "TestGuild"
    guild.voice_client = None

    await cog._cleanup(guild, session)

    assert not session_manager.exists(1)


@pytest.mark.asyncio
async def test_stop_wav_none_skipped(cog):
    """get_wavがNoneを返すユーザーはスキップされる。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=100)
    ctx = make_ctx(has_voice_client=True, is_recording=True)

    sink_mock = MagicMock()
    sink_mock.get_user_ids.return_value = [100, 200]
    sink_mock.get_wav.side_effect = [None, b"\x00" * 100]
    ctx.guild.voice_client.sink = sink_mock

    member_mock = MagicMock()
    member_mock.display_name = "TestUser"
    ctx.guild.get_member.return_value = member_mock

    from modules.transcriber import Segment
    fake_segments = [Segment(speaker="TestUser", start=0.0, end=1.0, text="テスト")]

    with patch("asyncio.to_thread", new=_make_fake_to_thread(return_value=fake_segments)), \
         patch("modules.cogs.rec.save_transcript", return_value="/tmp/test.txt"):
        await call_stop(cog, ctx)

    assert ctx.followup.send.call_count == 2


@pytest.mark.asyncio
async def test_stop_unknown_member(cog):
    """メンバーが見つからない場合はUser_{id}がスピーカー名になる。"""
    session_manager.create(guild_id=1, channel_id=10, started_by=100)
    ctx = make_ctx(has_voice_client=True, is_recording=True)

    sink_mock = MagicMock()
    sink_mock.get_user_ids.return_value = [100]
    sink_mock.get_wav.return_value = b"\x00" * 100
    ctx.guild.voice_client.sink = sink_mock
    ctx.guild.get_member.return_value = None

    from modules.transcriber import Segment
    fake_segments = [Segment(speaker="User_100", start=0.0, end=1.0, text="テスト")]

    captured_args = {}

    async def capturing_to_thread(func, *args, **kwargs):
        captured_args["func_name"] = func.__name__ if hasattr(func, "__name__") else str(func)
        captured_args["args"] = args
        return fake_segments

    with patch("asyncio.to_thread", new=capturing_to_thread), \
         patch("modules.cogs.rec.save_transcript", return_value="/tmp/test.txt"):
        await call_stop(cog, ctx)

    assert captured_args["args"][1] == "User_100"
