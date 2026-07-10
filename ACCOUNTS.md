# SMCP Dashboard — Creating instructor / cadet accounts

Increment 1, step 7. No public signup — every account is provisioned by an
instructor. Two steps per person, ~1 minute each.

## 1. Create the Supabase Auth user

1. Open your project at https://supabase.com/dashboard
2. **Authentication → Users → Add user**
3. Enter their email and a temporary password (share it with them directly,
   or have them use "Forgot password" on first login — GoTrue supports
   password reset out of the box even though this app's login screen
   doesn't have a reset link yet).
4. Click **Create user**.

## 2. Register their role

Open the **SQL Editor** and run, filling in the email and role
(`'instructor'` or `'cadet'`):

```sql
insert into profiles (id, role, display_name)
values (
    (select id from auth.users where email = 'cadet.email@example.com'),
    'cadet',                 -- or 'instructor'
    'Cadet Display Name'     -- shown in the app's "Signed in as" line
)
on conflict (id) do update
    set role = excluded.role,
        display_name = excluded.display_name;
```

That's it — they can now sign in at the app's login screen. If you skip
step 2, the app treats them as a `cadet` by default (least-privileged
fallback — see `smcp_analysis/auth.py:get_profile`).

## Bulk-creating a class roster

For a whole cohort, repeat step 1 per student (Supabase Auth has no bulk
CSV import in the dashboard), then run one multi-row insert for step 2:

```sql
insert into profiles (id, role, display_name)
select id, 'cadet', email
from auth.users
where email in (
    'cadet1@example.com',
    'cadet2@example.com',
    'cadet3@example.com'
)
on conflict (id) do nothing;
```

## What each role sees

| | Cadet | Instructor |
|---|---|---|
| Analyze a transcript | ✅ | ✅ |
| Session History | own sessions only | every session (all cadets) |
| Enforced by | Postgres RLS (`auth.uid() = user_id`) | `is_instructor()` — see `supabase_schema.sql` |

## Checking who has which role

```sql
select u.email, p.role, p.display_name
from auth.users u
left join profiles p on p.id = u.id
order by p.role, u.email;
```

A `null` role means step 2 was never run for that user (they default to
cadet in the app, but have no profiles row — worth fixing so this query
stays a reliable roster).
