## 0.4.19 — 2026-12-22

- Replaced `docs/assets/poster.png` with the approved poster and embedded it at the top of the in-app user guide.
- Added a compact TOTAL payout and RANK strip next to the main gameplay control for mobile visibility.
- Changed ranking band headings to align with 50-entry page boundaries (11位〜, 51位〜, 101位〜, 151位〜, etc.).
- Removed obsolete guide passages, stale ranking examples, and all `777` text references from the user manual.

## 0.4.17 — 2026-12-22
- Added a Streamlit Community Cloud sleep/wake guide to the in-app manual.
- Added public-facing usage terms, a balanced liability notice, and a privacy/data-transmission explanation for automatic anonymous leaderboard submissions.
- Added a concise safety/privacy notice below the app title.
- Updated the README and corrected outdated deployment instructions that could lead to rerunning destructive SQL migrations.
- Documented the 0.4.16 mobile result-message and short-viewport layout changes in the user manual.

## 0.4.16 — 2026-12-22
- RUSH roulette result messages now remain visible for 4.5 seconds in a high-contrast message panel.
- Short-height mobile layouts use a more compact LCD/reel/reserve arrangement.
- The main draw/charge button becomes sticky near the bottom of short mobile viewports so the live payout HUD remains visible while operating.

## 0.4.15 — 2026-12-22
- Removed the arbitrary 10,000-page ceiling; ranking pagination now follows the current total record count with 50 records per page.
- Generated and integrated standard/hyper stereo Sakibare WAVs using the user's supplied algorithm; Web Audio remains as a playback-failure fallback.
- Documented the exact 100-hit milestone copy.
- Corrected the RUSH reserve cap to 8, matching the established specification and user manual.
- Added tests for page 10,001 and page 200 (10,000 records), audio asset properties, and the 100-hit copy.

## 0.4.14 — 2026-12-22
- Restored the 「先バレ音を試聴」 label and removed the standalone BGM audition button.
- Added a Web Audio fallback when the surprise cut-in WAV playback is rejected or fails.
- Moved the live HUD outside the cabinet and fixed it to the iframe viewport, with a layout spacer, so TOTAL payout and RANK remain visible while scrolling.
- Added responsive horizontal scrolling and readable column widths for wide guide tables on mobile.
- Updated the user manual and current-version documentation, including page-number examples for ranking pagination.

## 0.4.13 — 2026-12-22
- Replaced Rion circular avatars with the supplied 10-image set and mapped variants to game contexts.
- Expanded and aligned RUSH dialogue with the avatar expressions and game events.
- Rebuilt the game HUD as a compact sticky live HUD showing phase, spins, RUSH streak, total payout, rank, and next-rank progress.
- Collapsed mode and audio settings by default to give the game screen more room on mobile.
- Replaced ranking rows after 10th place with styled rank-band cards for 11–50 and 51+.

## 0.4.12 — 2026-12-22
- Replaced dropdown mode controls with responsive, descriptive mode-selection buttons.
- Removed duplicate colored dialogue text from cut-in overlays.
- Updated 20/30-hit milestone copy to the casino/card theme and removed old sea/fishing wording from visible milestone text.
- Expanded Rion dialogue and randomized the chibi avatar variants, especially during RUSH.
- Standardized normal battle opponent stars to six positions; Hapylon Premium displays six empty stars and 100% confidence.
- Changed ranking pagination to PostgREST offset/limit and exposed concise API error details for diagnosis.
- Added audio playback retry after user gestures and a visible audio status indicator.
- Updated the user manual and specification.



## 0.4.11 — 2026-12-22
- Replaced the dialogue-side circular Rion icon with context-sensitive chibi illustrations (idle, expectation, hot, win, miss, surprise).
- Added play date/time to every TOP10 leaderboard card, including the podium.
- Renamed the ranking filter section from 「自分の記録を探す」 to 「条件を絞る」.
- Replaced the 777-special opponent 「レインボー・ディーラー」 with 「ハピロン・プレミアム」 and the supplied `enemy_hapylon_premium.webp`.
- Preserved draw probabilities, payout distribution, ST, RANK thresholds, and existing Supabase ranking records.

## 0.4.10-dev — 2026-12-22

