-- PACHI RUSH ARENA: public, verified leaderboard read model.
-- Do not allow client-side game results to be inserted as verified records.
create table if not exists public.rankings (
    id uuid primary key default gen_random_uuid(),
    total_payout bigint not null check (total_payout >= 0),
    initial_spins integer not null check (initial_spins >= 1),
    rush_hits integer not null check (rush_hits >= 0),
    played_at timestamptz not null default now(),
    verification_status text not null default 'pending'
        check (verification_status in ('pending', 'verified', 'rejected')),
    created_at timestamptz not null default now()
);

-- Older pre-release tables may already exist. These columns are intentionally
-- nullable for legacy rows: do not fabricate missing play statistics. Such
-- rows are skipped in the public list until reviewed and corrected by an admin.
alter table public.rankings add column if not exists initial_spins integer;
alter table public.rankings add column if not exists rush_hits integer;
alter table public.rankings add column if not exists played_at timestamptz;

-- Existing release tables may carry a display_name column; it is deliberately
-- not selected by the app and is not required by this new schema.

alter table public.rankings enable row level security;
revoke all on table public.rankings from anon, authenticated;
grant select on table public.rankings to anon, authenticated;

drop policy if exists "Public can read verified PRA rankings" on public.rankings;
create policy "Public can read verified PRA rankings"
    on public.rankings for select to anon, authenticated
    using (verification_status = 'verified');

create index if not exists rankings_verified_payout_date_idx
    on public.rankings (total_payout desc, played_at asc, id asc)
    where verification_status = 'verified';

-- No INSERT/UPDATE/DELETE policy is created. Manage verified rows only from a
-- trusted server/admin workflow. Never put service_role credentials in a client.
