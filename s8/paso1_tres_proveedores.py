# Paso 1 · Una interfaz, tres proveedores
# El mismo esquema Consulta y el mismo mensaje, con OpenAI, Gemini y Claude.
# Con LangChain cambiar de proveedor es cambiar un texto "proveedor:modelo".
import time

from comun_s8 import Consulta, INSTRUCCIONES, hay_clave
from langchain.chat_models import init_chat_model

MENSAJE = "pp-1061 donde esta??? lo necesito para el viernes que me voy de viaje"

MODELOS = [
    "openai:gpt-5.5",
    "google_genai:gemini-3.5-flash-lite",   # nivel gratuito: 500 al día
    "anthropic:claude-sonnet-5-5",
]

for nombre in MODELOS:
    if nombre.startswith("anthropic") and not hay_clave("claude"):
        print(f"=== {nombre}\n   (sin ANTHROPIC_API_KEY en el .env, me lo salto)\n")
        continue
    modelo = init_chat_model(nombre, timeout=25, max_retries=0)        # <- LO ÚNICO QUE CAMBIA
    # el mismo esquema para los tres (con Claude actual, por JSON Schema en vez de herramienta forzada)
    clasificar = modelo.with_structured_output(
        Consulta, **({"method": "json_schema"} if nombre.startswith("anthropic") else {}))
    inicio = time.perf_counter()
    try:
        consulta = clasificar.invoke([("system", INSTRUCCIONES), ("human", MENSAJE)])
    except Exception as e:                                             # un proveedor caído no para la demo
        print(f"=== {nombre}\n   FALLO: {str(e)[:110]}\n")
        continue
    print(f"=== {nombre}  ({time.perf_counter() - inicio:.1f} s)")
    print("  ", consulta, "\n")

print("Lo común lo hace LangChain. Lo exclusivo de cada uno (buscar en Google, leer un PDF,")
print("la caché de Claude) se usa mejor con su SDK nativo: es lo que vemos en los pasos 2 y 3.")
