# テスト仕様書 - akamaru

## 1. テスト方針

- **テストフレームワーク**: pytest + pytest-asyncio + pytest-cov
- **合格基準**: カバレッジ95%以上
- **外部依存のモック**: Discord API、faster-whisper、ファイルI/O（必要に応じて）

---

## 2. テスト対象モジュール

### 2.1 `config.py`
| テストID | テスト内容 |
|---|---|
| T-CFG-001 | 環境変数からDISCORD_TOKENを読み込む |
| T-CFG-002 | 環境変数からWHISPER_MODEL等を読み込む |
| T-CFG-003 | デフォルト値が正しく設定される |

### 2.3 `modules/logger.py`
| テストID | テスト内容 |
|---|---|
| T-LOG-001 | ロガーの名前が"akamaru"であること |
| T-LOG-002 | コンソールハンドラが追加されること |
| T-LOG-003 | ファイルハンドラが追加されること |
| T-LOG-004 | ログディレクトリが自動作成されること |

### 2.4 `modules/session.py`
| テストID | テスト内容 |
|---|---|
| T-SES-001 | セッション作成 |
| T-SES-002 | セッション取得（存在する場合） |
| T-SES-003 | セッション取得（存在しない場合） |
| T-SES-004 | セッション削除 |
| T-SES-005 | セッション存在確認 |
| T-SES-006 | 経過時間の計算 |
| T-SES-007 | 経過時間のフォーマット表示 |

### 2.5 `modules/recorder.py`
| テストID | テスト内容 |
|---|---|
| T-REC-001 | MultiUserSink.writeでユーザー別にデータ蓄積 |
| T-REC-002 | MultiUserSink.cleanupでデータクリア |
| T-REC-003 | MultiUserSink.get_user_idsの返り値 |
| T-REC-004 | MultiUserSink.get_wavのWAV変換 |
| T-REC-005 | MultiUserSink.get_wavで存在しないユーザーはNone |
| T-REC-006 | pcm_to_wavのWAVヘッダー検証 |

### 2.6 `modules/transcriber.py`
| テストID | テスト内容 |
|---|---|
| T-STT-001 | transcribe_wavが正しくSegmentリストを返す |
| T-STT-002 | 空テキストのセグメントがフィルタされる |
| T-STT-003 | get_modelのシングルトン動作 |

### 2.7 `modules/formatter.py`
| テストID | テスト内容 |
|---|---|
| T-FMT-001 | format_timestampの変換 |
| T-FMT-002 | merge_segmentsの時系列ソート |
| T-FMT-003 | format_transcriptの出力形式 |
| T-FMT-004 | save_transcriptのファイル保存 |

### 2.8 `modules/cogs/rec.py`
| テストID | テスト内容 |
|---|---|
| T-CMD-001 | /rec start: VC未参加でエラー |
| T-CMD-002 | /rec start: 既に録音中でエラー（経過時間表示） |
| T-CMD-003 | /rec start: 正常に録音開始 |
| T-CMD-004 | /rec stop: セッションなしでエラー |
| T-CMD-005 | /rec stop: 開始者以外でエラー |
| T-CMD-006 | /rec stop: 正常に停止・文字起こし |
| T-CMD-007 | /rec cancel: セッションなしでエラー |
| T-CMD-008 | /rec cancel: 開始者以外でエラー |
| T-CMD-009 | /rec cancel: 正常にキャンセル |
| T-CMD-010 | _cleanupでVC切断・セッション削除 |