- カード対決のリオン画像を `rion_main.webp` から正方形に切り出した専用画像へ変更。敵キャラクターと同じ正方形表示に統一。
- リオンのヘッダー画像も `rion_main.webp` に統一し、赤髪の旧 `rion_chibi*.webp` 画像と参照コードを削除。
- 対戦相手6名の画像を `assets/enemy_*.webp` から読み込む方式に統一し、JavaScript内に残っていた旧画像Base64直書きを撤去。レインボー・ディーラーも添付された `enemy_rainbow_dealer.webp` を使用。
- ランキングをTOP3の金・銀・銅ポディウムと4〜10位のチャレンジカードに再設計。11位以下は折りたたみ表示とし、2ページ目以降に誤ったメダルを付けないよう実順位で判定。
- RUSH中のサプライズ演出音を、指定された生成アルゴリズムに基づく1.8秒・48kHz WAVへ差し替え。紫色の目の表示と同時に再生し、SE音量と連動。
- サプライズSEでRUSH BGMを停止しないよう修正し、大当たり後のST再セット時にもRUSH BGMを再スタート。
- 抽選確率・出玉振分け・ST継続判定は変更しない。

## 0.4.9-dev — 2026-12-22

- ランキング表示で `pd.DataFrame` の `pd` が未定義になるエラーを修正し、ランキング・遊び方ガイドを含むStreamlit画面の表示を復旧。
- ZIPで提供された `enemy_rainbow_dealer.webp` を assets に反映。777専用レインボー・ディーラーの旧Base64直書きを廃止し、assets画像を読み込むように変更。
- RUSH保留の表示幅を調整し、最大5個（消化中1個＋待機4個）を表示。現在の保留数も表示。
- サプライズモードは当たり時に必ず目の演出が発生し、ハズレ時は発生しない仕様に変更（信頼度100%・占有率100%）。手のSVGを削除し、紫色の目画像を大きく表示。
- サプライズ音声は女性の叫び・男性のうなり・ガラス破砕MP3を任意で読み込み、素材が未配置または読み込み不可の場合は合成フォルマント音と衝撃音で代替。SE音量と連動し、演出後にRUSH BGMを再開。
- 抽選確率・出玉・RUSH継続ロジックは変更しない。

# CHANGELOG

## 0.4.3-dev — 2026-12-21

- 通常時リーチ開始時に未定義の `battleConfidence` を参照していた不具合を修正。カード対決演出でJavaScript例外が発生し `state.busy` が解除されず、図柄揃い後に進行不能になる原因を解消。
- 非同期演出の例外時にbusy状態・演出オーバーレイ・図柄回転を解除する復旧処理を追加。
- メインキャラクターアイコンの直下に「リオン」の名前を追加。
- 遊び方ガイドをカード対決仕様へ更新し、旧魚釣り演出・旧敵キャラクター表記を削除。
- 既存抽選・出玉・ST・RANKのロジックは変更しない。

## 0.4.2-dev — 2026-12-21

- 通常時リーチをテンパイ→タイトル→対戦相手登場→ゲージバトルの4段階カジノカード対決に刷新。
- リオンのオリジナル台詞、メイン表示、ちびキャラ表情差分、赤/虹カットインを追加。
- 対戦相手6名と777専用レインボー・ディーラーの画像を追加。
- 保留の信頼度表示領域は画像なしの文字・数値表示を維持し、待機保留のみ宝石WebPを使用。
- 既存の当否抽選、対戦相手の条件付き出現重み、出玉、ST、RANK、ランキング連携コードを維持。
- `docs/SPECIFICATION.md` と `docs/USER_MANUAL.md` に演出変更を追記。


## 0.3.7-dev — 2026-12-20

- ゲーム画面上部に現在のRANKと次ランク到達までの必要出玉をリアルタイム表示。最高ランクSSS+到達後は到達メッセージに切り替える。
- RUSH10・20・30・50・100連到達時に段階的に豪華になる専用記念演出を追加。演出中も抽選結果・出玉・ランキング投稿値は変更しない。
- 結果称号を拡張し、連チャン数・RUSH獲得出玉・RANK到達実績を反映。結果PNGにも称号を追加。
- 連チャン数を常時表示する専用の追加パネルや、過去記録・アカウント機能は追加しない。


## 0.3.6-dev — 2026-12-19

- ランキング登録方式を任意の手動投稿からRUSH終了時の自動投稿へ変更。リザルトカードが画面に表示された後に送信を開始する。
- RUSH終了1回につき全出玉結果を1件登録し、高出玉だけが選択的に投稿される偏りを抑制。
- `submission_id`とDB一意インデックスを使い、二重イベント・再送による重複登録を防止。
- 通信失敗時は同一IDで最大3回再試行し、リザルト画面に登録状況を表示。
- `supabase/ranking_auto_submit_migration.sql`を追加。既存ランキングデータは保持する。

