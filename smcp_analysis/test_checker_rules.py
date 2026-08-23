"""
test_checker_rules.py — regression tests for the 2026-07-27 rule-noise fixes.

Deliberately narrow: these lock in the *polarity* and *lexicon scope* of the
two rules corrected on 2026-07-27 (V2.7, V4.2), because both had been wrong in
ways that a passing app and a plausible-looking dashboard did not reveal. The
engine had to be scored against the gold corpus to notice.

Run (Windows/PowerShell — `python3` is a Microsoft Store alias stub there and
will not work; use `python` or the `py` launcher):
      python -m pytest smcp_analysis\test_checker_rules.py -q
      python smcp_analysis\test_checker_rules.py       # no pytest needed

Run (macOS/Linux):
      python3 -m pytest smcp_analysis/test_checker_rules.py -q
      python3 smcp_analysis/test_checker_rules.py      # no pytest needed

Convention reminder: every `check` returns True for COMPLIANT, False for a
VIOLATION. Getting that backwards is exactly the bug these tests guard.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from smcp_analysis import checker  # noqa: E402


def _check_for(rule_id):
    for rule in checker.RULES:
        if rule["variable_id"] == rule_id:
            return rule["check"]
    raise AssertionError(f"rule {rule_id} missing from RULES table")


# ── V2.7 — modal verbs are DISCOURAGED: violation when PRESENT ───────────────

def test_v27_flags_modal_verbs_as_violations():
    check = _check_for("V2.7")
    for text in [
        "You may contact the pilots on this same channel.",
        "Your berth is occupied, so you have to drop anchor.",
        "I will check your position before you drop your anchor.",
        "The pilot will give you further information.",
        "You should call West coast VTS.",
        "Could you give me your pilot exemption number?",
    ]:
        assert check(text) is False, f"expected violation, got compliant: {text!r}"


def test_v27_passes_direct_phrasing():
    check = _check_for("V2.7")
    for text in [
        "Contact the pilots on channel six seven.",
        "Vessel. Station VTS. Proceed to the pilot boarding ground.",
        "Pilotage confirmed at one five three zero.",
    ]:
        assert check(text) is True, f"expected compliant, got violation: {text!r}"


def test_v27_polarity_is_not_inverted():
    """The original bug: absence of a marker was flagged instead of presence.

    A bare acknowledgement contains no modal and must NOT be a violation.
    """
    assert _check_for("V2.7")("Vessel. Station VTS. Good morning.") is True


def test_v27_has_no_word_count_guard():
    """A short modal-bearing turn must still be caught (guard was removed)."""
    assert _check_for("V2.7")("You may proceed.") is False


# ── V4.2 — colloquialisms AND politeness forms are both violations ──────────

def test_v42_flags_politeness_forms():
    check = _check_for("V4.2")
    for text in [
        "Please call me back before you drop anchor.",
        "Thank you for your pilot exemption number.",
        "Vessel. Station VTS. Good morning.",
        "Welcome to the VTS area.",
        "Thanks, Station VTS.",
    ]:
        assert check(text) is False, f"expected violation, got compliant: {text!r}"


def test_v42_still_flags_colloquialisms():
    check = _check_for("V4.2")
    for text in [
        "Okay. That's well understood.",
        "Yeah, Vessel soon entering the area.",
        "Roger that, Station VTS.",
        "Copy that.",
    ]:
        assert check(text) is False, f"expected violation, got compliant: {text!r}"


def test_v42_passes_clean_smcp():
    check = _check_for("V4.2")
    for text in [
        "Vessel. Station VTS. Proceed to berth number four.",
        "Information: outbound vessel departing at two two zero zero.",
        "Pilotage confirmed. Stand by on channel six seven.",
    ]:
        assert check(text) is True, f"expected compliant, got violation: {text!r}"


# ── guard against silent theme/metadata drift ───────────────────────────────

def test_v27_theme_matches_wp44_annex_71():
    """'Modal verbs' is Theme 4 (Unrecommended Practices) item 16 in WP4.4."""
    rule = next(r for r in checker.RULES if r["variable_id"] == "V2.7")
    assert rule["theme"] == "Unrecommended Practices"


def test_rule_table_still_has_eleven_rules():
    assert len(checker.RULES) == 11


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS  {name}")
            except AssertionError as exc:
                failures += 1
                print(f"FAIL  {name}: {exc}")
    print(f"\n{failures} failure(s)")
    sys.exit(1 if failures else 0)
