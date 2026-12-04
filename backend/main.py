"""Servicio auxiliar sólo de interpretación. No modifica APIs comerciales ni RDS."""
import asyncio
from collections import defaultdict,deque
import os
from pathlib import Path
import time
from typing import Annotated,Literal

from dotenv import load_dotenv
import httpx
from fastapi import FastAPI,File,Form,Depends,HTTPException,UploadFile,Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials

try:
    from .schemas import SUPPORTED,validate_proposal
    from .media import MAX_BYTES,canonical_audio
    from .providers import interpret,ProviderFailure
except ImportError:
    from schemas import SUPPORTED,validate_proposal
    from media import MAX_BYTES,canonical_audio
    from providers import interpret,ProviderFailure

load_dotenv(Path(__file__).with_name('.env'),interpolate=False)
BASE=os.getenv('API_BASE_URL','http://127.0.0.1:8002').rstrip('/')
if not (BASE.startswith('https://') or BASE in {'http://127.0.0.1:8002','http://localhost:8002'}): raise RuntimeError('API_BASE_URL requiere HTTPS o backend loopback8002.')
ALLOWED={int(x) for x in os.getenv('ALLOWED_UNIT_IDS','25').split(',') if x.strip()}
class BodyLimit:
    def __init__(self,app):self.app=app
    async def __call__(self,scope,receive,send):
        if scope['type']!='http' or scope.get('method')!='POST':return await self.app(scope,receive,send)
        headers=dict(scope.get('headers',[]))
        if b'authorization' not in headers:return await JSONResponse({'detail':'Falta sesión Bearer.'},status_code=401)(scope,receive,send)
        body=bytearray()
        while True:
            message=await receive()
            if message['type']=='http.disconnect':return
            body.extend(message.get('body',b''))
            if len(body)>MAX_BYTES+65536:return await JSONResponse({'detail':'Solicitud mayor al límite de audio.'},status_code=413)(scope,receive,send)
            if not message.get('more_body',False):break
        used=False
        async def buffered():
            nonlocal used
            if not used:used=True;return {'type':'http.request','body':bytes(body),'more_body':False}
            return await receive()
        return await self.app(scope,buffered,send)

app=FastAPI(title='IA auxiliar IoT 5.3',version='1.0.0',docs_url='/voice/docs',openapi_url='/voice/openapi.json',redoc_url=None)
bearer=HTTPBearer(auto_error=False)
app.add_middleware(BodyLimit)
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in os.getenv('CORS_ORIGINS','https://daddyleo23-max.github.io,http://127.0.0.1:8083,http://localhost:8083').split(',')],allow_methods=['GET','POST'],allow_headers=['Authorization','Content-Type'],allow_credentials=False)
limits=defaultdict(deque)
slots=asyncio.Semaphore(2)

@app.middleware('http')
async def guard(request:Request,call_next):
    if request.method=='POST':
        try: length=int(request.headers.get('content-length','0'))
        except ValueError:return JSONResponse({'detail':'Content-Length inválido.'},status_code=400)
        if length>MAX_BYTES+65536:return JSONResponse({'detail':'Solicitud mayor al límite de audio.'},status_code=413)
    response=await call_next(request);response.headers['Cache-Control']='no-store';response.headers['X-Content-Type-Options']='nosniff';return response

