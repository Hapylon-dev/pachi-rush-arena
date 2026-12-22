# Test Report — PRA 0.4.19

検証日：2026-12-22

## 自動検証
- `python -m py_compile app.py src/spec.py src/ranking_entries.py`：成功
- Node.js `node --check`（ゲーム本体のHTML内JavaScript）：成功
- `PYTHONPATH=. python -m pytest -q`：42 passed, 1 skipped
- ランキングページ取得：101位・250位・1,075位・10,000位・500,001位相当のoffsetと順位をモックAPIで確認
- ページ上限：固定10,000ページ制限なし。総件数に応じてページ数を算出
- RUSH保留上限：`MAX_RESERVE=8` を仕様書・ガイドと照合
- 先バレ音：標準／ハイパーWAVのステレオ・48kHz・16bitを確認
- 100連演出：表示文言をソースとテストで照合
- Ver.0.4.16：RUSH結果メッセージの4.5秒表示、短い画面向けCSSをソース確認
- Ver.0.4.17：スリープ解除文言、免責・プライバシー・自動ランキング投稿の説明、SQL再実行禁止の注意を文書確認
- Ver.0.4.19：ガイド内ポスター表示、スマホ用TOTAL/RANK表示、50件単位のランキング順位帯、旧記述と777表記の削除を確認

## 音声ファイル
| ファイル | 長さ | 形式 |
|---|---:|---|
| `assets/sfx/sakibare_standard.wav` | 0.95秒 | 48kHz / 16bit / stereo |
| `assets/sfx/sakibare_hyper.wav` | 約1.15秒 | 48kHz / 16bit / stereo |

## 未検証事項
- iPhone / Android / PCの実ブラウザーでの音声再生・スクロール・短い画面向けレイアウト
- 実Supabase環境での大量データ（10,000件以上）ページ取得
- Streamlit Cloud本番環境での実投稿・実ランキング表示
- Supabase本番のRLS、Edge Function、RPC権限、レート制限の実設定
- 免責事項の法的有効性（法的助言・法律専門家による審査は未実施）

本レポートの自動テストはローカルのモックAPIを使用しており、本番Supabaseへの接続成功や本番セキュリティ設定を保証するものではありません。
