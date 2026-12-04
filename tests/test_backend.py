import io,math,struct,wave
import pytest
from fastapi.testclient import TestClient
from backend import main
from backend.schemas import Proposal,validate_proposal,SUPPORTED
from backend.media import canonical_audio
from backend.providers import ProviderFailure

P={'valido':True,'transcripcion':'Avanza un poco','codigo':'ADELANTE','duracion_ms':500}
@pytest.mark.parametrize('phrase,code',[
 ('Avanza un poco','ADELANTE'),('Retrocede','ATRAS'),('Gira a la izquierda','GIRAR_IZQUIERDA'),('Gira a la derecha','GIRAR_DERECHA'),('Levanta la horquilla','SUBIR_HORQUILLA'),('Baja la horquilla','BAJAR_HORQUILLA'),('Toca la bocina','SONIDO'),('Cambia la velocidad','VELOCIDAD'),('Detente','DETENER')])
def test_positive(phrase,code):assert validate_proposal({**P,'transcripcion':phrase,'codigo':code},SUPPORTED).codigo==code
@pytest.mark.parametrize('change',[{'valido':1},{'duracion_ms':True},{'duracion_ms':'500'},{'duracion_ms':-1},{'duracion_ms':1001},{'codigo':'LUCES'},{'extra':1},{'transcripcion':'No avances'},{'transcripcion':'Avanza y gira'},{'transcripcion':'Quizás avanza'},{'transcripcion':'Avanza dos metros'}])
def test_rejected(change):
 with pytest.raises(ValueError):validate_proposal({**P,**change},SUPPORTED)
def test_original_negation_not_rewritten():
 with pytest.raises(ValueError):validate_proposal(P,SUPPORTED,'No avances')
def wav(seconds=1,silent=False):
 b=io.BytesIO()
 with wave.open(b,'wb') as w:
  w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000)
  w.writeframes(b''.join(struct.pack('<h',0 if silent else int(10000*math.sin(2*math.pi*440*i/16000))) for i in range(int(seconds*16000))))
 return b.getvalue()
def test_audio_decoded_and_bounded():
 data,duration=canonical_audio(wav(),'audio/wav');assert data.startswith(b'RIFF');assert duration==1
@pytest.mark.parametrize('data,mime',[(wav(silent=True),'audio/wav'),(b'not audio','audio/webm'),(wav(),'text/html'),(wav(8.2),'audio/wav')])
def test_invalid_audio(data,mime):
 with pytest.raises(ValueError):canonical_audio(data,mime)
@pytest.fixture
def client(monkeypatch):
 main.limits.clear()
 async def authorized(token,unit):
  if token!='Bearer demo':raise main.HTTPException(401,'Sesión inválida')
  if unit!=25:raise main.HTTPException(403,'Unidad no autorizada')
  return SUPPORTED
 async def interpret(*args,**kwargs):return P
 monkeypatch.setattr(main,'authorized',authorized);monkeypatch.setattr(main,'interpret',interpret)
 with TestClient(main.app) as c:yield c

def test_auth_required(client):assert client.post('/voice/interpret',data={'texto':'Avanza'}).status_code==401
def test_text_and_unit(client):
 r=client.post('/voice/interpret',headers={'Authorization':'Bearer demo'},data={'texto':'Avanza','id_vehiculo':25});assert r.status_code==200;assert r.json()['entrada']=='texto_prueba'
 assert client.post('/voice/interpret',headers={'Authorization':'Bearer demo'},data={'texto':'Avanza','id_vehiculo':1}).status_code==403

def test_negation_blocked_even_if_model_accepts(client):assert client.post('/voice/interpret',headers={'Authorization':'Bearer demo'},data={'texto':'No avances'}).status_code==422
@pytest.mark.parametrize('status',[429,502,504])
def test_provider_failures(client,monkeypatch,status):
 async def fail(*args,**kwargs):raise ProviderFailure(status,'Fallo simulado')
 monkeypatch.setattr(main,'interpret',fail)
 assert client.post('/voice/interpret',headers={'Authorization':'Bearer demo'},data={'texto':'Avanza'}).status_code==status

