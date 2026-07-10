"""
auth.py — Supabase Auth (GoTrue) wrapper for the SMCP dashboard
================================================================

Two-Increment Plan, Increment 1, step 7: real auth with two roles
(instructor / cadet), replacing the always-True login stub in
dashboard/app.py.

No public signup. Instructors provision accounts out-of-band:

    1. Supabase Dashboard -> Authentication -> Users -> Add user
       (set an email + temporary password; have the cadet change it,
       or share it directly for a small pilot cohort).
    2. In the SQL Editor, register their role:

           insert into profiles (id, role, display_name)
           values (
               (select id from auth.users where email = 'cadet@example.com'),
               'cadet',            -- or 'instructor'
               'Cadet Name'
           );

Everything here talks plain REST (GoTrue + PostgREST) with ``requests`` —
no supabase-py dependency, consistent with storage.py.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None


class AuthError(RuntimeError):
    pass


@dataclass
class AuthUser:
    id: str
    email: str
    access_token: str
    refresh_token: str
    role: str = "cadet"
    display_name: str = ""


def sign_in(supabase_url: str, supabase_key: str, email: str, password: str) -> AuthUser:
    """Authenticate against Supabase Auth (GoTrue) with email + password.

    Raises AuthError on any failure (bad credentials, network issue, no
    matching profiles row for the role, etc.) with a message safe to show
    to the user.
    """
    if requests is None:
        raise AuthError("The 'requests' package is required for login.")
    if not supabase_url or not supabase_key:
        raise AuthError("Supabase is not configured — cannot sign in.")

    url = f"{supabase_url.rstrip('/')}/auth/v1/token?grant_type=password"
    try:
        r = requests.post(
            url,
            headers={"apikey": supabase_key, "Content-Type": "application/json"},
            data=json.dumps({"email": email, "password": password}),
            timeout=10,
        )
    except Exception as exc:  # noqa: BLE001
        raise AuthError(f"Could not reach Supabase Auth: {exc}") from exc

    if r.status_code != 200:
        detail = ""
        try:
            detail = r.json().get("error_description") or r.json().get("msg") or ""
        except Exception:  # noqa: BLE001
            pass
        raise AuthError(detail or "Invalid email or password.")

    payload = r.json()
    access_token = payload.get("access_token", "")
    refresh_token = payload.get("refresh_token", "")
    user = payload.get("user") or {}
    user_id = user.get("id", "")
    user_email = user.get("email", email)

    role, display_name = get_profile(supabase_url, supabase_key, access_token, user_id)

    return AuthUser(
        id=user_id, email=user_email,
        access_token=access_token, refresh_token=refresh_token,
        role=role, display_name=display_name,
    )


def request_password_reset(supabase_url: str, supabase_key: str, email: str) -> None:
    """Send a Supabase Auth password-reset email. Raises AuthError on
    failure. Always treat this as best-effort in the UI — don't reveal
    whether the email exists (GoTrue itself returns 200 either way)."""
    if requests is None:
        raise AuthError("The 'requests' package is required for password reset.")
    if not supabase_url or not supabase_key:
        raise AuthError("Supabase is not configured.")

    url = f"{supabase_url.rstrip('/')}/auth/v1/recover"
    try:
        r = requests.post(
            url,
            headers={"apikey": supabase_key, "Content-Type": "application/json"},
            data=json.dumps({"email": email}),
            timeout=10,
        )
    except Exception as exc:  # noqa: BLE001
        raise AuthError(f"Could not reach Supabase Auth: {exc}") from exc

    if r.status_code not in (200, 204):
        raise AuthError("Could not send the reset email — try again shortly.")


def get_profile(supabase_url: str, supabase_key: str, access_token: str,
                 user_id: str) -> tuple[str, str]:
    """Fetch (role, display_name) for a signed-in user from the profiles
    table. Falls back to ('cadet', '') if no profile row exists yet —
    an instructor must have forgotten to insert one after account
    creation, so default to the least-privileged role rather than error.
    """
    if requests is None or not user_id:
        return "cadet", ""

    url = f"{supabase_url.rstrip('/')}/rest/v1/profiles?id=eq.{user_id}&select=role,display_name"
    try:
        r = requests.get(
            url,
            headers={
                "apikey": supabase_key,
                "Authorization": f"Bearer {access_token}",
            },
            timeout=10,
        )
    except Exception:  # noqa: BLE001
        return "cadet", ""

    if r.status_code not in (200, 206):
        return "cadet", ""
    rows = r.json()
    if not rows:
        return "cadet", ""
    row = rows[0]
    return row.get("role", "cadet"), row.get("display_name") or ""
