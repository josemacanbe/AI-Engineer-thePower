"""
PIEZAS COMPARTIDAS DE LA S6
===========================
Igual que comun.py en la S5: lo que se repite en todos los pasos está aquí, una sola vez.

Qué hay en este archivo:
  1. Los dos prompts que vamos a comparar (v1 y v2).
  2. El agente de la S5 (paso 6b), igual que el martes, pero con el prompt como parámetro.
  3. ejecutar(): un turno de conversación que devuelve la respuesta y las herramientas usadas.
  4. Ayudas para Langfuse: saber si hay claves, tapar emails, descargar un prompt y sacar el enlace de una traza.

IDEA CLAVE DE LA CLASE: el grafo NO cambia por usar Langfuse o LangSmith.
"""
import os
import re
import sys
from pathlib import Path

# La S6 reutiliza el código de la S5. Añadimos la carpeta s5 a la lista de sitios donde Python
# busca módulos, para poder hacer import de comun.py y herramientas.py como si estuvieran aquí.
S5 = Path(__file__).resolve().parent.parent / 's5'
sys.path.insert(0, str(S5))

from langchain.messages import SystemMessage                      # noqa: E402  el mensaje de "reglas"
from langgraph.checkpoint.memory import InMemorySaver             # noqa: E402  la memoria por hilo (S5, paso 5)
from langgraph.graph import END, START, MessagesState, StateGraph  # noqa: E402  las piezas del grafo (S5)
from langgraph.prebuilt import ToolNode, tools_condition          # noqa: E402  la mesa de herramientas y su flecha

# De la S5: el modelo (con plan B a Gemini), los datos de la tienda y las herramientas.
# Al importar comun también se carga el .env: las claves de Langfuse y LangSmith ya están disponibles.
from comun import DATOS, modelo                                   # noqa: E402
from herramientas import Sesion, buscar_piezas, consultar_pedido  # noqa: E402


# ---------------------------------------------------------------------------
# 1. LOS DOS PROMPTS
# ---------------------------------------------------------------------------
# Langfuse usa variables con DOBLE llave: {{marca}}. Al descargar el prompt, compile() las rellena.
# v1: lo mínimo. v2: le añadimos tres reglas que CREEMOS que mejoran las respuestas.
# En el paso 3 comprobamos con números si de verdad las mejora.
PROMPT_V1 = ('Eres el asistente de {{marca}}. Responde en español con tono {{tono}}. '
             'Usa solo estos datos y la conversación.\n{{datos}}')
PROMPT_V2 = ('Eres el asistente de {{marca}}. Responde en español con tono {{tono}}, en dos o tres frases. '
             'Usa solo estos datos y la conversación. '
             'Cuando recomiendes una pieza, di siempre su referencia (por ejemplo PF-101) y su precio. '   # regla 1
             'Para cualquier pedido usa siempre la herramienta consultar_pedido. '                          # regla 2
             'Si un dato no está, di que no lo sabes y da el teléfono de la tienda.\n{{datos}}')            # regla 3

# Los valores de las variables. {{datos}} se rellena con el datos.md de la S4 (catálogo, envíos, devoluciones).
VARIABLES = {'marca': 'Recambios Pepito SL', 'tono': 'cercano'}


def rellenar(plantilla: str) -> str:
    """Rellena las {{variables}} a mano. Es lo mismo que hace Langfuse con compile(),
    para cuando trabajamos sin Langfuse (sin claves o con --local)."""
    texto = plantilla
    for clave, valor in {**VARIABLES, 'datos': DATOS}.items():
        texto = texto.replace('{{' + clave + '}}', valor)
    return texto


# ---------------------------------------------------------------------------
# 2. EL AGENTE DE LA S5, CON EL PROMPT COMO PARÁMETRO
# ---------------------------------------------------------------------------
def construir(sistema: str):
    """Es el paso 6b de la S5 línea a línea. La única diferencia: el texto del prompt
    (sistema) llega desde fuera, para poder probar la v1 y la v2 con el mismo grafo."""
    tools = [consultar_pedido, buscar_piezas]       # las dos herramientas del martes
    llm = modelo().bind_tools(tools)                # el modelo sabe que puede pedirlas

    def agente(estado):
        # Reglas + conversación de la hoja, y el modelo decide: responder o pedir herramienta.
        return {'messages': [llm.invoke([SystemMessage(content=sistema)] + estado['messages'])]}

    mapa = StateGraph(MessagesState, context_schema=Sesion)   # la hoja es la lista de mensajes
    mapa.add_node('agente', agente)                           # mesa 1: la IA
    mapa.add_node('tools', ToolNode(tools))                   # mesa 2: el almacén
    mapa.add_edge(START, 'agente')                            # se entra por el agente
    # La flecha que pregunta (la que arreglaba el 6a): ¿pide herramienta? a tools. ¿Ya respondió? a END.
    mapa.add_conditional_edges('agente', tools_condition, {'tools': 'tools', END: END})
    mapa.add_edge('tools', 'agente')                          # del almacén se vuelve al agente
    return mapa.compile(checkpointer=InMemorySaver())         # con memoria por hilo


