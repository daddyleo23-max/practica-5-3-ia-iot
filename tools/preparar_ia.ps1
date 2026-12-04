# Sólo crea el entorno de la práctica 5.3.
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path $PSScriptRoot -Parent
$existingPython = 'C:\practica_2_6_iot\.venv\Scripts\python.exe'
if (-not (Test-Path $existingPython)) { throw 'No se encontró Python 3.12 del servidor; ajusta existingPython.' }
$venv = Join-Path $taskRoot '.venv'
if (-not (Test-Path $venv)) { & $existingPython -m venv $venv; if ($LASTEXITCODE -ne 0) { throw 'Falló venv.' } }
$python = Join-Path $venv 'Scripts\python.exe'
& $python -m pip install -r (Join-Path $taskRoot 'backend\requirements.lock.txt')
if ($LASTEXITCODE -ne 0) { throw 'Falló la instalación. No se modificaron servicios.' }
Write-Host 'Entorno 5.3 listo. FFmpeg incluido con imageio-ffmpeg; no cambies el PATH del servidor.'
