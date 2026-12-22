# PRA ランキング接続・公開時のセキュリティ運用

**更新日：2026-12-22**

## 1. 現行アプリのデータ送信

- ユーザー登録・ログインは不要です。
- RUSH終了後、遊技結果が自動でランキング投稿処理へ送信されます。
- 投稿対象はTOTAL出玉、通常時回転数、RUSH連チャン数、重複投稿防止用ID等です。
- ランキングにはゲーム結果と登録日時が表示されます。
- アプリは氏名・住所・電話番号・メールアドレス・パスワード等の入力欄を設けていません。
- 結果PNGはブラウザー内で生成され、利用者が保存操作をした場合に端末へ保存されます。
- X共有は利用者が操作した場合に投稿作成画面を開きます。自動投稿はしません。

## 2. 公開キーとSecrets

Streamlit SecretsにはSupabase URLとPublishable API Key（または旧形式のanon key）のみを設定します。

```toml
[supabase]
url = "https://YOUR_PROJECT.supabase.co"
publishable_key = "YOUR_PUBLISHABLE_KEY"
```

- `sb_secret_`で始まるSecret API key、旧`service_role` key、データベースパスワードはブラウザーやStreamlit Secretsの公開用設定へ入れないでください。
- Publishable/anon keyは公開前提のキーです。安全性はRLS、Edge Function、RPCの権限設定と組み合わせて確保します。
- `.streamlit/secrets.toml`、`.env`等の秘密情報ファイルをGitHubへコミットしないでください。
- 公開キーであっても、キー文字列やSecrets画面のスクリーンショットをSNS等へ投稿する必要はありません。

## 3. サーバー側で確認する項目

ランキング投稿はEdge Function `pra-submit-ranking`を経由します。次の項目はSupabase管理画面で実設定を確認してください。

1. `public.ranking_entries` のRLSが有効であること。
2. 一般ユーザーに不要なUPDATE/DELETE権限を与えていないこと。
3. 投稿Edge Functionが受信値の型・範囲・必須項目を検証していること。
4. 投稿頻度制限、重複投稿防止、異常投稿への対処が設定されていること。
5. RPCを一般ユーザーが直接不正に実行できないように権限が制御されていること。
6. Secret/service_role keyがクライアントへ返されていないこと。

この配布ZIPにはSupabase SQLおよびEdge Functionの実装ソースは含まれていません。したがって、上記の本番設定が正しいことをこのZIPだけで証明することはできません。

## 4. ランキングの限界

ランキングはログイン不要の匿名・自己申告型です。ゲームの抽選と結果はブラウザー側で処理されるため、利用者が開発者ツール等で送信値を改変する可能性があります。Edge Functionを経由しても、サーバー側でゲーム全体を再計算・検証しない限り、不正スコアを完全には防止できません。

不正投稿やスパムを完全に防止できると案内しないでください。競技性を強化する場合は、サーバー権威型の抽選・結果検証、レート制限、監査ログ、通報・非表示手順が別途必要です。

## 5. 既存環境を更新するときの注意

- **稼働中のランキングに対して、過去のSQLやマイグレーションを内容未確認のまま再実行しないでください。**
- 既存データを削除・初期化する`TRUNCATE`、`DELETE`、テーブル再作成を含むSQLは実行しないでください。
- 現行のSupabase構成・RLS・Edge Function・RPCを確認し、必要な場合はバックアップを取得してから、差分と影響を確認してください。
- このZIPにはSQLファイルとEdge Functionソースが含まれていません。ファイル名だけを根拠にSQLを実行しないでください。
- エラーが出た場合は、HTTPステータスとエラー本文を確認します。エラーを見ずにSQL Editorへ追加SQLを投入しないでください。

## 6. 参考資料

- Streamlit Community Cloud — Manage your app / App hibernation: https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app
- Streamlit Community Cloud — Trust and Security: https://docs.streamlit.io/deploy/streamlit-community-cloud/get-started/trust-and-security

本書は配布ソースの確認可能範囲を説明するものです。Supabase管理画面の実際の設定・ログ・アクセス権を保証するものではありません。
