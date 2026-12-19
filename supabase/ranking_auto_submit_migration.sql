-- PRA 0.3.7: anonymous automatic ranking submission.
-- Run once in Supabase SQL Editor after the earlier 0.3.6 migration.
-- The previous rows only contain payout/total spins and cannot supply the
-- requested rush-hit count. The owner approved restarting the ranking cleanly.

-- Remove legacy records so every visible row has the complete new field set.
TRUNCATE TABLE public.ranking_entries;

ALTER TABLE public.ranking_entries
    ADD COLUMN IF NOT EXISTS submission_id text;

ALTER TABLE public.ranking_entries
    ADD COLUMN IF NOT EXISTS rush_hits integer NOT NULL DEFAULT 0;

-- Idempotent automatic submission: one row per completed play session.
CREATE UNIQUE INDEX IF NOT EXISTS ranking_entries_submission_id_uidx
    ON public.ranking_entries (submission_id)
    WHERE submission_id IS NOT NULL;

ALTER TABLE public.ranking_entries ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.ranking_entries FROM anon, authenticated;
GRANT SELECT, INSERT ON TABLE public.ranking_entries TO anon, authenticated;

DROP POLICY IF EXISTS "PRA public can read ranking entries" ON public.ranking_entries;
CREATE POLICY "PRA public can read ranking entries"
    ON public.ranking_entries FOR SELECT TO anon, authenticated
    USING (true);

DROP POLICY IF EXISTS "PRA anyone can submit ranking entries" ON public.ranking_entries;
DROP POLICY IF EXISTS "PRA anyone can submit ranking entries v2" ON public.ranking_entries;
CREATE POLICY "PRA anyone can submit ranking entries v2"
    ON public.ranking_entries FOR INSERT TO anon, authenticated
    WITH CHECK (
        total_payout IS NOT NULL AND total_payout >= 0
        AND total_spins IS NOT NULL AND total_spins >= 0
        AND rush_hits IS NOT NULL AND rush_hits >= 0
        AND submission_id IS NOT NULL AND length(submission_id) BETWEEN 1 AND 100
    );

CREATE INDEX IF NOT EXISTS ranking_entries_payout_idx
    ON public.ranking_entries (total_payout DESC);
CREATE INDEX IF NOT EXISTS ranking_entries_created_at_idx
    ON public.ranking_entries (created_at DESC);

-- Public anonymous submissions are self-reported; never expose a secret/service_role key.