## 0.3.5-dev — 2026-12-19

- Supabase `public.ranking_entries` への匿名投稿を実装。
- 結果画面に任意のランキング登録ボタンを追加。登録値はTOTAL出玉・通常時回転数。
- ランキングを出玉降順で表示し、登録日（日本時間）・出玉の条件検索に対応。
- Publishable API Key / 旧anon keyのみ利用し、Secret/service_role keyを拒否。
- RLS用SQLを `supabase/ranking_entries_release.sql` に追加。
- 投稿は自己申告型であること、匿名公開INSERTのスパム・改ざんリスクを文書化。

## 0.3.4-dev (2026-12-19)

- ランキング表を6項目に整理し、ページ番号指定と前後移動を追加。取得は1ページ50件に制限し、総件数・行範囲をSupabase応答から検証。
- X投稿文をTOTAL/RUSH連チャン/RANKの順に統一し、公開アプリURLを追加。
- ランキングは氏名を取得せず、実績値が不足・不正な旧レコードを表示対象から除外。ページ上限・HTTPS・anon key・60秒キャッシュを適用。

## 0.3.3-dev (2026-12-19)

- 通常時スペックに回転数帯別初当たり確率を追加し、小数第1位で表示。RUSH出玉振分けの色列をスペック画面から削除。
- 通常時の魚を6種に拡張し、星1～5（4.5含む）、赤カットイン、虹の釣竿の条件付き信頼度をコードで校正してガイドに反映。
- ガイドから版対象行、ルナ台詞章、実機参考章、開発者向け起動・未確認章を除去。
- 検証済み記録を取得するランキングタブを追加。Supabase読み取りは設定時のみ、登録/更新は無効。service_roleを拒否し、RLS SQL例・サーバー運用要件を追加。
- ガイド・仕様書・受け入れテストを更新。

## 0.3.2-dev (2026-12-19)

- 保留表示CSSを一本化し、中央の大保留カードと待機保留列の配置を維持。
- 再プレイ時の重複ボタン文言代入と、FINAL JUDGEMENTの到達不能条件を整理。
- 通常時113回転以上の777当たりに、SE音量連動のプチュン暗転・覚醒演出を追加。
- 仕様書、Webガイド、プロジェクト表記を0.3.2-devへ統一。Ver.4.0は数値の由来として記録。
- 受入テストとガイドを更新し、ST最終11回の演出・ハートビートBGM説明を実装に合わせて修正。

## 0.3.1-dev (2026-12-18)

- 公式ガイドの冒頭にゲームフローと初心者FAQを追加。
- 信頼度をモード・保留色で横断比較し、条件付き確率と出現率を区別。
- ルーレットの色、通常時/RUSHの777差、ST残数と保留上限、RANKのTOTAL単位を明記。
- 1万発突破率をRUSH出玉のみの率と説明。
- 結果PNG/X共有の動作・プライバシー範囲、実機公式参考リンクを追加。
- アプリ内マニュアルを共通Markdownから読込み、章別expanderに分割。

## 0.3.0-dev (2026-12-18)

- 公式ガイドと詳細統合仕様書を現行ソースに照合して更新。
- 初心者向けのゲームフロー、保留色の出現率・信頼度、演出信頼度、ルーレット10段階、21段階RANK、100万試行の見方を追加。
- アプリ内「はじめてガイド」を拡充し、現行画面表記を「ルーレット」に統一。
- 旧副題を公開ページの説明文から削除。
# Changelog

## 2026-12-18 — PC視認性・音声操作・初見向け案内
- 指標名、指標の補足、キャプション、非選択タブも明るい文字色に固定し、薄い文字のバッジを暗色背景へ変更。ヒストグラム背景を暗色、軸・目盛りを明色に統一。
- 先バレ音試聴ボタンを専用音の再生に変更。42Hzサブベースと5.2kHzの短い衝撃音を同時に鳴らし、上昇スイープとエコーを加えてSE音量に連動。
- SE・BGMスライダーの初期値を50%に統一。更新版の設定キーへ切替え、過去の保存値で新しい初期値が上書きされないようにした。
- 大当たり告知を2.8秒表示し、ダーツ開始前にドラムロールを追加。
- RUSH終了時の結果値を同期スナップショットとして確定してからPNGを生成。
- タイトル下のサブタイトルを削除。ガイドを初めて遊ぶ方向けに段階ごとに書き直し、保留カードを拡大して発光リングを追加。