def test_invalid_json_schema(client,monkeypatch):
 async def bad(*args,**kwargs):return {**P,'duracion_ms':'500'}
 monkeypatch.setattr(main,'interpret',bad)
 assert client.post('/voice/interpret',headers={'Authorization':'Bearer demo'},data={'texto':'Avanza'}).status_code==422

def test_body_limit_and_mutually_exclusive_input(client):
 h={'Authorization':'Bearer demo'}
 assert client.post('/voice/interpret',headers=h,content=b'x'*(2*1024*1024+65537)).status_code==413
 assert client.post('/voice/interpret',headers=h,data={'texto':'Avanza'},files={'audio':('a.wav',wav(),'audio/wav')}).status_code==422

def test_audio_pipeline(client):assert client.post('/voice/interpret',headers={'Authorization':'Bearer demo'},files={'audio':('a.wav',wav(),'audio/wav')}).status_code==200

def test_health_hides_secrets(client,monkeypatch):
 monkeypatch.setenv('GEMINI_API_KEY','PRIVATE_TEST_KEY')
 assert 'PRIVATE_TEST_KEY' not in client.get('/voice/health').text
 assert client.get('/voice/openapi.json').json()['components']['securitySchemes']['HTTPBearer']['scheme']=='bearer'

def test_real_authorization_contract_and_rate_limit(monkeypatch):
 import asyncio,httpx
 requests=[];original_client=httpx.AsyncClient
 def handler(request):
  requests.append((request.method,request.url.path,request.headers.get('Authorization')))
  if request.url.path=='/auth/me':return httpx.Response(200,json={'usuario':{'id_usuario':123}})
  return httpx.Response(200,json={'comandos':[{'nombre':'ADELANTE','activo':1},{'nombre':'DETENER','activo':1},{'nombre':'LUCES','activo':1}]})
 monkeypatch.setattr(main.httpx,'AsyncClient',lambda **kwargs:original_client(transport=httpx.MockTransport(handler),**kwargs));main.limits.clear()
 async def run():
  assert await main.authorized('Bearer demo',25)=={'ADELANTE','DETENER'}
  for _ in range(5):await main.authorized('Bearer demo',25)
  with pytest.raises(main.HTTPException) as e:await main.authorized('Bearer demo',25)
  assert e.value.status_code==429
 asyncio.run(run())
 assert all(method=='GET' and token=='Bearer demo' and path in ['/auth/me','/vehiculos/25/comandos'] for method,path,token in requests)

def test_free_tier_guard_no_provider_call(monkeypatch):
 import asyncio
 from backend.providers import interpret
 monkeypatch.setenv('PROVIDER_FREE_TIER_CONFIRMED','false')
 with pytest.raises(ProviderFailure) as e:asyncio.run(interpret('gemini',None,'audio/wav',SUPPORTED,text='Avanza'))
 assert e.value.status==503

def test_timeout_invalidates_response(client,monkeypatch):
 async def timeout(*args,**kwargs):raise TimeoutError()
 monkeypatch.setattr(main,'interpret',timeout)
 assert client.post('/voice/interpret',headers={'Authorization':'Bearer demo'},data={'texto':'Avanza'}).status_code==504

def test_chunked_body_limit_and_cors(client):
 def chunks():
  for _ in range(34):yield b'x'*65536
 r=client.post('/voice/interpret',headers={'Authorization':'Bearer demo'},content=chunks())
 assert r.status_code==413
 r=client.options('/voice/interpret',headers={'Origin':'https://daddyleo23-max.github.io','Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'Authorization,Content-Type'})
 assert r.status_code==200 and r.headers['access-control-allow-origin']=='https://daddyleo23-max.github.io'
 assert client.options('/voice/interpret',headers={'Origin':'https://untrusted.invalid','Access-Control-Request-Method':'POST'}).status_code==400
