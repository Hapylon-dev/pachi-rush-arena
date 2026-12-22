# Public guide review — 0.4.17

Date: 2026-12-22

- The user-provided reference URL was attempted but could not be retrieved by the browsing service in this review. The requested sleep-screen instructions were therefore added using the exact UI wording supplied by the user and cross-checked against Streamlit's official Community Cloud documentation.
- Added wake-up steps, slow-start guidance, retry/reload guidance, and a warning that in-progress browser state is not guaranteed to survive sleep/reload.
- Added a proportionate usage notice and liability wording that does not purport to waive liability where the law does not permit it.
- Disclosed that the app does not request direct personal identifiers, while gameplay result fields are automatically sent to Supabase and shown on the public leaderboard.
- Disclosed that X sharing is user-initiated and not auto-posted, and that third-party platform logs are outside the app operator's direct visibility.
- Corrected README deployment instructions: the 0.4.16 archive does not include Supabase SQL/Edge Function source files, and existing deployments must not blindly rerun migrations.
