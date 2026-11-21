# Paso 2b · Gemini con la búsqueda de Google (grounding)
# Pepito solo sabe lo que hay en su catálogo. Para algo que pasa fuera (una llamada a revisión,
# un cambio de normativa) Gemini puede buscar en Google y decirnos de dónde lo saca.
import sys

from comun_s8 import con_respaldo
from google import genai
from google.genai import types

PREGUNTA = sys.argv[1] if len(sys.argv) > 1 else (
    "¿Cada cuántos kilómetros se recomienda cambiar las pastillas de freno de un Seat Ibiza de 2015? "
    "Responde en dos frases.")

client = genai.Client()

def preguntar(modelo):
    return client.models.generate_content(
        model=modelo,
        contents=PREGUNTA,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],   # 1. UNA LÍNEA: Google hace la búsqueda
            thinking_config=types.ThinkingConfig(thinking_level="low"),
        ),
    )

try:
    modelo, r = con_respaldo(preguntar, ["gemini-3.5-flash-lite"], intentos=1)   # sin reintentos: si es cuota, no cambia
except Exception as e:
    if "429" not in str(e):
        raise
    raise SystemExit("La búsqueda con Google no entra en el nivel gratuito de la API (429).\n"
                     "Para enseñarla: aistudio.google.com > Playground > activar 'Grounding with Google Search'.")
print(f"({modelo})\n{r.text}\n")

# 2. LAS FUENTES: qué buscó y en qué páginas se apoya
meta = r.candidates[0].grounding_metadata
if meta is None:
    print("(esta vez no ha buscado: lo ha respondido con lo que ya sabía)")
else:
    print("Búsquedas:", meta.web_search_queries)
    for i, trozo in enumerate(meta.grounding_chunks or [], 1):
        print(f"  [{i}] {trozo.web.title}")
