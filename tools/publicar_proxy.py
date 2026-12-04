"""Añade /voice/* al Caddyfile conocido sin cambiar el servicio comercial.
Uso: python publicar_proxy.py [--aplicar]. Primero valida y muestra el cambio.
"""
import argparse,datetime,difflib,hashlib,os,pathlib,re,subprocess
p=argparse.ArgumentParser();p.add_argument('--aplicar',action='store_true');p.add_argument('--config',default=r'C:\caddy\Caddyfile.prod');p.add_argument('--caddy',default=r'C:\caddy\caddy.exe');a=p.parse_args()
path=pathlib.Path(a.config);original=path.read_bytes();source=original.decode('utf-8-sig').replace('\r\n','\n')
if '/voice/' in source:raise SystemExit('La ruta /voice/ ya aparece. No se modifica; revisar configuración actual.')
# Sólo aceptar la configuración simple conocida. Fallar sin adivinar estructuras.
pattern=r'(?m)^(?P<space>[ \t]*)reverse_proxy[ \t]+127\.0\.0\.1:8002[ \t]*$'
matches=list(re.finditer(pattern,source))
if len(matches)!=1 or re.search(r'(?m)^\s*(handle|route|reverse_proxy).*\{',source):raise SystemExit('Configuración distinta de la conocida. No se modifica automáticamente.')
def replace(m):
 s=m['space'];return s+'handle /voice/* {\n'+s+'  reverse_proxy 127.0.0.1:8001\n'+s+'}\n'+s+'handle {\n'+s+'  reverse_proxy 127.0.0.1:8002\n'+s+'}'
candidate=re.sub(pattern,replace,source)
print(''.join(difflib.unified_diff(source.splitlines(True),candidate.splitlines(True),fromfile='actual',tofile='propuesto')))
if not a.aplicar:
 print('Sólo revisión. Inicia primero el auxiliar en 8001; repite con --aplicar para validar y recargar.');raise SystemExit(0)
stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S');draft=path.with_name(path.name+'.voice-candidate');backup=path.with_name(path.name+'.antes_53_'+stamp+'.bak')
draft.write_text(candidate,encoding='utf-8')
try:
 subprocess.run([a.caddy,'validate','--config',str(draft),'--adapter','caddyfile'],check=True,timeout=30)
 if path.read_bytes()!=original:raise RuntimeError('El archivo cambió durante la validación. Repite la revisión.')
 backup.write_bytes(original);os.replace(draft,path)
 try:subprocess.run([a.caddy,'reload','--config',str(path),'--adapter','caddyfile'],check=True,timeout=30)
 except Exception:
  path.write_bytes(original)
  subprocess.run([a.caddy,'reload','--config',str(path),'--adapter','caddyfile'],check=False,timeout=30)
  raise
 print('Proxy recargado. Respaldo:',backup,'SHA256:',hashlib.sha256(original).hexdigest())
finally:
 if draft.exists():draft.unlink()
