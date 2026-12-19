# PRA ランキング接続・公開時のセキュリティ運用

## 0.3.6-dev のランキング仕様

- ユーザー登録・ログインなしで誰でも投稿できます。
- RUSH終了後、リザルト表示後に出玉・通常時回転数を `public.ranking_entries` へ自動保存します。出玉の大小を問わず全遊技結果が対象です。
- ランキングは出玉順に表示します。日時・出玉の条件で記録を検索できます。
- 個人名、メールアドレス、ログインIDは収集しません。
- 「自分の記録」は、登録日と出玉の組み合わせで探す方式です。本人確認を行わないため、同じ条件の記録が複数ある場合は一意に特定できません。

## Supabase設定

`.streamlit/secrets.toml` に以下を設定します。ファイルはGit・ZIPに含めません。

```toml
[supabase]
url = "https://YOUR_PROJECT.supabase.co"
publishable_key = "YOUR_PUBLISHABLE_KEY"
```

旧形式の公開 anon key を使う場合は `anon_key` でも読み込みます。`sb_secret_` / `service_role` キーやデータベースパスワードは絶対に設定しないでください。Publishable key はブラウザーへ渡る公開用キーです。

## SQL

Supabase SQL Editorで `supabase/ranking_entries_release.sql` を実行します。既存の `ranking_entries` テーブルを利用し、既存データは削除しません。実行後、Table Editorで `id`, `created_at`, `total_payout`, `total_spins` の列があることを確認してください。

## 重要な制約

この初回版は、ブラウザーで確定したスコアをそのまま投稿する自己申告型ランキングです。ユーザーは開発者ツール等で送信値を変更できるため、不正投稿を完全には防止できません。また、匿名公開INSERTはスパム投稿のリスクがあります。公開後に規模が大きくなる場合は、サーバー側検証API、レート制限、監査ログ、異常投稿の非表示・削除手順を追加してください。

RLSでは一般ユーザーにSELECT/INSERTのみを許可し、UPDATE/DELETEは許可しません。Secret/service_roleキーをブラウザーへ出してはいけません。

- 自動登録の重複防止には `submission_id` の一意インデックスを使用します。既存SQLを実行済みの場合は `supabase/ranking_auto_submit_migration.sql` を追加実行してください。


### PRA 0.3.7 ランキング更新
Supabase SQL Editorで `supabase/ranking_auto_submit_migration.sql` を一度実行してください。この更新では旧形式のランキング行を削除し、初当たり回転数・連チャン数を含む新形式でランキングを再開します。Streamlit CloudのSecretsには `[supabase]` の `url` と `publishable_key` を設定します。`sb_secret_` で始まるSecret API keyやservice_role keyは絶対に設定しないでください。


## 0.3.8 Edge Function投稿経路

- ランキング投稿は `https://<PROJECT_REF>.supabase.co/functions/v1/pra-submit-ranking` を呼び出します。
- ブラウザーから `public.ranking_entries` へ直接INSERTしません。Edge Functionが受け取った値を `public.pra_submit_ranking` RPCへ渡します。
- Streamlit Secretsは従来どおり `[supabase]` の `url` と `publishable_key`（または旧形式の `anon_key`）を使用します。ブラウザーへ渡すのはPublishable/anon公開キーのみです。
- Edge Functionの `SUPABASE_URL`、`SUPABASE_SECRET_KEYS`（または関数実装が参照するサーバー側Secret）はSupabaseの予約済み環境変数を使用し、値をStreamlitやブラウザーへコピーしないでください。
- Edge Function `pra-submit-ranking` がデプロイ済みであり、JWT legacy verificationをOFFにした状態で利用してください。関数内の検証とDB RPC権限が実際に設定済みであることを確認してから本番テストしてください。
- `supabase/ranking_auto_submit_migration.sql` は既存データをTRUNCATEする記述を含むため、再実行禁止です。既存ランキング行を削除しないでください。

### 投稿リクエスト

```json
{
  "submission_id": "UUID",
  "total_payout": 12000,
  "total_spins": 35,
  "rush_hits": 8
}
```

成功応答は `{"ok":true,"reason":"submitted"}`、重複は `{"ok":true,"reason":"duplicate"}`、回数制限はHTTP 429、入力不正はHTTP 400を想定します。
