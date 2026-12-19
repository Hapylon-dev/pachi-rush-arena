# PACHI RUSH ARENA — 0.3.6-dev RUSH終了時自動ランキング登録版

ベース: `PACHI_RUSH_ARENA_0.2.2-dev_2026-12-10.zip`。現行確定仕様を優先し、古い参考コードの数値は採用せず、画面・音・演出の実装アイデアだけを参照しています。

## 起動 (Windows / PowerShell)

Python 3.12を使用します。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

ブラウザで `http://localhost:8501` を開きます。2回目以降は仮想環境を有効化し、最後のコマンドを実行します。

## 現行仕様

- 通常時大当たり確率1/49。RUSH突入率100%。
- RUSHは1/32、ST80回。ST終了後の残保留追加抽選なし。
- RUSH出玉は150～1,500発の10段階で各10%、平均825発。1,500発の半分は777。
- 通常時113回転以上の初当たりは777図柄・3,000発。
- 通常時の魚・星・赤カットイン・虹の釣竿は、PRA内で定義した個別信頼度を表示。
- RANKはF～SSS+の21段階。

## 改修点

- 通常プレミアム／RUSHドパガキ／結果PNG保存タブと開眼モードを削除。
- 保留投入時に当否・出玉・777・振分演出種別を確定。画面中央に巨大なメイン保留1個を表示し、白1%・青15%・緑45%・赤90%・虹100%の信頼度を色と共に表示。
- 保留色別の出現割合を校正し、全体のRUSH当選率1/32を維持。
- 通常時ハズレ図柄を独立した3列で抽選し、両端同一の固定パターンを解消。
- プッシュは押下後に結果を表示。白・赤・金・虹ボタンはそれぞれ10/30/70/90%の期待度に校正し、演出全体の信頼度50%を維持。
- 先バレ専用電子音と大当たり専用「キュイーン」告知音を分離し、発生条件・再生タイミングを整理。
- サプライズは赤い目・大きな手の急襲と衝撃音を維持。RUSHモリ突きダイブリーチと開眼演出を削除。
- 大当たり出玉演出をルーレットだけに統一。既存テーブルの結果を先に確定し、投擲タイミングで結果が変わらない。
- 保留は最大8個を維持し、連続投入を120ms間隔へ短縮。待機色の丸表示をPC/スマートフォン用に拡大。
- RUSH終了画面から実プレイ結果PNGを直接保存。画像とX共有文に日時・出玉・RANK・連荘数などを記録。
- スペック表示の文字コントラストを上げ、ヒストグラムをFからSSS+の固定順にし、近くに全21段階のボーダー表を追加。負数は集計から除外。
- リザルトの重複連チャン表示を一本化し、「777 BONUS」「RUSHモード」の項目を削除。
- 通常時の魚リーチ候補と出現重みを拡張し、魚・星数ごとの条件付き信頼度を追加。
- スペック表に通常初当たりの回転数帯確率（小数第1位）を追加し、RUSH振分表から色列を削除。
- ランキングを匿名参加型に変更。RUSH終了後、リザルト画面が表示されてから出玉・通常時回転数を自動登録。ユーザー操作・ログインは不要。
- ランキングは出玉順に表示し、登録日・出玉で検索可能。50件ずつページ表示。投稿は自己申告型であり、不正投稿を完全には防止しない。

## Supabaseランキング設定

1. 既に `supabase/ranking_entries_release.sql` を実行済みの場合は、追加で `supabase/ranking_auto_submit_migration.sql` をSupabase SQL Editorで実行します（自動登録の重複防止用ID列と一意インデックスを追加）。初回設定の場合は、先に `ranking_entries_release.sql`、続けて `ranking_auto_submit_migration.sql` を実行します。
2. `.streamlit/secrets.toml` を作成し、次を設定します（公開用Publishable API Keyのみ）。

```toml
[supabase]
url = "https://YOUR_PROJECT.supabase.co"
publishable_key = "YOUR_PUBLISHABLE_KEY"
```

3. Streamlitを再起動して遊技し、RUSH終了後にリザルトが表示された直後、自動登録ステータスが「ランキングに自動登録しました」となることを確認します。

`sb_secret_` / `service_role` キーは絶対に設定しないでください。ランキングは匿名・自己申告型です。詳しくは `docs/DEPLOYMENT_SECURITY.md` を参照してください。

## 確認

```powershell
python -m pytest -q
python -m compileall -q app.py src tests
```

埋込JavaScriptの構文検査、確率検証結果、実機で未確認の項目は `TEST_REPORT.md` を参照してください。

ブラウザ実機・スマートフォン・音響・ダウンロード動作は自動検査だけでは保証できません。確認できていない項目は `TEST_REPORT.md` と `docs/IMPLEMENTATION_HANDOFF.md` に記載します。

詳細な操作手順と仕様は [docs/USER_MANUAL.md](docs/USER_MANUAL.md)、実装判断・引継ぎ事項は [docs/IMPLEMENTATION_HANDOFF.md](docs/IMPLEMENTATION_HANDOFF.md) を参照してください。


## 最新ガイドと仕様書

- Webアプリ内「はじめてガイド」と共通: `docs/USER_MANUAL.md`
- 詳細統合仕様書: `docs/SPECIFICATION.md`
- 最新Word版2点: `docs/`
- 章ごとに折りたたんで表示し、保留/信頼度表、ルーレット、RANK、シミュレーション、FAQ、用語集を収録しています。
- Supabaseランキング接続・匿名投稿・検索の設定と安全上の制約は `docs/DEPLOYMENT_SECURITY.md` を参照。
