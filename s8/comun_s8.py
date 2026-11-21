# Piezas comunes de la S8: el esquema de salida, las instrucciones, los precios y una
# función para clasificar con cada proveedor usando su SDK NATIVO.
import os
import json
import time
from typing import Literal, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

# 1. EL ESQUEMA: lo mismo que la Consulta de la S4, con el id de pedido y un tipo más
class Consulta(BaseModel):
    tipo: Literal["pieza", "pedido", "devolucion", "envio", "otro"] = Field(
        description="De qué trata el mensaje")
    id_pedido: Optional[str] = Field(
        description="Número de pedido con formato PP-1234 si aparece en el mensaje. Si no aparece, null")
    urgente: bool = Field(
        description="True solo si el coche está parado o el cliente dice que tiene prisa")


# 2. LAS INSTRUCCIONES: iguales para todos los modelos (comparar sin hacerse trampas)
INSTRUCCIONES = """Eres el clasificador de mensajes del soporte de Recambios Pepito SL, una tienda online de recambios de coche.
Lee el mensaje del cliente y devuelve tres datos.

tipo:
- pieza: busca una pieza, pregunta por una pieza o describe una avería o un síntoma de su coche.
- pedido: pregunta por un pedido que ya ha hecho (dónde está, cuándo llega, cambios, cancelarlo, recogerlo).
- devolucion: quiere devolver algo que compró o pregunta cómo se devuelve.
- envio: pregunta por envíos en general (precio, plazos, destinos, mensajería) sin hablar de un pedido suyo.
- otro: cualquier otra cosa (horarios, facturas, cobros, garantías, agradecimientos o temas que no son de la tienda).
Si el mensaje mezcla temas, elige lo que el cliente pide que hagamos.

id_pedido: el número de pedido en formato PP-1234, en mayúsculas, si aparece. Si no aparece, null.
urgente: true solo si el coche está parado o el cliente dice que tiene prisa o una fecha límite cercana."""


def ejemplos_como_texto(ejemplos):
    """Los ejemplos few-shot en texto, para meterlos en el prompt de Claude."""
    lineas = ["Ejemplos ya clasificados:"]
    for msg, tipo, idp, urg in ejemplos:
        salida = json.dumps({"tipo": tipo, "id_pedido": idp, "urgente": urg}, ensure_ascii=False)
        lineas.append(f"Mensaje: {msg}\nSalida: {salida}")
    return "\n\n".join(lineas)


# 3. PRECIOS en dólares por millón de tokens (comprobados el 2026-11-17)
#    Gemini: aistudio.google.com/docs/pricing · Claude: platform.claude.com
#    OJO: Gemini 3.8 Flash sube a 1,50 / 7,50 el 1 de enero de 2027.
PRECIOS = {
    "gemini-3.8-flash":      {"entrada": 0.75, "salida": 3.75, "cache": 0.075},
    "gemini-3.5-flash-lite": {"entrada": 0.30, "salida": 2.50, "cache": 0.03},
    "claude-sonnet-5-5":     {"entrada": 2.00, "salida": 10.00, "cache": 0.10, "escritura": 2.50},
    "claude-haiku-5-5":      {"entrada": 0.10, "salida": 0.50, "cache": 0.01, "escritura": 0.125},
}


def coste(modelo, entrada=0, salida=0, cache_leida=0, cache_escrita=0):
    p = PRECIOS[modelo]
    return (entrada * p["entrada"] + salida * p["salida"] + cache_leida * p["cache"]
            + cache_escrita * p.get("escritura", p["entrada"])) / 1_000_000


def con_respaldo(llamada, modelos, intentos=2):
    """Prueba cada modelo de la lista. Si Google responde 503 (saturado) o 429 (cuota),
    espera un poco, reintenta y si sigue igual pasa al siguiente. Devuelve (modelo, resultado)."""
    ultimo = None
    for modelo in modelos:
        for intento in range(intentos):
            try:
                return modelo, llamada(modelo)
            except Exception as e:
                ultimo = e
                if "503" not in str(e) and "429" not in str(e):
                    raise
                print(f"   ({modelo} ocupado: {str(e)[:3]}, reintento)" if intento + 1 < intentos
                      else f"   ({modelo} no disponible ahora, paso al siguiente)")
                time.sleep(4)
    raise ultimo


def hay_clave(proveedor):
    return bool(os.getenv({"gemini": "GOOGLE_API_KEY", "claude": "ANTHROPIC_API_KEY"}[proveedor]))


# 4. CLASIFICAR CON GEMINI (SDK google-genai): esquema Pydantic directo en response_schema
def clasificar_gemini(modelo, mensaje, cliente=None, nivel="low"):
    from google import genai
    from google.genai import types
    cliente = cliente or genai.Client()
    inicio = time.perf_counter()
    r = cliente.models.generate_content(
        model=modelo,
        contents=mensaje,
        config=types.GenerateContentConfig(
            system_instruction=INSTRUCCIONES,
            response_mime_type="application/json",
            response_schema=Consulta,
            thinking_config=types.ThinkingConfig(thinking_level=nivel),
        ),
    )
    segundos = time.perf_counter() - inicio
    u = r.usage_metadata
    salida = (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)   # el razonamiento se cobra como salida
    return {"consulta": r.parsed, "texto": r.text, "segundos": segundos,
            "coste": coste(modelo, u.prompt_token_count or 0, salida)}


# 5. CLASIFICAR CON CLAUDE (SDK anthropic): instrucciones y ejemplos en caché
def clasificar_claude(modelo, mensaje, ejemplos, cliente=None):
    import anthropic
    cliente = cliente or anthropic.Anthropic()
    inicio = time.perf_counter()
    r = cliente.messages.parse(
        model=modelo,
        max_tokens=1024,
        system=[{"type": "text",
                 "text": INSTRUCCIONES + "\n\n" + ejemplos_como_texto(ejemplos),
                 "cache_control": {"type": "ephemeral"}}],    # todo lo anterior a la marca, en caché
        messages=[{"role": "user", "content": mensaje}],
        output_config={"effort": "low"},                       # clasificar no necesita pensar mucho
        output_format=Consulta,                                # salida validada con Pydantic
    )
    segundos = time.perf_counter() - inicio
    u = r.usage
    if r.stop_reason == "refusal":
        return {"consulta": None, "texto": "", "segundos": segundos, "coste": 0}
    return {"consulta": r.parsed_output, "texto": r.parsed_output.model_dump_json() if r.parsed_output else "",
            "segundos": segundos,
            "coste": coste(modelo, u.input_tokens, u.output_tokens,
                           u.cache_read_input_tokens or 0, u.cache_creation_input_tokens or 0),
            "cache_leida": u.cache_read_input_tokens or 0}
