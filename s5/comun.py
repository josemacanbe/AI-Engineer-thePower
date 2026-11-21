from pathlib import Path
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain.messages import SystemMessage

# Cargamos las claves sin mostrarlas ni copiarlas.
# Carpeta raíz del proyecto (pepito), donde están el .env y datos.md.
RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / '.env')
DATOS = (RAIZ / 'datos.md').read_text(encoding='utf-8')
REGLAS = ('Eres el asistente de Recambios Pepito SL. Responde en español, breve. '
          'Usa solo estos datos y la conversación. Si no sabes algo, dilo. '
          'No inventes nombres ni pedidos.\n' + DATOS)

# Plan B de la S4 (paso1c): si falla el principal, salta al siguiente de la lista.
PRINCIPAL = 'openai:gpt-5.5'
RESPALDOS = ['google_genai:gemini-3.5-flash', 'google_genai:gemini-3.1-flash-lite']

def modelo():
    import sys
    if '--local' in sys.argv:
        from respaldo import ModeloLocal
        print('[RESPALDO LOCAL] Doble determinista, sin API ni inteligencia real.')
        return ModeloLocal()
    principal = PRINCIPAL
    if '--forzar-fallo' in sys.argv:
        print('[PLAN B] Forzamos que falle OpenAI para ver cómo salta al respaldo.')
        principal = 'openai:modelo-que-no-existe'
    base = init_chat_model(principal, timeout=30, max_retries=1)
    respaldos = []
    for nombre in RESPALDOS:
        try:
            respaldos.append(init_chat_model(nombre, timeout=30, max_retries=1))
        except Exception:
            pass  # sin paquete o sin GOOGLE_API_KEY: seguimos solo con el principal
    # with_fallbacks también reenvía bind_tools y with_structured_output a todos los modelos.
    return base.with_fallbacks(respaldos) if respaldos else base

def mensajes(estado):
    return [SystemMessage(content=REGLAS)] + estado['messages']
