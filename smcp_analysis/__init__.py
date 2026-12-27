"""
smcp_analysis — standalone SMCP compliance analysis package
============================================================

Increment 1, step 1 of the Two-Increment Plan
(SMCP_Dashboard_TwoIncrement_Plan.md): the evaluated detection engine,
extracted from the Streamlit app so it can be imported and unit-tested
independently of any UI. Article I's precision/recall measurement runs
against THIS package.

Contents
--------
checker  — the rule-based engine (moved verbatim from
           dashboard/analysis/smcp_checker.py; that file is now a
           backward-compatible shim importing from here).
storage  — session persistence: Supabase Postgres (EU) when configured,
           local SQLite fallback otherwise. No Streamlit dependency.

Usage
-----
    from smcp_analysis import RULES, analyse_utterances
    from smcp_analysis.storage import SessionStore
"""

from .checker import RULES, analyse_utterances  # noqa: F401

__version__ = "0.1.0"
