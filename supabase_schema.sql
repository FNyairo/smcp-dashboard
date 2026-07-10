-- ═══════════════════════════════════════════════════════════════════════
-- SMCP Dashboard — Supabase schema (Increment 1, step 6)
-- Run once in the Supabase SQL Editor of your EU-region project.
-- ═══════════════════════════════════════════════════════════════════════

create table if not exists smcp_sessions (
    id               uuid primary key default gen_random_uuid(),
    created_at       timestamptz not null default now(),
    source           text,            -- 'typed' | 'audio_sample' | 'csv'
    operator_id      text,            -- pseudonymized (one-way hash), never raw identity
    transcript       text,
    total_utterances integer,
    compliance_rate  numeric,
    violation_counts jsonb,           -- {"V1.1": 2, "V2.1": 1, ...}
    violations       jsonb,           -- full violation records
    engine_version   text
);

-- The table above already existed from the step-6 run, so "create table if
-- not exists" was a no-op and never added user_id — add it explicitly so
-- this script is safe to re-run whether the table is brand new or not.
alter table smcp_sessions
    add column if not exists user_id uuid references auth.users(id);

-- Increment 1, step 8 — the full dashboard (dashboard/app.py) builds a much
-- richer derived session_data dict (KPI_SUMMARY, DOMAIN_SCORES, HEATMAP_DATA,
-- SCORECARD, TRAINING_PLAN, ...) than the MVP's 3-variable summary, and
-- addresses each session by its own app-generated id (e.g. "SES-U1234"), not
-- Supabase's row uuid. `payload` stores that whole dict; `app_session_id`
-- lets the dashboard look sessions up the way its UI already expects.
alter table smcp_sessions
    add column if not exists payload jsonb;
alter table smcp_sessions
    add column if not exists app_session_id text;

create index if not exists smcp_sessions_app_session_id_idx
    on smcp_sessions (app_session_id);

create index if not exists smcp_sessions_created_at_idx
    on smcp_sessions (created_at desc);

create index if not exists smcp_sessions_user_id_idx
    on smcp_sessions (user_id);

-- ═══════════════════════════════════════════════════════════════════════
-- Increment 1, step 7 — auth / RBAC (instructor / cadet)
-- ═══════════════════════════════════════════════════════════════════════
-- No public signup: instructors provision accounts by creating the user in
-- Supabase Auth (Dashboard → Authentication → Users → Add user) and then
-- inserting the matching profiles row below. See README / app docstring
-- for the exact snippet.

create table if not exists profiles (
    id           uuid primary key references auth.users(id) on delete cascade,
    role         text not null default 'cadet' check (role in ('instructor', 'cadet')),
    display_name text,
    created_at   timestamptz not null default now()
);

alter table profiles enable row level security;

drop policy if exists "select own profile" on profiles;
create policy "select own profile" on profiles
    for select to authenticated using (auth.uid() = id);

-- security definer so a cadet's RLS-restricted read of their own profiles
-- row doesn't recurse; this is the only way policies below can check role.
create or replace function public.is_instructor()
returns boolean
language sql
security definer
set search_path = public
as $$
    select exists (
        select 1 from public.profiles
        where id = auth.uid() and role = 'instructor'
    );
$$;

-- Replace the MVP's permissive anon policies with real per-user RBAC:
-- cadets can insert/read only their own sessions; instructors read all.
alter table smcp_sessions enable row level security;

drop policy if exists "mvp anon insert" on smcp_sessions;
drop policy if exists "mvp anon select" on smcp_sessions;

drop policy if exists "insert own session" on smcp_sessions;
create policy "insert own session" on smcp_sessions
    for insert to authenticated with check (auth.uid() = user_id);

drop policy if exists "select own or instructor" on smcp_sessions;
create policy "select own or instructor" on smcp_sessions
    for select to authenticated
    using (auth.uid() = user_id or public.is_instructor());

-- Lets the dashboard's sidebar "Remove this session" button work — scoped
-- to your own sessions only, regardless of role (instructors don't get to
-- delete a cadet's history by default; that's a deliberate safety choice).
drop policy if exists "delete own session" on smcp_sessions;
create policy "delete own session" on smcp_sessions
    for delete to authenticated using (auth.uid() = user_id);
