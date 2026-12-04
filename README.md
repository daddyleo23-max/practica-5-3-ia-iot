# Práctica 5.3 · Voz e IA para el montacargas IoT

Aplicación independiente: audio en español → Gemini o Groq → propuesta JSON validada → revisión y confirmación humana → API comercial existente → evento WSS. Inicia en LOCAL, desarmada. **Sólo unidad 25 de software; mantener desconectados vehículo y puente.** No se modifican CONTROL, 5.1, 5.2, las 21 APIs ni RDS.

Autor: León Hernández Iran Pascual.

## Estado verificable

Verificación local del 4 de diciembre de 2026: **44 pruebas Python y 15 JavaScript superadas**; sin llamadas IA reales ni movimientos AWS.

La implementación incluye frontend, ambos adaptadores IA, validación de audio, servicio auxiliar, scripts de instalación y pruebas sintéticas. La demostración local usa datos sintéticos y está identificada como tal. **Quedan pendientes la clave privada, instalación en EC2, voz real con proveedor gratuito y la secuencia REST/WSS real de esta práctica.** No presentar esos pasos como ya comprobados. Consultar [matriz de pruebas](docs/PRUEBAS.md).

## Arquitectura

```mermaid
flowchart LR
 A[Micrófono o texto de prueba] --> B[AudioManager / AIClient]
 B -->|HTTPS + Bearer| C[FastAPI auxiliar 8001]
 C -->|Verificar sesión y catálogo GET| D[API comercial 8002]
 C --> E[Gemini audio o Groq Whisper + chat]
 E --> C
 C -->|JSON validado| F[Propuesta en navegador]
 F -->|Confirmación explícita| G[CommandController]
 G -->|POST movimiento y STOP| D
 D --> H[RDS existente]
 D -->|WSS autenticado| I[App y monitor externo]
```

La IA no ejecuta rutas ni movimientos. El auxiliar sólo consulta identidad y catálogo, interpreta y valida. El frontend adapta nombres a los `id_comando` actuales; no codifica IDs de ejemplo. La reserva comercial sigue siendo necesaria para escribir movimientos, pero un observador WSS no necesita reservar para ver eventos autorizados.

Módulos: `audio-manager` captura y libera micrófono; `ai-client` envía FormData; `command-controller` valida, caduca y arbitra; `api-client` centraliza contratos REST; `ws-client` autentica los dos canales; `ui` representa con `textContent`. Python separa `media`, `schemas`, `providers` y `main`. Las dependencias del controlador se inyectan para poder probarlo sin AWS.

## Frases adaptadas al vehículo

| Ejemplo | Nombre real esperado | Comportamiento |
| --- | --- | --- |
| Avanza un poco | ADELANTE | Pulso confirmado de 500–1000 ms y STOP |
| Retrocede | ATRAS | Pulso y STOP |
| Gira a la izquierda | GIRAR_IZQUIERDA | Pulso y STOP |
| Gira a la derecha | GIRAR_DERECHA | Pulso y STOP |
| Levanta la horquilla | SUBIR_HORQUILLA | Pulso y STOP |
| Baja la horquilla | BAJAR_HORQUILLA | Pulso y STOP |
| Toca la bocina | SONIDO | Claxon, según catálogo comercial |
| Cambia la velocidad | VELOCIDAD | Un cambio confirmado |
| Detente | DETENER | También disponible directamente, sin IA |

Luces y sonido largo no se proponen. «No avances», «quizás avanza», «avanza y gira», funciones ajenas y distancias físicas se rechazan. El filtro local es deliberadamente conservador: no acepta todo el español natural posible. La precisión/acento/ruido se debe medir con grabaciones reales; no se inventa un porcentaje de precisión. En Gemini la transcripción depende del modelo; en Groq se conserva la transcripción de Whisper antes de validar la intención del chat.

## Ejecutar localmente

