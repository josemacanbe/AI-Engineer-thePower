import time

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

load_dotenv()

GEMINI = "google_genai:gemini-3.5-flash"   # si falla, prueba otro de los que lista modelos_gemini.py
PREGUNTA = "En una frase: ¿qué pastillas de freno me recomiendas para un Seat Ibiza de 2015?"

# 1. EL MISMO CÓDIGO, DOS PROVEEDORES: solo cambia el texto "proveedor:modelo"
for nombre in ["openai:gpt-5.5", GEMINI]:
    modelo = init_chat_model(nombre, timeout=30, max_retries=1)   # <- LA ÚNICA LÍNEA QUE CAMBIA
    print(f"=== {nombre}")
    print(modelo.invoke(PREGUNTA).text, "\n")

modelo = init_chat_model(GEMINI, timeout=30, max_retries=1)

# 2. STREAM: la respuesta llega por trozos, como en ChatGPT
TEXTO = "Dame 8 consejos, uno por línea, para alargar la vida de los frenos del coche"
chat = init_chat_model("openai:gpt-5.5", timeout=30, max_retries=1)

print("=== invoke (espera a tenerlo todo)")
inicio = time.perf_counter()
chat.invoke(TEXTO)
print(f"   Primera letra en pantalla: {time.perf_counter() - inicio:.1f} s (todo de golpe)\n")

print("=== stream (cada | es un trozo nuevo)")
inicio, primero, trozos = time.perf_counter(), None, 0
for trozo in chat.stream(TEXTO):
    if primero is None and trozo.text:
        primero = time.perf_counter() - inicio
    trozos += 1
    print(trozo.text, end="|", flush=True)
print(f"\n   Primera letra en pantalla: {primero:.1f} s · {trozos} trozos · total {time.perf_counter() - inicio:.1f} s")

# 3. BATCH: varias preguntas a la vez, en paralelo
print("\n=== batch")
respuestas = modelo.batch([
    "En una frase, ¿para qué sirve el filtro de aceite?",
    "En una frase, ¿para qué sirve el filtro de habitáculo?",
    "En una frase, ¿para qué sirven los amortiguadores?",
])
for r in respuestas:
    print("·", r.text)
