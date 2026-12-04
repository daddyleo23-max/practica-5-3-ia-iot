# Verificación de la práctica 5.3

## Automatizadas locales

Ejecutar `node --test tests/*.test.js` y `.venv/bin/python -m pytest -q` desde la raíz. Las pruebas usan audio sintético y proveedores simulados; no consumen cuota ni escriben movimientos reales.

Se cubren contratos y tipos JSON, catálogo permitido, negaciones, ambigüedad, órdenes múltiples, duración, contenido de audio decodificado, silencio, tamaño de cuerpo incluso sin Content-Length, autenticación, límite por usuario, CORS, 429, timeout, errores del proveedor, propuesta caducada, cancelación, confirmación única, respuesta tardía y STOP después de una aceptación tardía. La captura se prueba con dobles de MediaRecorder y permisos tardíos. La interfaz se revisa en navegador con ejemplos claramente sintéticos y distribución de escritorio/teléfono.

## Obligatorias pendientes de ejecución real

| Prueba | Procedimiento | Resultado esperado | Estado |
| --- | --- | --- | --- |
| A · voz real | Configurar clave privada, permitir micrófono, grabar hasta 8 s e interpretar con Gemini gratuito | Transcripción fiel y propuesta sin ejecución | Pendiente con usuario/EC2 |
| B · catálogo | Pronunciar cada una de las nueve frases, revisar, confirmar y observar WSS externo | Un POST de comando, STOP de fin de pulso, eventos para unidad 25 | Pendiente con proveedor y servidor |
| C · rechazo | Silencio, ruido, «no avances», «quizás avanza», «avanza y gira», conversación y función inexistente | Sin propuesta ejecutable ni POST de movimiento | Filtros sintéticos comprobables; habla real pendiente |
| D · fallas | 429, IA lenta, JSON inválido, fallo REST, desconectar WSS; pulsar STOP | Propuesta anulada, sin reenvío automático; informar STOP sin confirmar si no hay red | Dobles automáticos; red real pendiente |
| E · compatibilidad | Chrome escritorio y Galaxy S21 FE, permiso denegado, HTTPS publicado | Captura o alternativa de texto claramente identificada; controles accesibles | Revisión responsiva local; dispositivo físico pendiente |

Anotar el resultado observado y fecha después de cada prueba. No marcar como superada una prueba por inferencia. Un HTTP 201 y un evento WSS no demuestran ejecución física; el hardware debe seguir desconectado.

Para WSS independiente: `python tools/escuchar_eventos.py --unidad 25` (requiere paquete `websockets` incluido por el SDK). La contraseña se introduce oculta; no se guarda. También puede usarse cliente externo con `wss://34.194.45.28/ws/vehiculos/25` y primer mensaje `{"tipo":"autenticar","token":"TOKEN_DE_SESION"}`. Conectar una URL sin autenticar no basta. No publicar tokens en la entrega.