## 2026-12-18 — 表示・音声操作・台詞の追加修正
- スペック画面の表セル文字を高コントラストの明色に固定し、暗い背景で読めなかったボーダー表を改善。
- ヒストグラムをAltairで描画し、F→SSS+の順序をカテゴリ軸へ明示。21ランクの名前で集計件数を対応づけ、件数は0未満にならないよう維持。
- モバイルを含む最初のタッチ／クリック／キー操作でAudioContextを有効化し、SE再生経路もジェスチャー内から解錠。
- ルナの場面別セリフを複数追加し、通常時・リーチ・当たり外れ・RUSHでランダム選択。
- 添付 `gemini-code-1797567035886.js` の低音インパクト・上昇スイープ・追撃エコー・高音残響を先バレ音へ統合。SE音量に連動し、出力コンプレッサーでピークを抑制。

## 最新追加修正 — 2026-12-18
- 表示上の「キュイーン／キュイン」を先バレ告知へ整理。先バレ専用音と、大当たり専用の従来音＋ファンファーレを別関数・別条件に分離。
- RUSHモリ突きダイブリーチ、開眼モード、ボウリング、バッティングを画面・抽選・処理・説明から削除。出玉決定演出はダーツのみ。
- 保留の待機丸を拡大。長押し投入間隔を0.35秒から0.12秒へ短縮し、消化中を含む8個上限とST残数上限を維持。
- シミュレーションで負の出玉値をランク集計から除外し、21段階のランクボーダー表をヒストグラム付近に追加。
- リザルトカードと結果PNGの連チャン情報を1項目に統合し、「777 BONUS」「RUSHモード」を削除。
- スペック、ST、確率、出玉テーブル、RANKボーダーは変更なし。

## 現行仕様統合改修 — 2026-12-13
- 通常プレミアム／RUSHドパガキ／結果PNG保存タブを削除。開眼をRUSH専用へ移動し、開眼で大当たり濃厚（100%）に変更。
- 巨大なメイン保留1個を画面中央に表示。白1%、青15%、緑45%、赤90%、虹100%を表示し、出現率を校正して合算1/32を維持。
- 通常釣り／RUSHモリ突きリーチを各約4～5秒へ長尺化。
- RUSHの大当たり振分をダーツ・ボウリング・バッティング各1/3へ拡張。各演出は確定済み10段階出玉を表示。
- プッシュを実際のクリック待ちに変更し、白10・赤30・金70・虹90%の校正済み期待度を付与。クリック時刻は当否に使わない。
- サプライズを強化し、RUSHモリ突きリーチを追加。
- 通常時ハズレ図柄を独立3列に変更。
- 結果PNGを終了画面から直接保存し、日時・出玉・連荘情報を記録。X共有文にも同情報を追加。
- スペック文字色を改善。マニュアル、実装引継ぎメモ、確率テストを更新。
- 現行確定値（1/49、1/32、ST80、出玉振分けなど）は維持。

## 0.2.1-dev — 2026-12-10
- 通常時先バレを発生時信頼度50%へ変更（当たり時告知50%、ハズレ時告知1/96）。
- RUSHバイブ／サプライズの信頼度50%をモード選択肢に明記。
- プッシュ専用「押せ！」ボタン演出を追加。
- 保留を中央配置の信頼度カード表示に変更。
- 図柄揃い後に虹色大当たり演出を表示してからダーツへ移行。
- ダーツの回転速度を上げ、出玉確定タイミングと投擲操作を分離。
- 釣りバトルの演出尺を延長。
- ST残数の演出段階をVer.4.0定義に合わせて調整。
- スペック説明の文字コントラストを改善。
- RANKヒストグラムの順序をF→SSS+に固定し、負数を除外。
- STの表記を全画面で「ST80」に統一。
- 操作・運用マニュアルを追加。