Python 3.12 y Node 22 para pruebas. El frontend no requiere compilación ni paquetes npm.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
node --test tests/*.test.js
python3 -m http.server 8083 --bind 127.0.0.1 --directory frontend
```

Abrir http://localhost:8083. Los ejemplos sintéticos no requieren AWS ni clave. El micrófono exige HTTPS o localhost y permiso del usuario. Chrome de escritorio y Chrome Android son los navegadores objetivo; Safari/Brave pueden exigir permisos o formatos distintos. Se comprueba el MIME con `MediaRecorder.isTypeSupported`; si no hay captura compatible se ofrece texto de prueba.

## Preparar Gemini gratuito

1. Entrar a [AI Studio / claves](https://aistudio.google.com/apikey) y seleccionar un proyecto **Free tier sin facturación**. La suscripción de Gemini/almacenamiento no reemplaza esta clave. No activar pagos para esta práctica.
2. Consultar [precios](https://ai.google.dev/gemini-api/docs/pricing) y [audio](https://ai.google.dev/gemini-api/docs/audio). Elegir un modelo que **en tu cuenta** confirme entrada de audio, salida JSON y entrada/salida gratuitas. El listado cambia; no se presupone un modelo disponible ni cuota ilimitada. Guardar su ID exacto. A la fecha de implementación, la documentación lista `gemini-3.1-flash-lite` con audio, JSON y nivel gratuito; el asistente lo ofrece por defecto, sujeto a la cuota de tu proyecto.
3. Guardar `GEMINI_API_KEY`, `GEMINI_MODEL` y `PROVIDER_FREE_TIER_CONFIRMED=true` únicamente en `backend/.env` del servidor. No subir `.env`, no pegar claves en el navegador/chat ni compartirlas con el profesor. La clave del comprador es distinta de la clave IA.
4. Si aparece 429, esperar o probar otro proveedor ya configurado expresamente en Free Plan. El sistema no habilita facturación ni hace reintentos automáticos de interpretación.

## Preparar Groq gratuito (alternativa)

Crear clave en [Groq](https://console.groq.com/keys) con Free Plan. Consultar [Whisper](https://console.groq.com/docs/speech-to-text), [modelos](https://console.groq.com/docs/models), [JSON](https://console.groq.com/docs/structured-outputs) y [límites](https://console.groq.com/docs/rate-limits). Configurar `GROQ_API_KEY`, `GROQ_STT_MODEL=whisper-large-v3-turbo` y un `GROQ_CHAT_MODEL` con JSON y cuota gratuita confirmada en esa cuenta. No contratar Developer. Ambos adaptadores están implementados; para la prueba real basta comenzar con el proveedor elegido, registrando cuál fue probado.

## Instalación en el Windows EC2 existente

No detener el backend 4.3 para instalar el auxiliar. Antes deben estar disponibles RDS y el backend comercial. Copiar esta carpeta a **`C:\practica_5_3_ia`**. No copiar `.venv` de Linux: el script crea una independiente Windows.

```powershell
cd C:\practica_5_3_ia
& .\tools\preparar_ia.ps1
& .\tools\configurar_gemini.ps1
& .\tools\iniciar_ia.ps1
```

El asistente solicita la clave **oculta**, el ID del modelo y confirmación de Free tier. No sobrescribe un `.env` existente y restringe el archivo al usuario actual y SYSTEM. Si no se da una ruta de FFmpeg, se usa el binario de `imageio-ffmpeg` instalado desde PyPI; no necesita modificar el PATH. La instalación usa `backend/requirements.lock.txt` con versiones fijadas y un entorno independiente. Los SDKs y la conversión consumen recursos propios del auxiliar, no del entorno comercial. Mantener abierta la ventana del auxiliar. No abrir 8001 en los grupos de seguridad.

En otra ventana comprobar:

```powershell
Invoke-RestMethod 'http://127.0.0.1:8001/voice/health'
# Ver el cambio propuesto de Caddy, todavía sin aplicarlo:
& C:\practica_5_3_ia\.venv\Scripts\python.exe C:\practica_5_3_ia\tools\publicar_proxy.py
# Con el auxiliar funcionando, validar, respaldar y recargar:
& C:\practica_5_3_ia\.venv\Scripts\python.exe C:\practica_5_3_ia\tools\publicar_proxy.py --aplicar
Invoke-RestMethod 'https://34.194.45.28/voice/health'
Invoke-RestMethod 'https://34.194.45.28/health/db'
```

El helper sólo acepta el Caddyfile simple conocido, preserva el proxy comercial 8002, añade `/voice/*` a 8001, valida antes de escribir y respalda el original. Si la estructura difiere, se detiene para revisión. No ejecutar un segundo `caddy run` si ya está funcionando. Swagger auxiliar: `https://34.194.45.28/voice/docs` (se usa esta ruta para no ocupar `/docs` comercial).

`/voice/health` confirma configuración, **no** acceso al modelo, cuota ni interpretación real. La prueba real se hace iniciando sesión en la aplicación y enviando audio/texto al auxiliar; el token comercial se obtiene en `/auth/login` y Swagger auxiliar lo recibe en Authorize. No exponer una API IA anónima ni compartir la clave Gemini.

## Contratos reutilizados

Base HTTPS `https://34.194.45.28`; Bearer de sesión salvo diagnósticos y login.

| Método / ruta | Entrada / propósito | Respuesta esperada |
| --- | --- | --- |
| POST /auth/login | `{correo,password}` | access_token y usuario |
| GET /auth/me | Bearer; identidad auxiliar | usuario.id_usuario |
| GET /mis-vehiculos | Unidades autorizadas | vehiculos |
| GET /vehiculos/25/comandos | Catálogo autorizado | comandos |
| POST /vehiculos/25/control/reservar | Reservar sin hardware | HTTP 201, id_control |
| POST /vehiculos/25/movimientos | `{id_comando}` | HTTP 201; no confirma ejecución física |
| POST /control/{id_control}/cerrar | Cerrar reserva | Estado HTTP documentado por API |
| POST /auth/logout | Invalidar sesión | Estado HTTP comercial |
| GET /health/db | Diagnóstico RDS | conectado, base_datos, version_mysql |
| POST /voice/interpret (auxiliar) | multipart audio **o** texto, proveedor, id_vehiculo + Bearer | propuesta, proveedor, entrada, latencia_ms, duracion_audio_s |

Propuesta: `{valido:bool,transcripcion:str,codigo:str|null,duracion_ms:int}`. Rechazo: `valido=false`, código null y duración 0. Tipos estrictos, sin campos extra. El auxiliar responde 401 sesión inválida, 403 unidad/catálogo no autorizado, 413 tamaño, 422 contenido/propuesta, 429 límite, 502 proveedor/contrato, 503 configuración/upstream y 504 timeout.

WSS observación `wss://34.194.45.28/ws/vehiculos/25`; primer mensaje `{"tipo":"autenticar","token":"SESION"}` y esperar `estado_inicial`. WSS de reserva `/ws/control/{id_control}`, mismo mensaje y esperar `control_autorizado`; renovar cada 10 s y comprobar respuesta. El token sólo permanece en memoria. No se ejecuta el estado inicial.

Monitor de consola independiente: `python tools/escuchar_eventos.py --unidad 25`. Sólo observa, no reserva ni mueve. Comparar unidad, nombre/código, ID, tipo y timestamp con la escritura REST. Dos conexiones observadoras pueden ver eventos autorizados; sólo una reserva controla.

## Medidas y límites

- Grabación manual de hasta 7.8 s en frontend, límite duro de audio decodificado 8 s/2 MB en servidor. Se verifica contenido con FFmpeg, no sólo la extensión o metadatos del navegador. PCM mono 16 kHz en memoria; rechazo de silencio RMS bajo. No se archiva audio; el parser multipart puede usar almacenamiento temporal que se cierra al terminar.
- Dos interpretaciones concurrentes y seis por minuto/usuario **por proceso**. Mantener un worker. Para varias instancias se necesitaría un limitador compartido. La disponibilidad gratuita la determina el proveedor, no esta bandera de configuración.
- Consentimiento explícito para enviar voz/texto a Google o Groq. La política de conservación del proveedor es externa; no afirmar que nadie conserva datos. No registrar audio ni transcripción en archivos o bitácora exportada.
- Una confirmación consume una propuesta de máximo 30 s; nunca se autoejecuta. LOCAL sólo simula. Un POST aceptado se termina con STOP tras el pulso; la latencia REST puede prolongar el intervalo observado. No es control físico en tiempo real.
- STOP/Escape evita IA. Cancelar, cambiar proveedor/modo, perder WSS, ocultar página o perder red invalida propuestas; una respuesta tardía no reanuda. Abort no revoca una escritura ya procesada; se intenta otra parada tras una aceptación tardía.
- Sin red no puede garantizarse STOP remoto. La integración futura con hardware requiere watchdog y parada física independiente. Nunca conectar MONT-001 durante esta práctica.
- CORS exacto de GitHub Pages, autenticación comercial, secretos sólo `.env` privado, salida con `textContent`, sin mixed content. AWS puede seguir generando cargos independientes.

## Publicar y entregar

Repositorio independiente, rama `main`. Settings → Pages → Deploy from a branch → `main` / `(root)`. El `index.html` raíz dirige a `frontend/`; `_config.yml` excluye backend, herramientas, pruebas y documentos del sitio compilado. **No añadir `.nojekyll`**, porque anularía esas exclusiones. El código fuente backend es público en el repositorio para revisión, pero no se sirve como parte del sitio Pages; los secretos nunca se versionan.

Publicar el frontend no instala el auxiliar en EC2. Verificar que las rutas `/backend/main.py` y `/tools/configurar_gemini.ps1` del sitio devuelvan 404. Entregar únicamente URL GitHub, URL HTTPS Pages y conclusiones técnicas, de acuerdo con la actividad. No adjuntar claves ni contraseñas de proveedores. Las cuentas de prueba comerciales se proporcionan por el medio privado autorizado del curso.

## Integración posterior

Reutilizar captura y adaptadores y conectar `CommandController` al arbitraje central de CONTROL. Seleccionar **una fuente exclusiva** entre joystick, visión, sensores y voz; STOP y anulación de propuestas al cambiar. Conservar la reserva, autorización por unidad y desarme ante fallas. Esta práctica no realiza esa integración.
