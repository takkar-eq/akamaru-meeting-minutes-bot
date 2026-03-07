# シーケンス図 - akamaru

## 1. 録音開始フロー

```mermaid
sequenceDiagram
    actor User as ユーザー
    participant TC as テキストチャンネル
    participant CMD as コマンド処理
    participant SES as セッション管理
    participant REC as 録音モジュール
    participant VC as ボイスチャンネル

    User->>TC: /rec start
    TC->>CMD: コマンド受信

    alt ユーザーがVCに未参加
        CMD-->>TC: エラー: VCに参加してください
    else 既に録音中
        CMD-->>TC: エラー: 既に録音中です
    else 正常系
        CMD-->>TC: defer()（考え中...表示）
        CMD->>REC: VC接続要求
        REC->>VC: VoiceClient接続（timeout=30s）
        REC-->>CMD: 接続完了
        CMD->>REC: start_recording(カスタムSink)
        CMD->>SES: セッション作成(サーバーID)
        CMD-->>TC: followup: 録音を開始しました
    end
```

## 2. 録音停止 → 文字起こし → 出力フロー

```mermaid
sequenceDiagram
    actor User as ユーザー
    participant TC as テキストチャンネル
    participant CMD as コマンド処理
    participant SES as セッション管理
    participant REC as 録音モジュール
    participant SINK as カスタムSink
    participant STT as 文字起こしエンジン
    participant FMT as フォーマッタ
    participant FS as ファイルシステム

    User->>TC: /rec stop
    TC->>CMD: コマンド受信

    alt 録音中でない
        CMD-->>TC: エラー: 録音中ではありません
    else 開始者以外が実行
        CMD-->>TC: エラー: 録音を停止できるのは開始した人のみです
    else 正常系
        CMD-->>TC: ⏳ 文字起こし中...
        CMD->>REC: stop_recording()
        Note over REC,SINK: stop_recording完了後、_recording_finishedコールバック発火

        REC->>SINK: ユーザー別PCMデータ取得
        REC->>REC: PCM → WAV変換(ユーザー別)

        loop ユーザーごとに
            REC->>STT: WAVデータ（asyncio.to_thread）
            STT->>STT: faster-whisper実行
            STT-->>REC: 文字起こし結果(タイムスタンプ付き)
        end

        REC->>FMT: 全ユーザーの文字起こし結果
        FMT->>FMT: 時系列でマージ・整形
        FMT->>FS: transcripts/に保存
        FMT-->>REC: ファイルパス

        REC-->>TC: 完了メッセージ + 議事録ファイル添付

        REC->>SES: セッション終了
        REC->>REC: VC切断
        REC->>SINK: cleanup()
    end
```

## 3. 録音キャンセルフロー

```mermaid
sequenceDiagram
    actor User as ユーザー
    participant TC as テキストチャンネル
    participant CMD as コマンド処理
    participant SES as セッション管理
    participant REC as 録音モジュール

    User->>TC: /rec cancel
    TC->>CMD: コマンド受信

    alt 録音中でない
        CMD-->>TC: エラー: 録音中ではありません
    else 正常系
        CMD->>REC: 録音停止(データ破棄)
        REC->>REC: 音声データ破棄
        CMD->>SES: セッション終了
        CMD->>REC: VC切断
        CMD-->>TC: 録音をキャンセルしました
    end
```

