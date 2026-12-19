# テスト・検証レポート

**対象:** PACHI RUSH ARENA 0.3.5-dev ランキング対応版  
**実施日:** 2026-12-19

## 0.3.5-dev ランキング対応の検査

| 検査 | 結果 |
|---|---|
| Python compileall | PASS |
| pytest（Streamlit AppTestを除く） | PASS — 19 passed |
| Supabase REST読み取りモック | PASS — テーブル名、公開キー、出玉/RANK/回転数/日時の整形を確認 |
| 日本時間の日付検索 | PASS — JST 1日分をUTC範囲へ変換することを確認 |
| Secret key拒否 | PASS — `sb_secret_` を拒否 |
| 埋め込みJavaScript構文 | PASS — Node.js `--check` |
| Streamlit AppTest | 未実施 — 実行環境にStreamlitがインストールされておらず、ネットワーク制限で依存関係を取得できず |
| Supabase本番接続・実投稿 | 未確認 — 利用者のSupabase URL/Publishable keyを設定した実環境での確認が必要 |
| 実ブラウザー/スマートフォン | 未確認 |

**対象:** PACHI RUSH ARENA 0.3.4-dev 統合修正版  
**実施日:** 2026-12-19  
**実行環境:** Windows / Python 3.11 / NumPy 2.x / Streamlit 1.68.0 / Altair 6.4.0 / Node.js

## 0.3.4-dev ランキング表示・X共有・信頼度改訂 (2026-12-19)

| 検査 | 結果 |
|---|---|
| `python -m pytest -q` | PASS — 17 passed。魚6種の条件付き信頼度、出現重み、出玉帯確率、ランキングページング/API検証を含む |
| `python -m compileall -q app.py src tests` | PASS |
| 埋め込みJavaScriptテンプレートの `node --check` | PASS |
| Streamlit AppTest | PASS — 4タブ、10章expander、例外0件。Supabase応答モックで50件範囲、次ページ・3ページ目指定の画面遷移を確認 |
| ランキングRESTモック | PASS — GET、verified条件、降順、1ページ50件、Range・exact count、匿名キー、未検証/不正行の除外、氏名を取らない6列を確認 |
| service_role拒否 | PASS — service_role JWTを渡した場合に接続を拒否 |
| ランキング入力制限 | PASS — HTTPS必須、ページは1〜10,000、応答が要求件数を超えないことを確認 |
| X共有文 | PASS — TOTAL/RUSH連チャン/RANKの並び、アプリURL、ハッシュタグの内容をコード検査 |
| 初当たり確率 | PASS — 10回転帯を小数第1位表示とし、理論確率の合計は1.0 |
| Supabase本番接続 | 未確認 — 接続URL/anon keyが未提供のため実サービスへの接続、RLSの実環境挙動は未確認。登録APIは実装していない |
| ブラウザー/スマートフォン目視 | 未確認 — AppTestはCSSの実描画・実機音響を検査しない |

ランキングタブはSupabase secrets設定がある場合のみ読み取りを試みます。設定なしでは接続しません。Cloudflare、サーバー権威型抽選API、書き込み/提出検証は未実装です。開発者向け接続要件は `docs/DEPLOYMENT_SECURITY.md` に分離しました。

## 以前の0.3.3-dev検査記録

| 検査 | 結果 |
|---|---|
| `python -m pytest -q` | PASS — 13 passed |
| `python -m compileall -q app.py src tests` | PASS |
| 埋め込みJavaScriptテンプレートの `node --check` | PASS |
| RANK集計単体テスト | PASS — 21段階の境界・順序と負値除外を確認 |
| UI/コード受入テスト | PASS — 暗色チャートと明色軸、明色表セル・指標ラベル・タブ、21段階順序、SEジェスチャー解錠、初心者ガイド・保留リングを確認 |
| Altairチャート仕様 | PASS — F→SSS+のカテゴリ順、0以上のY軸、暗色背景と明色軸設定を確認 |
| 先バレ音統合 | PASS — 同期した42Hz/5.2kHzアタック、上昇スイープ・エコーを実装。SE音量・AudioContext・出力コンプレッサーへ接続し、Node.jsのWeb Audioモックで `SFX.sakibare()` を実行 |
| 操作・表示要件 | PASS — SE/BGM初期値50%、旧設定を使わない新設定キー、試聴ボタンの再生先、2.8秒告知とドラムロール、同期結果スナップショットPNG生成、サブタイトル除去、保留カード拡大をコード検査 |
| Streamlit AppTest | PASS — 3タブ・指標を含む画面スクリプトを実行、アプリ例外0件 |
| Streamlit起動 | 起動ログを確認。ただしローカルHTTP応答を取得できず、画面表示は確認できず |

## 未検証・未完了

