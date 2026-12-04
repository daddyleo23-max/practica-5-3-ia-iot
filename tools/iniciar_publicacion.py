"""Arranque alternativo desde el entorno independiente 5.3."""
from pathlib import Path
import os
import uvicorn
if __name__=='__main__':
 os.chdir(Path(__file__).resolve().parents[1]/'backend')
 uvicorn.run('main:app',host='127.0.0.1',port=8001,access_log=False)
