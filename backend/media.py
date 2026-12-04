"""Valida y convierte en memoria con FFmpeg. No crea archivos de audio."""
from array import array
from io import BytesIO
import math
import os
import subprocess
import shutil
import sys
import wave

MAX_BYTES=2*1024*1024
MIMES={'audio/webm','audio/ogg','audio/mp4','audio/m4a','audio/wav','audio/x-wav','audio/mpeg','audio/mp3','audio/flac'}

def canonical_audio(data,mime):
    mime=mime.split(';')[0].strip().lower()
    if mime not in MIMES: raise ValueError('Formato de audio no permitido.')
    if not data or len(data)>MAX_BYTES: raise ValueError('Audio vacío o mayor de 2 MB.')
    executable=os.getenv('FFMPEG_PATH','ffmpeg') or 'ffmpeg'
    if executable=='ffmpeg' and not shutil.which(executable):
        try:
            from imageio_ffmpeg import get_ffmpeg_exe
            executable=get_ffmpeg_exe()
        except (ImportError,RuntimeError): raise RuntimeError('Falta FFmpeg en el servicio auxiliar.') from None
    try:
        r=subprocess.run([executable,'-hide_banner','-loglevel','error','-nostdin','-protocol_whitelist','pipe','-threads','1','-filter_threads','1','-i','pipe:0','-t','8.05','-map','0:a:0','-vn','-ac','1','-ar','16000','-c:a','pcm_s16le','-f','wav','pipe:1'],input=data,capture_output=True,timeout=12,check=False)
    except FileNotFoundError as e: raise RuntimeError('Falta FFmpeg en el servicio auxiliar.') from e
    except subprocess.TimeoutExpired as e: raise ValueError('No se pudo decodificar el audio dentro del límite.') from e
    if r.returncode or not r.stdout: raise ValueError('El contenido no es un audio válido.')
    try:
        with wave.open(BytesIO(r.stdout),'rb') as f:
            frames=f.readframes(129000);rate=f.getframerate();samples=array('h',frames)
            if sys.byteorder!='little': samples.byteswap()
            duration=len(samples)/rate
    except (wave.Error,EOFError,ValueError) as e: raise ValueError('Audio PCM inválido.') from e
    if not 0.15<=duration<=8: raise ValueError('El audio debe durar entre 0.15 y 8 segundos.')
    rms=math.sqrt(sum(x*x for x in samples)/len(samples))/32768
    if rms<.003: raise ValueError('Silencio o nivel de audio insuficiente; no se consultó al proveedor.')
    # El encabezado de WAV por pipe tiene longitud desconocida; reconstruirlo antes de enviar.
    out=BytesIO()
    with wave.open(out,'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000);f.writeframes(frames)
    return out.getvalue(),duration
