from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

load_dotenv()

PREGUNTA = "En una frase: ¿qué pastillas de freno me recomiendas para un Seat Ibiza de 2015?"

# 1. SIN PLAN B: si el proveedor falla, el cliente se queda sin respuesta
print("=== sin plan B")
solo_gemini = init_chat_model("google_genai:gemini-3.5-flash", timeout=30, max_retries=0)
try:
    print(solo_gemini.invoke(PREGUNTA).text, "\n")
except Exception as error:
    print(f"   FALLO: {str(error)[:110]}...\n")

# 2. CON PLAN B: si un modelo falla, LangChain prueba el siguiente de la lista
seguro = init_chat_model("google_genai:gemini-3.5-flash", timeout=30, max_retries=0).with_fallbacks([
    init_chat_model("google_genai:gemini-3.1-flash-lite", timeout=30, max_retries=0),
    init_chat_model("openai:gpt-5.5", timeout=30, max_retries=0),
])

print("=== con plan B (Gemini 3.5 -> Gemini 3.1 Lite -> OpenAI)")
r = seguro.invoke(PREGUNTA)
print(f"   Ha respondido: {r.response_metadata.get('model_name', '?')}")
print(r.text)
