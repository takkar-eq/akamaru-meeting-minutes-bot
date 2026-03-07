import asyncio
import logging

import discord
from discord.ext import commands

from modules.session import SessionManager, RecordingSession
from modules.recorder import MultiUserSink
from modules.transcriber import transcribe_wav
from modules.formatter import merge_segments, format_transcript, save_transcript

logger = logging.getLogger("akamaru")

session_manager = SessionManager()


async def _recording_finished_callback(sink, channel, *args):
    """録音停止時のコールバック（処理はstopコマンド側で行うため何もしない）。"""
    pass


class Rec(commands.Cog):
    """録音・文字起こしコマンドを提供するCog。"""

    def __init__(self, bot: discord.Bot):
        self.bot = bot

    rec = discord.SlashCommandGroup("rec", "録音コマンド")

    @rec.command(name="start", description="録音を開始する")
    async def start(self, ctx: discord.ApplicationContext):
        """VCに接続して録音を開始する。"""
        if not ctx.author.voice or not ctx.author.voice.channel:
            await ctx.respond("❌ ボイスチャンネルに参加してからコマンドを実行してください")
            return

        vc = ctx.author.voice.channel

        # 既にセッションが存在する場合
        session = session_manager.get(ctx.guild.id)
        if session is not None:
            elapsed = session.elapsed_formatted()
            await ctx.respond(f"❌ このサーバーでは既に録音中です（経過: {elapsed}）")
            return

        await ctx.defer()

        try:
            # 既存のVoiceClient接続があればそれを使う、なければ新規接続
            if ctx.guild.voice_client:
                voice_client = ctx.guild.voice_client
            else:
                voice_client = await vc.connect(timeout=30.0)
                logger.info(f"VCに接続しました: {vc.name} (guild={ctx.guild.name})")

            sink = MultiUserSink()
            voice_client.start_recording(
                sink,
                _recording_finished_callback,
                ctx.channel,
                sync_start=True,
            )

            session_manager.create(
                guild_id=ctx.guild.id,
                channel_id=vc.id,
                started_by=ctx.author.id,
            )

            logger.info(f"録音開始: {vc.name} (guild={ctx.guild.name})")
            await ctx.followup.send(f"🔴 録音を開始しました（VC: {vc.name}）")
        except Exception as e:
            logger.error(f"VC接続/録音開始失敗: {e}", exc_info=True)
            session_manager.remove(ctx.guild.id)
            await ctx.followup.send("❌ ボイスチャンネルへの接続に失敗しました")

    @rec.command(name="stop", description="録音を停止し、文字起こしを実行する")
    async def stop(self, ctx: discord.ApplicationContext):
        """録音を停止し、文字起こしを実行してファイルを送信する。"""
        session = session_manager.get(ctx.guild.id)
        if session is None:
            await ctx.respond("❌ 現在録音中ではありません")
            return

        if session.started_by != ctx.author.id:
            await ctx.respond("❌ 録音を停止できるのは開始した人のみです")
            return

        voice_client = ctx.guild.voice_client
        if not voice_client or not voice_client.recording:
            session_manager.remove(ctx.guild.id)
            await ctx.respond("❌ 現在録音中ではありません")
            return

        await ctx.defer()

        try:
            # Sinkへの参照を保持してから録音停止
            sink = voice_client.sink
            elapsed_str = session.elapsed_formatted()
            voice_client.stop_recording()
            logger.info(f"録音停止 (guild={ctx.guild.name})")

            await ctx.followup.send("⏳ 録音を停止しました。文字起こし中...")

            # 文字起こし処理
            all_segments = []
            user_ids = sink.get_user_ids()

            for user_id in user_ids:
                wav_data = sink.get_wav(user_id)
                if wav_data is None:
                    continue

                # ユーザー名の解決
                member = ctx.guild.get_member(user_id)
                speaker = member.display_name if member else f"User_{user_id}"

                # 文字起こし（ブロッキング処理をスレッドで実行）
                segments = await asyncio.to_thread(transcribe_wav, wav_data, speaker)
                all_segments.extend(segments)

            if not all_segments:
                await ctx.followup.send("❌ 文字起こし結果がありませんでした")
                await self._cleanup(ctx.guild, session)
                return

            # セグメントをマージしてフォーマット
            merged = merge_segments(all_segments)
            transcript_text = format_transcript(merged)

            # ファイル保存
            filepath = save_transcript(transcript_text)

            # Discord添付ファイル送信
            file = discord.File(filepath)
            await ctx.followup.send(
                f"✅ 文字起こしが完了しました（参加者: {len(user_ids)}人｜録音時間: {elapsed_str}）",
                file=file,
            )

            await self._cleanup(ctx.guild, session)

        except Exception as e:
            logger.error(f"文字起こし失敗: {e}", exc_info=True)
            await ctx.followup.send("❌ 文字起こし中にエラーが発生しました")
            await self._cleanup(ctx.guild, session)

    @rec.command(name="cancel", description="録音を中断し、データを破棄する")
    async def cancel(self, ctx: discord.ApplicationContext):
        """録音を中断し、データを破棄する。"""
        session = session_manager.get(ctx.guild.id)
        if session is None:
            await ctx.respond("❌ 現在録音中ではありません")
            return

        if session.started_by != ctx.author.id:
            await ctx.respond("❌ 録音をキャンセルできるのは開始した人のみです")
            return

        voice_client = ctx.guild.voice_client
        if voice_client and voice_client.recording:
            sink = voice_client.sink
            voice_client.stop_recording()
            sink.cleanup()
            logger.info(f"録音キャンセル (guild={ctx.guild.name})")

        await self._cleanup(ctx.guild, session)
        await ctx.respond("🗑️ 録音をキャンセルしました（データは破棄されました）")

    async def _cleanup(self, guild: discord.Guild, session: RecordingSession):
        """セッション終了処理: VC切断・セッション削除。"""
        session_manager.remove(guild.id)
        if guild.voice_client:
            await guild.voice_client.disconnect()
            logger.info(f"VCから切断しました (guild={guild.name})")


def setup(bot: discord.Bot):
    """py-cordのCog自動読み込み用エントリポイント。"""
    bot.add_cog(Rec(bot))
