# La clave se solicita oculta y sólo se guarda en backend\.env.
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path $PSScriptRoot -Parent
$target = Join-Path $taskRoot 'backend\.env'
if (Test-Path $target) { throw 'Ya existe backend\.env. Edítalo localmente; este asistente no lo sobrescribe.' }
$confirmed = Read-Host 'Verificaste proyecto y modelo con audio/JSON en nivel gratuito, SIN facturacion? Escribe SI'
if ($confirmed -cne 'SI') { throw 'Configuración cancelada.' }
$model = Read-Host 'ID del modelo gratuito con audio/JSON (Enter: gemini-3.1-flash-lite)'
if (-not $model) { $model = 'gemini-3.1-flash-lite' }
if ($model -notmatch '^[A-Za-z0-9._/-]+$') { throw 'Modelo inválido.' }
$ffmpeg = Read-Host 'Ruta de ffmpeg.exe (Enter si ya esta en PATH)'
if (-not $ffmpeg) { $ffmpeg = 'ffmpeg' }
if ($ffmpeg -match '[\r\n"'']') { throw 'Ruta inválida.' }
$secret = Read-Host 'Gemini API key (no se mostrara)' -AsSecureString
$pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
 $key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
 if ($key -notmatch '^[A-Za-z0-9_-]{20,}$') { throw 'Formato de clave inválido.' }
 $content = @(
 'API_BASE_URL=http://127.0.0.1:8002',
 'CORS_ORIGINS=https://daddyleo23-max.github.io,http://localhost:8083,http://127.0.0.1:8083',
 'ALLOWED_UNIT_IDS=25',
 ('FFMPEG_PATH="' + $ffmpeg.Replace('\','/') + '"'),
 ('GEMINI_API_KEY=' + $key),
 ('GEMINI_MODEL=' + $model),
 'GROQ_API_KEY=', 'GROQ_CHAT_MODEL=', 'GROQ_STT_MODEL=whisper-large-v3-turbo',
 'PROVIDER_FREE_TIER_CONFIRMED=true'
 ) -join "`r`n"
 [IO.File]::WriteAllText($target,$content,(New-Object Text.UTF8Encoding($false)))
 # Acceso exclusivo para el usuario actual y SYSTEM, sin permisos heredados.
 & icacls.exe $target /inheritance:r /grant:r (([Security.Principal.WindowsIdentity]::GetCurrent().Name) + ':(F)') '*S-1-5-18:(F)' | Out-Null
 if ($LASTEXITCODE -ne 0) { throw 'No se pudo restringir el .env; revisa permisos antes de continuar.' }
 Write-Host 'Configuración privada guardada. No se hizo ninguna llamada al proveedor.'
} finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer); $key=$null; $content=$null; $secret.Dispose() }