- Streamlit AppTestでは画面スクリプトが例外なく完了しましたが、ローカルブラウザーを接続できなかったため、CSS適用後の実画面コントラストとスマートフォン画面は目視確認できていません。ソース上のスタイル指定・Altair仕様および自動テストで確認しました。
- 今回のCSSと暗色チャートの実画面レンダリングもブラウザーでは確認できていません。添付スクリーンショット上の問題箇所を確認して対処し、CSS・Altair仕様をテストしました。
- PNG生成はRUSH終了時にJavaScript内で同期実行し、描画前に最終結果値をスナップショット化します。`components.html` 内の処理で完結するため、非同期の `Streamlit.setComponentValue` 往復は追加していません。
- AppTestでは `st.components.v1.html` の将来廃止予定に関する警告が出ました。ゲームは埋め込みJavaScriptが必要なため、現行コンポーネントを維持しています。
- スマートフォン実機やモバイルブラウザーでの音声再生は未確認です。タッチ・ポインター・キー操作でAudioContextを有効化するコード経路を追加し、自動テストで確認しました。
- 先バレ音と大当たり音のコード経路は分離されていますが、実機で実際に聴き比べる検査は未実施です。モック検査では周波数・包絡線APIの呼び出しを確認し、実際の音色は確認していません。
- 100万試行の再実行は今回行っていません。既存のシミュレーション出力形式、21ランク集計、負値除外を自動テストで検査しました。

## 今回の資料・ガイド改訂の検査 (2026-12-18)

| 検査 | 結果 |
|---|---|
| `python -m pytest -q` | PASS — 13 passed（現行ガイド見出し、ルーレット表記を反映したテストを含む） |
| `python -m compileall -q app.py src tests` | PASS |
| 仕様・ガイドの定数照合 | PASS — 保留率・信頼度、出玉10段階、RANK21段階を `src/spec.py` と照合 |
| DOCX構造 | PASS — 2ファイルともWordprocessingML本文、表、スタイル、ZIP構造を検査 |
| Wordでの目視レンダリング | 未実施 — Word COMの起動が権限エラーとなり、ページ画像による確認はできず |
| 実スマートフォンの表示・音声 | 未確認 |


## 公式ガイド追補・アプリ内表示の検証 (2026-12-18)

| 検査 | 結果 |
|---|---|
| `python -m pytest -q` | PASS — 13 passed。共通ガイド読込、章別expander、信頼度・表記・参考URL・1万発突破率の説明を含む |
| `python -m compileall -q app.py src tests` | PASS |
| 埋め込みJavaScript `node --check` | PASS |
| Streamlit AppTest | PASS — 3タブ、12章expander、アプリ例外0件 |
| 仕様・資料照合 | PASS — 先バレ、共通演出、プッシュ色、保留出現率/信頼度、ST残数、777、ルーレット出玉、RANK、RUSH出玉のみの1万発率をコードと照合 |
| Wordファイル構造 | DOCX本文・表・スタイルの構造検査をZIP納品前に実施 |
| Wordページの目視 | 未実施。Windows Word COMの自動起動が権限エラーとなるため、ページ画像レンダリングは確認できず |
| 実機・スマートフォン | iOS/Android実機での音声・表示、外部X投稿の送信動作は未確認 |

## タブ可読性の更新検査 (2026-12-19)

| 検査 | 結果 |
|---|---|
| `python -m pytest -q` | PASS — 13 passed。タブの高コントラストスタイルと短い見出しを含む |
| `python -m compileall -q app.py src tests` | PASS |
| Streamlit AppTest | PASS — タイムアウトを30秒に設定して実行。3タブ、12章、アプリ例外0件 |
| 旧表記検索 | PASS — アプリ・ガイド・仕様書に「ダーツの色」の表示はなし |
| 実画面の目視 | 未実施 — AppTestは画面のCSS描画や実端末表示を検証しない |

## 初心者用語集の追加検査 (2026-12-19)

| 検査 | 結果 |
|---|---|
| `python -m pytest -q` | PASS — 13 passed。用語集、用語の対比、演出非介入の説明、FAQを検査 |
| `python -m compileall -q app.py src tests` | PASS |
| Streamlit AppTest | PASS — 3タブ、13章expander、アプリ例外0件 |
| 現行仕様照合 | PASS — ST80回・1/32、残保留追加抽選なし、FINAL JUDGEMENTと専用ハートビートBGMをソース確認 |
| ブラウザー実画面 | 未確認 — CSS描画とモバイル実機表示は未確認 |

## 非選択タブの可読性修正検査 (2026-12-19)

| 検査 | 結果 |
|---|---|
| `python -m pytest -q` | PASS — 13 passed。BaseWebタブの明色指定、テーマ設定、章見出しスタイルを含む |
| `python -m compileall -q app.py src tests` | PASS |
| Streamlit AppTest | PASS — 3タブ、13章expander、アプリ例外0件 |
| 実画面の目視 | 未実施 — AppTestはCSSの計算後表示を検証しない。ブラウザーの再読み込み後に確認が必要 |

## 0.3.2-dev コード整理・プチュン演出検査 (2026-12-19)

| 検査 | 結果 |
|---|---|
| `python -m pytest -q` | PASS — 13 passed。保留CSS統合、再プレイ文言、終盤判定、バージョン、プチュン実行順を含む |
| `python -m compileall -q app.py src tests` | PASS |
| 埋め込みゲームJavaScript `node --check` | PASS |
| Streamlit AppTest | PASS — 3タブ、13章expander、アプリ例外0件 |
| 通常時プチュン経路 | PASS — 113回転以上の当たりだけで、777図柄停止後・祝福前に実行されることをソースと自動検査で確認 |
| 版表記 | PASS — README、仕様書、Webガイド、定数コメント、変更履歴を0.3.2-devに揃え、Ver.4.0は数値出典として明記 |
| 実ブラウザー・実端末の映像と音 | 未確認 — SE音量0%、AudioContext制限、各端末での聴感を実機では確認していない |

