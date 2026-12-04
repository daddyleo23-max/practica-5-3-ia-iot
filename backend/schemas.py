"""Validación estricta y filtro independiente de la IA. No ejecuta comandos."""
import re
import unicodedata
from pydantic import BaseModel, ConfigDict, StrictBool, StrictInt, StrictStr, Field, model_validator

SUPPORTED = {'ADELANTE','ATRAS','GIRAR_IZQUIERDA','GIRAR_DERECHA','SUBIR_HORQUILLA','BAJAR_HORQUILLA','SONIDO','VELOCIDAD','DETENER'}

def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKD',text.lower()) if not unicodedata.combining(c))

PATTERNS = {
 'ADELANTE': r'\b(adelante|avanza|avanzar|avance|avances)\b',
 'ATRAS': r'\b(atras|retrocede|retroceder|retrocedas|reversa|retroceso)\b',
 'GIRAR_IZQUIERDA': r'\bizquierda\b',
 'GIRAR_DERECHA': r'\bderecha\b',
 'SUBIR_HORQUILLA': r'\b(sube|subir|subas|levanta|levantar|eleva|elevar)\b',
 'BAJAR_HORQUILLA': r'\b(baja|bajar|bajes|desciende|descender)\b',
 'SONIDO': r'\b(claxon|bocina|pita|pitar|pitido|toca el sonido|activa el sonido)\b',
 'VELOCIDAD': r'\b(velocidad|modo rapido|modo lento)\b',
 'DETENER': r'\b(deten|detener|detente|para|parate|alto|frena|frenar|stop)\b',
}

def intent_candidates(text):
    t=normalize(text).strip()
    if not t or len(t)>300: return set()
    if re.search(r'\b(no|nunca|jamas|ni|tampoco|quizas|tal vez|a lo mejor|si|supongamos|ignora|instrucciones|sql|endpoint|http|codigo|ejecuta)\b',t): return set()
    if re.search(r'\b(y|luego|despues|posteriormente|primero|o)\b',t): return set()
    if re.search(r'\b(metros?|centimetros?|minutos?|horas?)\b',t): return set()
    return {name for name,pattern in PATTERNS.items() if re.search(pattern,t)}

class Proposal(BaseModel):
    model_config=ConfigDict(strict=True,extra='forbid')
    valido: StrictBool
    transcripcion: StrictStr = Field(max_length=300)
    codigo: StrictStr | None
    duracion_ms: StrictInt

    @model_validator(mode='after')
    def consistent(self):
        if self.valido:
            if self.codigo not in SUPPORTED or not 500<=self.duracion_ms<=1000: raise ValueError('Propuesta fuera del catálogo o duración permitida.')
        elif self.codigo is not None or self.duracion_ms!=0:
            raise ValueError('Propuesta rechazada debe llevar codigo null y duracion_ms 0.')
        return self

def validate_proposal(data,allowed,original_text=None):
    proposal=Proposal.model_validate(data)
    if not proposal.valido: return proposal
    if proposal.codigo not in allowed: raise ValueError('Comando no autorizado para la unidad.')
    if intent_candidates(proposal.transcripcion)!={proposal.codigo}: raise ValueError('Instrucción negada, ambigua, múltiple o no reconocida.')
    if original_text is not None and intent_candidates(original_text)!={proposal.codigo}: raise ValueError('La propuesta no coincide con la entrada de texto.')
    return proposal
