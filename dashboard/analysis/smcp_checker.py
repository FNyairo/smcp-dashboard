"""
smcp_checker.py — BACKWARD-COMPATIBILITY SHIM
=============================================

The real engine now lives in the standalone package
``smcp_analysis/checker.py`` at the project root (Two-Increment Plan,
Increment 1, step 1: analysis layer extracted from the UI so Article I's
precision/recall can be measured against it in isolation).

This shim keeps every existing import working unchanged:

    dashboard/app.py            sys.path-imports this module
    dashboard/eval_harness*.py  import smcp_checker
    mvp/app.py                  imports from the package directly

Do not add rules here — edit smcp_analysis/checker.py instead.
"""

import sys
from pathlib import Path

# Project root = two levels up from dashboard/analysis/
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from smcp_analysis.checker import (  # noqa: E402, F401
    RULES,
    analyse_utterances,
    _parse_ts,
)
