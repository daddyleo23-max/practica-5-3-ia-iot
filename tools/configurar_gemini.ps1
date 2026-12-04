# La clave se solicita oculta y solo se guarda en backend\.env.
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path $PSScriptRoot -Parent
$target = Join-Path $taskRoot 'backend\.env'
if (Test-Path $target) { throw 'Ya existe backend\.env. Editalo localmente; este asistente no lo sobrescribe.' }
$confirmed = Read-Host 'Verificaste proyecto y modelo con audio/JSON en nivel gratuito, SIN facturacion? Escribe SI'
if ($confirmed.Trim() -ine 'SI') { throw 'Configuracion cancelada.' }
$model = Read-Host 'ID del modelo gratuito con audio/JSON (Enter: gemini-3.1-flash-lite)'
if (-not $model) { $model = 'gemini-3.1-flash-lite' }
if ($model -notmatch '^[A-Za-z0-9._/-]+$') { throw 'Modelo invalido.' }
$ffmpeg = Read-Host 'Ruta de ffmpeg.exe (Enter si ya esta en PATH)'
if (-not $ffmpeg) { $ffmpeg = 'ffmpeg' }
if ($ffmpeg -match '[\r\n"'']') { throw 'Ruta invalida.' }
$secret = Read-Host 'Gemini API key (no se mostrara)' -AsSecureString
$pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
 # Tratar la credencial como opaca: Google valida su formato real.
 # Quitar unicamente espacios y marcas invisibles en los extremos del portapapeles.
 $key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer).Trim().Trim([char[]]@(0xFEFF,0x200B)).Trim()
 if ($key.Length -lt 20 -or $key.Length -gt 4096) { throw 'La clave copiada esta vacia, incompleta o excede el limite. Usa Copiar clave en AI Studio.' }
 if ($key -match '[^\x21-\x7E]') { throw 'La clave contiene espacios internos o caracteres invisibles. Copia de nuevo la clave completa; no compartas su contenido.' }
 if ($key -match '^\*+$' -or $key -match '^\.{3}' -or $key -match '^"|"$') { throw 'Se copio una representacion oculta/abreviada o con comillas. Usa el boton Copiar clave completa de AI Studio.' }
 # Escapar el valor para dotenv sin interpretar $, #, comillas o barras.
 $dotenvKey = $key.Replace('\','\\').Replace("'","\'")
 $content = @(
 'API_BASE_URL=http://127.0.0.1:8002',
 'CORS_ORIGINS=https://daddyleo23-max.github.io,http://localhost:8083,http://127.0.0.1:8083',
 'ALLOWED_UNIT_IDS=25',
 ('FFMPEG_PATH="' + $ffmpeg.Replace('\','/') + '"'),
 ("GEMINI_API_KEY='" + $dotenvKey + "'"),
 ('GEMINI_MODEL=' + $model),
 'GROQ_API_KEY=', 'GROQ_CHAT_MODEL=', 'GROQ_STT_MODEL=whisper-large-v3-turbo',
 'PROVIDER_FREE_TIER_CONFIRMED=true'
 ) -join "`r`n"
 [IO.File]::WriteAllText($target,$content,(New-Object Text.UTF8Encoding($false)))
 # Acceso exclusivo para el usuario actual y SYSTEM, sin permisos heredados.
 & icacls.exe $target /inheritance:r /grant:r (([Security.Principal.WindowsIdentity]::GetCurrent().Name) + ':(F)') '*S-1-5-18:(F)' | Out-Null
 if ($LASTEXITCODE -ne 0) { throw 'No se pudo restringir el .env; revisa permisos antes de continuar.' }
 Write-Host 'Configuracion privada guardada. No se hizo ninguna llamada al proveedor.'
} finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer); $key=$null; $content=$null; $dotenvKey=$null; $secret.Dispose() }
