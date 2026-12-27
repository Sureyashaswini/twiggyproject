@echo off
cd /d "%~dp0"
if exist "..\.venv\Scripts\python.exe" (
    set PY="..\.venv\Scripts\python.exe"
) else if exist ".venv\Scripts\python.exe" (
    set PY=".venv\Scripts\python.exe"
) else (
    set PY=python
)
%PY% scripts\seed_demo.py
start "Twiggy API + MCP" %PY% -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
timeout /t 2 /nobreak >nul
%PY% -m streamlit run genie_ui.py --server.port 8501