# ---------------------------------------------------------------------------
# 3. UN TURNO DE CONVERSACIÓN
# ---------------------------------------------------------------------------
def ejecutar(grafo, mensaje: str, thread_id: str, callbacks=None, email='ana@correo.com'):
    """Manda un mensaje al grafo y devuelve {'respuesta': texto, 'herramientas': [nombres]}.

    callbacks: aquí entra Langfuse (paso 1). Si es None, se ejecuta sin trazas.
    email: la "sesión iniciada" (como en la web). Lo fija nuestro código, nunca el modelo.
    """
    config = {'configurable': {'thread_id': thread_id},   # el hilo de esta conversación (S5, paso 5)
              'recursion_limit': 12}                       # tope de pasos por si se lía (S5, paso 6a)
    if callbacks:
        config['callbacks'] = callbacks                    # <- LA LÍNEA QUE CONECTA CON LANGFUSE
    # Contamos cuántos mensajes había antes, para quedarnos solo con los de este turno.
    antes = len(grafo.get_state(config).values.get('messages', []))
    r = grafo.invoke({'messages': [('human', mensaje)]}, config, context=Sesion(email))
    nuevos = r['messages'][antes:]
    herramientas = [m.name for m in nuevos if m.type == 'tool']   # qué herramientas se usaron en ESTE turno
    return {'respuesta': r['messages'][-1].text, 'herramientas': herramientas}


# ---------------------------------------------------------------------------
# 4. AYUDAS PARA LANGFUSE Y LANGSMITH
# ---------------------------------------------------------------------------
def hay_langfuse() -> bool:
    """¿Están las claves de Langfuse en el .env?"""
    return bool(os.getenv('LANGFUSE_PUBLIC_KEY') and os.getenv('LANGFUSE_SECRET_KEY'))


def avisar_sin_langfuse():
    print('[SIN LANGFUSE] Faltan LANGFUSE_PUBLIC_KEY y LANGFUSE_SECRET_KEY en el .env.')
    print('               Crea un proyecto en https://cloud.langfuse.com (región EU) y copia sus claves.')
    print('               El script sigue funcionando, pero no envía trazas.')


def hay_langsmith() -> bool:
    """¿Está la clave de LangSmith en el .env?"""
    return bool(os.getenv('LANGSMITH_API_KEY'))


# Un patrón que reconoce emails (algo@algo.algo).
EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+')


def enmascarar(data, **kwargs):
    """Tapa los emails ANTES de que salgan hacia Langfuse.
    Langfuse le pasa a esta función todo lo que va a guardar: textos, diccionarios y listas de mensajes.
    Por eso la función entra en cada diccionario y en cada lista hasta llegar a los textos."""
    if isinstance(data, str):
        return EMAIL.sub('[EMAIL]', data)
    if isinstance(data, dict):
        return {k: enmascarar(v) for k, v in data.items()}
    if isinstance(data, (list, tuple)):
        return [enmascarar(v) for v in data]
    return data


def prompt_langfuse(etiqueta: str):
    """Descarga de Langfuse el prompt 'pepito-sistema' que tenga esa etiqueta (production o staging).
    fallback: si Langfuse no responde, usamos el texto del código y la app no se cae."""
    from langfuse import get_client
    respaldo = PROMPT_V2 if etiqueta == 'staging' else PROMPT_V1
    p = get_client().get_prompt('pepito-sistema', label=etiqueta, fallback=respaldo)
    if getattr(p, 'is_fallback', False):
        print(f'[AVISO] Langfuse no ha devuelto el prompt {etiqueta}. Uso el del código.')
    return p


def enlace_traza(handler):
    """El enlace a la última traza que ha enviado este handler, para abrirla con un clic en clase."""
    from langfuse import get_client
    if handler and handler.last_trace_id:
        try:
            return get_client().get_trace_url(trace_id=handler.last_trace_id)   # pregunta a Langfuse el proyecto
        except Exception:
            return '(no disponible: busca la traza en Langfuse > Tracing)'      # sin red no rompemos la demo
    return None
