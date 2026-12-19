-- PRA 0.3.5: anonymous public leaderboard for the existing ranking_entries table.
-- Run in Supabase SQL Editor. This preserves existing rows and the existing table.

alter table public.ranking_entries
    add column if not exists created_at timestamptz not null default now();

alter table public.ranking_entries
    add column if not exists total_payout bigint;

alter table public.ranking_entries
    add column if not exists total_spins integer;

-- Keep the public table readable and allow anonymous inserts only.
alter table public.ranking_entries enable row level security;
revoke all on table public.ranking_entries from anon, authenticated;
grant select, insert on table public.ranking_entries to anon, authenticated;

-- Public ranking list (no personal information is stored).
drop policy if exists "PRA public can read ranking entries" on public.ranking_entries;
create policy "PRA public can read ranking entries"
    on public.ranking_entries for select to anon, authenticated
    using (true);

-- Anyone may submit a non-negative score. There is intentionally no update/delete policy.
drop policy if exists "PRA anyone can submit ranking entries" on public.ranking_entries;
create policy "PRA anyone can submit ranking entries"
    on public.ranking_entries for insert to anon, authenticated
    with check (
        total_payout is not null and total_payout >= 0
        and total_spins is not null and total_spins >= 0
    );

create index if not exists ranking_entries_payout_idx
    on public.ranking_entries (total_payout desc);
create index if not exists ranking_entries_created_at_idx
    on public.ranking_entries (created_at desc);

-- IMPORTANT: this is an open, self-reported leaderboard. Client-side scores can be forged.
-- Never add UPDATE/DELETE policies or expose a Supabase secret/service_role key in the app.