## 0.2.2-dev — 2026-12-10
- 113回転以上の3,000発当たりに「神海皇降臨」専用プレミアムカットインと777ファンファーレを追加（出玉・当否は既存抽選結果を維持）。
- ST70回転目以降をファイナルジャッジ演出へ切替。暗転系フィルター、緊迫表示、鼓動SEと低速BGMを追加。
- 1,500発のダーツ着弾時にキュイン・筐体振動を追加。投擲操作は抽選結果に影響しない。
- BGM/SE音量をlocalStorageへ保存・復元。保存不可環境でもゲーム進行を継続。
- 液晶・操作領域の文字選択/長押しメニュー抑止と、保留追加時のパルスフィードバックを強化。
- 既存ポスター素材をassets/poster.pngとして同梱し、docs/index.htmlにOGP/Twitter Cardメタ情報を追加。
- Ver.4.0の受入基準に沿った出玉境界・振分け平均・保留加重当選率・条件付き演出信頼度のテストを追加。
- 追加した数式テストで保留色の加重当選率が1/32をわずかに上回っていた既存の白保留信頼度を検出し、Ver.4.0記載の加重平均1/32に一致する値へ補正。


## 0.3.7 (2026-12-19)
- ランキングタブをゲームプレイ直後に配置。
- ランキング説明文を「プレイ結果は自動で投稿されます」に変更し、自己申告に関する警告表示を削除。
- 検索ラベルを「出玉（発）」に変更。
- ランキング表示を「順位・総獲得出玉・RANK・初当たり回転数・連チャン数・プレイ日時」の6項目に統一。
- RUSH終了後の自動登録データに連チャン数を追加。旧形式のランキング行は新しい表示項目を満たせないため、更新SQLで初期化する。


## 0.3.8
- ランキング自動投稿先をSupabase RESTの直接INSERTからEdge Function `pra-submit-ranking` に変更。
- 投稿応答（登録成功・重複・回数制限・入力不正）を画面に反映。
- 既存ランキングデータを削除する処理は追加していない。


## 0.4.4-dev — Card Battle UI refinement
- Battle title sizing and vertical spacing tightened to prevent clipping on short/mobile viewports.
- Replaced BATTLE CHANCE wording with 勝利期待度 and display the opponent-specific percentage.
- Added numerical confidence overlay to red/rainbow cut-ins.
- Removed visible STEP 1–4 stage labels; retained the dramatic sequence through captions and timing.
- Added a segmented color-stage battle meter: blue CHANCE, green HOT, gold FEVER, red DANGER, rainbow MAX. The meter is presentation-only and does not change the pre-determined result.
- Removed unused generic chibi and citrine WebP files; the current approved reserve probability table uses five colors (white/blue/green/red/rainbow), so no sixth playable color was added.
- Updated USER_MANUAL.md to match the revised battle presentation.
- Removed duplicate high-size PNG hold assets; optimized WebP copies are retained.


## 0.4.5-dev — Battle gauge labels
- Replaced the ambiguous English DANGER stage with six intuitive Japanese excitement labels: 通常 / ちょいアツ / チャンス / 大チャンス / 激アツ / 超激アツ.
- Matched the meter colors to blue, cyan, green, yellow, red, and rainbow.
- Added a live stage label and accessible progressbar value; kept the gauge presentation-only.
- Clarified the gauge stages in USER_MANUAL.md and SPECIFICATION.md.
- No changes to draw probabilities, payouts, ST, RANK, result cards, or leaderboard integration.


- リオンの本名を「リオン・レイズ」に決定し、対決カードに表示。通常アイコンは「リオン」のまま。
- 対決タイトルを「運命のカード対決」に統一し、不要な英語副題・進行字幕・開始バッジを削除。
- リオンのカットインを通常・チャンス・激アツの個別WebP画像に分離。種類ごとに台詞色と背景演出を変更。
- カットイン信頼度を先バレ／クイック別に条件付き確率から算出。
- ダーツルーレットの操作案内を「ルーレットにダーツを投げよう！」へ変更。
- RUSH待機保留を宝石ごとのシルエットに変更。
- RUSH終了時のリオン台詞をオリジナル口調へ変更。
- 抽選・出玉・ST・RANK・ランキングのロジックは変更なし。


## 0.4.7-dev

- Replaced the Rainbow Dealer image with a clean, correctly framed original portrait.
- Preserved six jewel silhouettes in RUSH reserve display and wired all six WebP assets.
- Added citrine (gold, 70% displayed confidence) while recalibrating reserve appearance weights to preserve the weighted RUSH hit rate of 1/32.
- Kept cut-in confidence as app-rendered text; dialogue uses white, red, and gold/rainbow presentation.


## 0.4.8 — 2026-12-22
- Replaced the surprise-mode sound with a Web Audio API jump-scare effect.
- Surprise cut-in now triggers only for hit reserves; when shown, the hit is guaranteed.
- Swapped red/ruby and gold/citrine reserve confidence to 70% and 90%.
- Updated in-app labels and documentation.