async def authorized(token,unit):
    if not token or not token.startswith('Bearer ') or len(token)>1000: raise HTTPException(401,'Falta sesión Bearer válida.')
    if unit not in ALLOWED or unit==1: raise HTTPException(403,'Esta unidad no está habilitada para pruebas de voz sin hardware.')
    try:
        async with httpx.AsyncClient(timeout=8,follow_redirects=False) as client:
            me=await client.get(BASE+'/auth/me',headers={'Authorization':token})
            if me.status_code!=200: raise HTTPException(401,'Sesión comercial inválida o vencida.')
            user=me.json().get('usuario',{});identity=user.get('id_usuario')
            if type(identity) is not int or identity<1: raise HTTPException(502,'Respuesta de identidad inválida.')
            now=time.monotonic();queue=limits[identity]
            while queue and now-queue[0]>=60:queue.popleft()
            if len(queue)>=6: raise HTTPException(429,'Límite local: máximo 6 interpretaciones por minuto y usuario.')
            queue.append(now)
            catalog=await client.get(BASE+f'/vehiculos/{unit}/comandos',headers={'Authorization':token})
            if catalog.status_code!=200: raise HTTPException(403,'La cuenta no tiene acceso al catálogo de esa unidad.')
            rows=catalog.json().get('comandos')
            if not isinstance(rows,list):raise HTTPException(502,'Catálogo comercial inválido.')
            allowed={c.get('nombre') for c in rows if c.get('nombre') in SUPPORTED and c.get('activo') not in (False,0)}
            if 'DETENER' not in allowed: raise HTTPException(403,'La unidad debe habilitar DETENER.')
            return allowed
    except httpx.HTTPError:raise HTTPException(503,'No se pudo validar sesión o catálogo con la API comercial.') from None
    except (ValueError,AttributeError):raise HTTPException(502,'Contrato comercial inválido.') from None

@app.get('/voice/health')
async def health():
    confirmed=os.getenv('PROVIDER_FREE_TIER_CONFIRMED','false').lower()=='true'
    return {'servicio':'interpretacion','ejecuta_movimientos':False,'proveedores':{p:bool(confirmed and os.getenv(p.upper()+'_API_KEY') and os.getenv('GEMINI_MODEL' if p=='gemini' else 'GROQ_CHAT_MODEL')) for p in ['gemini','groq']},'nota':'Configurado no garantiza cuota, modelo disponible ni conexión al proveedor.'}

@app.post('/voice/interpret')
async def voice(
    credentials:Annotated[HTTPAuthorizationCredentials|None,Depends(bearer)]=None,
    proveedor:Annotated[Literal['gemini','groq'],Form()]='gemini',
    id_vehiculo:Annotated[int,Form()]=25,
    audio:Annotated[UploadFile|None,File()]=None,
    texto:Annotated[str|None,Form(max_length=300)]=None,
):
    catalog=await authorized(('Bearer '+credentials.credentials) if credentials else None,id_vehiculo)
    if (audio is None)==(texto is None): raise HTTPException(422,'Envía audio o texto de prueba, exclusivamente uno.')
    if slots.locked():raise HTTPException(429,'Servicio ocupado; espera y vuelve a solicitar explícitamente.')
    started=time.monotonic()
    try:
        async with slots:
            wav=None;duration=None
            if audio is not None:
                try:
                    data=await audio.read(MAX_BYTES+1)
                    if len(data)>MAX_BYTES:raise HTTPException(413,'Audio mayor de 2 MB.')
                    wav,duration=await asyncio.to_thread(canonical_audio,data,audio.content_type or '')
                finally:await audio.close()
            elif not texto.strip():raise HTTPException(422,'Texto de prueba vacío.')
            async with asyncio.timeout(35):
                data=await interpret(proveedor,wav,'audio/wav',catalog,text=texto)
            proposal=validate_proposal(data,catalog,original_text=texto)
            return {'propuesta':proposal.model_dump(),'proveedor':proveedor,'entrada':'texto_prueba' if texto is not None else 'audio','latencia_ms':round((time.monotonic()-started)*1000),'duracion_audio_s':duration}
    except ProviderFailure as e:raise HTTPException(e.status,str(e)) from None
    except TimeoutError:raise HTTPException(504,'Tiempo de interpretación agotado; la propuesta queda invalidada.') from None
    except ValueError:raise HTTPException(422,'Audio o propuesta inválidos: no se autorizó ningún movimiento.') from None
    except RuntimeError as e:raise HTTPException(503,str(e)) from None
