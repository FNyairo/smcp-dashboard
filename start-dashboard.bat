@echo off
setlocal
cd /d "%~dp0"
title SMCP dashboard
set "PY=.venv-dashboard\Scripts\python.exe"
if exist ".venv-dashboard\installed" goto ready
echo First start: setting up. This can take a few minutes.
if not exist "%PY%" (
  py -3 -m venv .venv-dashboard 2>nul || python -m venv .venv-dashboard
)
if not exist "%PY%" (
  echo Python was not found. Install it from python.org, then start this file again.
  pause
  exit /b 1
)
"%PY%" -m pip install --quiet --disable-pip-version-check -r dashboard\requirements.txt
if errorlevel 1 (
  echo The setup did not finish. Check the internet connection and the message above.
  pause
  exit /b 1
)
type nul > ".venv-dashboard\installed"

:ready
echo The dashboard opens at http://localhost:8501. Close this window to stop it.
"%PY%" -m streamlit run dashboard\app.py --server.address localhost --server.headless false --server.showEmailPrompt false --browser.gatherUsageStats false
pause
