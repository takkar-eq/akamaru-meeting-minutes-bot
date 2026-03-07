# アーキテクチャ図 - akamaru

## 1. コンポーネント構成図

```mermaid
graph TB
    subgraph Discord["Discord"]
        User["ユーザー"]
        VC["ボイスチャンネル"]
        TC["テキストチャンネル"]
    end

    subgraph Bot["Bot Core"]
        MAIN["エントリポイント<br>main.py"]
        CMD["コマンド処理<br>rec.py"]
        SESSION["セッション管理<br>session.py"]
    end

    subgraph Voice["音声処理"]
        REC["録音モジュール<br>recorder.py"]
        SINK["カスタムSink<br>話者分離録音"]
    end

    subgraph Transcription["文字起こし"]
        STT["文字起こしエンジン<br>transcriber.py"]
        FW["faster-whisper<br>large-v3"]
        MODEL["Segment<br>transcriber.py"]
    end

    subgraph Output["出力"]
        FORMATTER["フォーマッタ<br>formatter.py"]
        FILE_OUT["議事録テキスト出力<br>Discord添付 + ローカル保存"]
    end

    subgraph Infra["インフラ"]
        CONFIG["設定管理<br>config.py"]
        LOGGER["ログ<br>logger.py"]
        ENV[".env"]
    end

    User -->|"/rec コマンド"| CMD
    CMD --> SESSION
    SESSION -->|"開始/停止"| REC
    REC -->|"VoiceClient"| VC
    REC --> SINK
    SINK -->|"ユーザー別PCM"| STT
    STT --> FW
    STT -->|"Segment"| MODEL
    STT -->|"文字起こし結果"| FORMATTER
    FORMATTER --> FILE_OUT
    FILE_OUT -->|"ファイル添付"| TC
    CONFIG --> ENV
    LOGGER -.->|"全コンポーネントが使用"| Bot
    CONFIG -.-> Bot
```

## 2. コンポーネント責務

| コンポーネント | ファイル | 責務 |
|---|---|---|
| **エントリポイント** | `main.py` | Bot起動、Cogの読み込み、CUDAライブラリロード |
| **コマンド処理** | `modules/cogs/rec.py` | スラッシュコマンドの定義・ハンドリング |
| **セッション管理** | `modules/session.py` | サーバーごとの録音セッション状態を管理 |
| **録音モジュール** | `modules/recorder.py` | カスタムSink（py-cordのSinkを継承し、ユーザー別に音声データを蓄積）、PCM→WAV変換 |
| **文字起こしエンジン** | `modules/transcriber.py` | faster-whisperを使った音声→テキスト変換 |
| **フォーマッタ** | `modules/formatter.py` | 話者別文字起こしを時系列で結合し、出力形式に整形 |
| **設定管理** | `config.py` | `.env` の読み込みと設定値の提供 |
| **ログ** | `modules/logger.py` | ログ設定の初期化とログファイル出力 |

## 3. ディレクトリ構成

```
akamaru/
├── docs/                   # 設計書
│   ├── requirements.md
│   ├── architecture.md
│   ├── sequence.md
│   └── commands.md
├── modules/
│   ├── __init__.py
│   ├── logger.py            # ログ設定
│   ├── session.py           # 録音セッション管理
│   ├── recorder.py          # 録音モジュール + カスタムSink
│   ├── transcriber.py       # faster-whisper連携
│   ├── formatter.py         # 出力フォーマット
│   └── cogs/
│       ├── __init__.py
│       └── rec.py           # /rec コマンド群
├── logs/                    # ログ出力先
├── transcripts/             # 文字起こし結果
├── .env                     # 設定ファイル（Git管理外）
├── .env.example             # 設定ファイルテンプレート
├── requirements.txt         # 依存パッケージ
├── config.py                # 設定管理
├── main.py                  # エントリポイント
└── akamaru.spec             # PyInstaller設定
```

## 4. データフロー概要

```
音声入力 → PCM(ユーザー別) → WAV変換 → faster-whisper → テキスト(ユーザー別)
    → 時系列マージ → フォーマット → Discord投稿 + ファイル保存
```

## 5. .env 設定項目

```env
# Discord
DISCORD_TOKEN=your_bot_token_here

# Whisper
WHISPER_MODEL=large-v3
WHISPER_LANGUAGE=ja
WHISPER_DEVICE=auto

# Logging
LOG_LEVEL=INFO
```
