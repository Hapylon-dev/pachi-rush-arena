# Visual Rework Notes — 0.4.2-dev

## Adopted direction
- Unified visual direction based on the user's approved Rion character sheet.
- Rion: burgundy hair, teal eyes, navy/black/gold casino outfit; playful high-stakes dealer persona.
- Opponents: six standard dealers plus a 777-only Rainbow Dealer.
- Casino palette: deep burgundy, midnight navy, black, and gold with restrained neon accents.

## Implemented in this package
- Four-stage Casino Battle overlay: Tenpai → Title → Opponent VS → Battle Gauge.
- Existing six-opponent cue weights and conditional confidence values are retained from `src/spec.py`.
- Rion dialogue and six chibi expression states.
- Rion portrait in the VS display and image-based cut-in layer.
- Opponent portrait assets and 777-only opponent image.
- Queue hold gems use WebP icons; the main hold confidence panel remains text-only.

## Asset provenance / limitations
- Assets are optimized WebP crops from the approved generated concept sheets.
- Opponent portrait crops are individual portrait tiles. Rion's primary crop and cut-in are still illustrated panels with atmospheric backgrounds, not clean transparent character renders.
- The Rainbow Dealer asset is a dramatic mystery silhouette from the approved design sheet, not a fully revealed character portrait.
- The chibi images are small cropped states from the approved sheet; inspect at target screen size before any further art refinement.

## Validation boundaries
- Python compile and embedded JavaScript syntax checks passed.
- Project tests: 19 passed, 1 skipped. The skipped Streamlit AppTest requires Streamlit, which was unavailable in the build environment.
- Live browser layout, mobile touch, Supabase connectivity, and Streamlit Cloud deployment were not verified in this environment.


## 2026-12-22 サプライズ演出・保留信頼度更新
- サプライズモードの専用イベントを通常の共通専用イベントから分離。サプライズは当たり保留にのみ紐づき、発生時は大当たり濃厚（100%）。
- サプライズ専用SEをWeb Audio APIのジャンプスケア音へ変更。SE音量設定に連動し、コンプレッサーと抑制したゲインを使用。
- RUSH保留の信頼度を赤（ルビー）70%、金（シトリン）90%へ変更。
- 先バレ・プッシュ・バイブなど他モードの専用イベント条件は変更しない。


## 追加調整
- リオン素材を紫髪・紫目の新規素材へ更新。
- サプライズ演出に紫色ハニカムアイ画像を採用。
- 先バレに赤フラッシュを追加。
- カットイン表示時間を通常約1.25秒、プレミアム約1.5秒へ延長。
- 復活用ガラス破砕カットイン素材を追加（SE連動は後続指示待ち）。
