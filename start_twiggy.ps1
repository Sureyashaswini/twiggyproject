# Launch Twiggy Genie backend (FastAPI + /mcp) and Streamlit UI on Windows
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$Py = if (Test-Path "$Root\..\.venv\Scripts\python.exe") { "$Root\..\.venv\Scripts\python.exe" } elseif (Test-Path "$Root\.venv\Scripts\python.exe") { "$Root\.venv\Scripts\python.exe" } else { "python" }

Write-Host "Ensuring demo database is seeded..." -ForegroundColor Cyan
& $Py scripts/seed_demo.py | Out-Null

Write-Host "Starting FastAPI + MCP server on http://127.0.0.1:8000 (MCP at /mcp)..." -ForegroundColor Green
Start-Process -FilePath $Py -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload" -WorkingDirectory $Root

Start-Sleep -Seconds 2
Write-Host "Starting Streamlit UI on http://127.0.0.1:8501 ..." -ForegroundColor Green
& $Py -m streamlit run genie_ui.py --server.port 8501
