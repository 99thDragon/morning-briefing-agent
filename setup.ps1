# Recreates the virtual environment. Run this after renaming/moving the
# project folder (Windows venvs hardcode their path and break on rename).
#
# Usage: right-click -> Run with PowerShell, or in a terminal:
#   powershell -ExecutionPolicy Bypass -File setup.ps1

Set-Location $PSScriptRoot

if (Test-Path ".venv") {
    Write-Host "Removing old virtual environment..."
    Remove-Item -Recurse -Force ".venv"
}

Write-Host "Creating new virtual environment..."
python -m venv .venv

Write-Host "Installing dependencies (this takes a minute)..."
& ".venv\Scripts\python.exe" -m pip install -r requirements.txt --quiet

Write-Host ""
Write-Host "Done. Activate with:  .venv\Scripts\activate"
Write-Host "Then test with:       python test_model.py"
