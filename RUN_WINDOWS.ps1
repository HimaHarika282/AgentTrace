$ErrorActionPreference = "Stop"
Write-Host "Open two PowerShell windows. This script starts backend only."
Set-Location "$PSScriptRoot\backend"
if (!(Test-Path ".venv")) { py -3.11 -m venv .venv }
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
if (!(Test-Path ".env")) { Copy-Item ".env.example" ".env"; Write-Host "Edit backend\.env with your API keys, then rerun." ; exit }
uvicorn app.main:app --reload --port 8000
