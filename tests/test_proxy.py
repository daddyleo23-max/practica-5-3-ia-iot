from pathlib import Path
import subprocess,sys
import pytest

SCRIPT=Path(__file__).resolve().parents[1]/'tools/publicar_proxy.py'
ORIGINAL=b'{\r\n  email demo@example.com\r\n}\r\n34.194.45.28 {\r\n  reverse_proxy 127.0.0.1:8002\r\n}\r\n'

def prepare(tmp_path,reload_fail=False):
 config=tmp_path/'Caddyfile.prod';config.write_bytes(ORIGINAL)
 binary=tmp_path/'fake-caddy'
 binary.write_text('#!/bin/sh\n'+('if [ "$1" = "reload" ]; then\nexit 1\nfi\n' if reload_fail else '')+'exit 0\n');binary.chmod(0o755)
 return config,binary

def run(config,binary,apply=False):return subprocess.run([sys.executable,str(SCRIPT),'--config',str(config),'--caddy',str(binary),*(['--aplicar'] if apply else [])],capture_output=True,text=True)

def test_dry_run_preserves_original_crlf(tmp_path):
 config,binary=prepare(tmp_path);r=run(config,binary)
 assert r.returncode==0;assert config.read_bytes()==ORIGINAL;assert '127.0.0.1:8001' in r.stdout

def test_apply_keeps_commercial_proxy_and_backup(tmp_path):
 config,binary=prepare(tmp_path);assert run(config,binary,True).returncode==0
 assert 'handle /voice/*' in config.read_text();assert '127.0.0.1:8002' in config.read_text()
 assert list(tmp_path.glob('*.bak'))[0].read_bytes()==ORIGINAL

def test_reload_failure_restores_exact_bytes(tmp_path):
 config,binary=prepare(tmp_path,True);assert run(config,binary,True).returncode!=0;assert config.read_bytes()==ORIGINAL

def test_unknown_routes_not_rewritten(tmp_path):
 config,binary=prepare(tmp_path);original='34.194.45.28 {\n handle /other/* {\n reverse_proxy 127.0.0.1:8002\n }\n}\n';config.write_text(original)
 assert run(config,binary,True).returncode!=0;assert config.read_text()==original
