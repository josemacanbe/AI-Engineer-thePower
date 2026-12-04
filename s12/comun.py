"""Piezas comunes: claves, modelo, precios, medidor de coste y modo --local."""
import sys
from pathlib import Path

from dotenv import load_dotenv

AQUI = Path(__file__).resolve().parent
load_dotenv(AQUI.parent / ".env")          # carga las claves sin mostrarlas
sys.stdout.reconfigure(encoding="utf-8")

LOCAL = "--local" in sys.argv              # respaldo sin red ni claves, con datos grabados
MODELO = "gpt-5.5"                         # visión, decisiones, búsqueda web y redacción
MODELO_OIDO = "gpt-transcribe"             # de voz a texto
MODELO_VOZ = "gpt-4o-mini-tts"             # de texto a voz. OpenAI lo apaga el 6-ene-2027

# Dólares, página de precios de OpenAI consultada el 2026-12-02.
ENTRADA, SALIDA = 5 / 1_000_000, 30 / 1_000_000   # gpt-5.5, por token
BUSQUEDA = 0.01                                   # por llamada a web_search, tokens aparte
MINUTO_OIDO = 0.0045                              # gpt-transcribe, por minuto

if LOCAL:
    print("[RESPALDO LOCAL] Respuestas grabadas, sin API ni inteligencia real.\n")


def chat():
    from langchain.chat_models import init_chat_model
    return init_chat_model(f"openai:{MODELO}", timeout=40, max_retries=1)


def cliente(segundos=40):
    from openai import OpenAI
    return OpenAI(timeout=segundos, max_retries=0)


def coste_tokens(uso) -> float:
    """Acepta el uso de LangChain (dict) o el de la Responses API (objeto)."""
    if not uso:
        return 0.0
    dato = uso.get if isinstance(uso, dict) else lambda k: getattr(uso, k)
    return dato("input_tokens") * ENTRADA + dato("output_tokens") * SALIDA


def estructurar(esquema, mensajes):
    """Pide una salida Pydantic y devuelve (objeto, coste)."""
    r = chat().with_structured_output(esquema, include_raw=True).invoke(mensajes)
    if r["parsing_error"] or r["parsed"] is None:
        raise ValueError(f"El modelo no ha devuelto un {esquema.__name__} válido")
    return r["parsed"], coste_tokens(r["raw"].usage_metadata)
