# Ejecutar desde PowerShell. No modifica el backend comercial ni Caddy.
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path $PSScriptRoot -Parent
$python = Join-Path $taskRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Primero ejecuta tools\preparar_ia.ps1.' }
if (-not (Test-Path (Join-Path $taskRoot 'backend\.env'))) { throw 'Primero ejecuta tools\configurar_gemini.ps1.' }
Set-Location (Join-Path $taskRoot 'backend')
Write-Host 'IA 5.3: http://127.0.0.1:8001/voice/docs. Mantener esta ventana abierta.'
& $python -m uvicorn main:app --host 127.0.0.1 --port 8001 --no-access-log
