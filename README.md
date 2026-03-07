# akamaru

Discord ボイスチャンネルの会話を録音し、話者分離付きで文字起こしする議事録Botです。

## 機能

- `/rec start` — VCに接続して録音を開始
- `/rec stop` — 録音を停止し、文字起こしを実行（議事録ファイルを添付）
- `/rec cancel` — 録音を中断し、データを破棄

録音停止後、話者ごとに音声を文字起こしし、時系列でマージした議事録テキストファイルをDiscordに投稿します。

## 必要環境

- Python 3.12+
- NVIDIA GPU（CUDA 12対応）
- ffmpeg

## セットアップ

### 1. リポジトリをクローン

```bash
git clone <repository-url>
cd akamaru
```

### 2. 仮想環境の作成と依存パッケージのインストール

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. 環境変数の設定

`.env.example` をコピーして `.env` を作成し、Discord Botのトークンを設定してください。

```bash
cp .env.example .env
```

```env
DISCORD_TOKEN=your_bot_token_here
WHISPER_MODEL=large-v3
WHISPER_LANGUAGE=ja
WHISPER_DEVICE=auto
LOG_LEVEL=INFO
```

| 変数 | 説明 | デフォルト |
|---|---|---|
| `DISCORD_TOKEN` | Discord Botトークン（必須） | — |
| `WHISPER_MODEL` | Whisperモデル名 | `large-v3` |
| `WHISPER_LANGUAGE` | 文字起こし言語 | `ja` |
| `WHISPER_DEVICE` | 推論デバイス (`auto` / `cuda` / `cpu`) | `auto` |
| `LOG_LEVEL` | ログレベル | `INFO` |

### 4. Bot起動

```bash
python main.py
```

## 使い方

1. ボイスチャンネルに参加する
2. `/rec start` で録音開始
3. 会話が終わったら `/rec stop` で文字起こし実行
4. 議事録ファイルがチャンネルに投稿される

## ライセンス

[MIT License](LICENSE)
