"""Paso 4. Todo en un grafo: imagen, voz, herramientas, investigación y memoria."""
import operator
import sys
from typing import Annotated, Literal, TypedDict

from langchain.messages import AIMessage, HumanMessage, SystemMessage
from langchain.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel, Field

from comun import AQUI, LOCAL, chat, coste_tokens, estructurar
from paso1_imagen import BATERIAS, equivalente, leer_etiqueta
from paso2_voz import AVISO, hablar, transcribir
from paso3_investigar import crear_investigador

PEDIDOS = {"PP-1001": "Enviado, pieza PF-102"}   # en LangGraph comprobábamos además de quién es el pedido


@tool
def consultar_pedido(id_pedido: str) -> str:
    """Devuelve el estado de un pedido con formato PP-1001."""
    return PEDIDOS.get(id_pedido.upper(), "Pedido no encontrado")


@tool
def consultar_bateria(referencia: str) -> str:
    """Devuelve capacidad, Start-Stop y precio de una batería del catálogo, por ejemplo BT-550."""
    return str(BATERIAS.get(referencia.upper(), "Referencia no encontrada"))


HERRAMIENTAS = [consultar_pedido, consultar_bateria]


class Estado(TypedDict, total=False):
    entrada: dict                                   # {"tipo": texto|imagen|audio, "texto": ..., "archivo": ...}
    messages: Annotated[list, add_messages]
    foto: dict                                      # lo leído de la última foto, NO la foto
    por_voz: bool
    ruta: str
    coste: Annotated[float, operator.add]


class Ruta(BaseModel):
    ruta: Literal["pepito", "investigar"] = Field(description=(
        "pepito: charla, pedidos, catálogo o la foto ya leída. "
        "investigar: hace falta información externa de varias fuentes, como normativa o preparar un viaje"))


def preparar_entrada(e: Estado) -> dict:
    """Todo acaba siendo texto. El resto del grafo no sabe si llegó una foto o un audio."""
    ent, cambios, coste = e["entrada"], {}, 0.0
    texto = ent.get("texto", "")
    if ent["tipo"] == "audio":
        texto, coste = transcribir(ent["archivo"])
    elif ent["tipo"] == "imagen":
        etiqueta, coste = leer_etiqueta(ent["archivo"])
        cambios["foto"] = {**etiqueta.model_dump(), "pieza_equivalente": equivalente(etiqueta)}
    return {**cambios, "messages": [HumanMessage(texto)], "por_voz": ent["tipo"] == "audio", "coste": coste}


def decidir(e: Estado) -> dict:
    ultimo = e["messages"][-1].text
    if LOCAL:
        return {"ruta": "investigar" if "Pirineo" in ultimo else "pepito"}
    r, coste = estructurar(Ruta, [SystemMessage("Elige la ruta para el último mensaje del cliente de una tienda de recambios."),
                                  HumanMessage(ultimo)])
    return {"ruta": r.ruta, "coste": coste}


def pepito(e: Estado) -> dict:
    if LOCAL:
        return {"messages": [respuesta_grabada(e)]}
    reglas = ("Eres Pepito, de Recambios Pepito SL. Responde en español, en dos frases como mucho. "
              "Usa las herramientas para pedidos y baterías. Si no sabes algo, dilo. "
              f"Última foto leída del cliente: {e.get('foto', 'ninguna')}")
    r = chat().bind_tools(HERRAMIENTAS).invoke([SystemMessage(reglas)] + e["messages"])
    return {"messages": [r], "coste": coste_tokens(r.usage_metadata)}


def respuesta_grabada(e: Estado) -> AIMessage:
    ultimo = e["messages"][-1]
    if ultimo.type == "tool":
        return AIMessage(f"Según la tienda: {ultimo.text}")
    if "PP-1001" in ultimo.text:
        return AIMessage("", tool_calls=[{"name": "consultar_pedido", "args": {"id_pedido": "PP-1001"}, "id": "local-1"}])
    foto = e.get("foto")
    if foto and "año" in ultimo.text:
        return AIMessage(f"En la etiqueta pone {foto['fecha']}.")
    return AIMessage(f"Por tu foto, te vale la {foto['pieza_equivalente']}." if foto else "¿En qué te ayudo?")


investigador = crear_investigador()


def investigar(e: Estado) -> dict:
    """El subgrafo tiene su propio estado. Aquí traducimos de uno a otro."""
    r = investigador.invoke({"pregunta": e["messages"][-1].text})
    return {"messages": [AIMessage(r["informe"])], "coste": r.get("coste", 0.0)}


def responder_voz(e: Estado) -> dict:
    (AQUI / "salidas").mkdir(exist_ok=True)
    try:
        mp3 = hablar(e["messages"][-1].text, AQUI / "salidas" / "pepito.mp3")
        if mp3:
            print(f"  [audio] salidas/{mp3.name} · {AVISO}")
    except Exception as error:   # si la voz falla, el cliente ya tiene el texto
        print("  [audio] no disponible:", type(error).__name__)
    return {"por_voz": False}


def tras_responder(e: Estado) -> str:
    return "responder_voz" if e["por_voz"] else END


def tras_pepito(e: Estado) -> str:
    return "tools" if tools_condition(e) == "tools" else tras_responder(e)


def crear_pepito():
    g = StateGraph(Estado)
    for nodo in (preparar_entrada, decidir, pepito, investigar, responder_voz):
        g.add_node(nodo.__name__, nodo)
    g.add_node("tools", ToolNode(HERRAMIENTAS))
    g.add_edge(START, "preparar_entrada")
    g.add_edge("preparar_entrada", "decidir")
    g.add_conditional_edges("decidir", lambda e: e["ruta"], ["pepito", "investigar"])
    g.add_conditional_edges("pepito", tras_pepito, ["tools", "responder_voz", END])
    g.add_edge("tools", "pepito")
    g.add_conditional_edges("investigar", tras_responder, ["responder_voz", END])
    g.add_edge("responder_voz", END)
    return g.compile(checkpointer=InMemorySaver())


TURNOS = [
    {"tipo": "imagen", "archivo": AQUI / "bateria.png", "texto": "Esta es la batería que llevo. ¿Cuál me vale?"},
    {"tipo": "audio", "archivo": AQUI / "nota-voz.wav"},
    {"tipo": "texto", "texto": "Volviendo a la foto del principio, ¿de qué año es mi batería?"},
    {"tipo": "texto", "texto": "Voy en enero al Pirineo con un Ibiza de 2015. Investiga qué exige la normativa si hay nieve y qué reviso."},
]

if __name__ == "__main__":
    grafo = crear_pepito()
    if "--grafo" in sys.argv:
        print(grafo.get_graph(xray=True).draw_mermaid())   # xray abre el subgrafo investigar
        raise SystemExit
    hilo = {"configurable": {"thread_id": "ana"}, "recursion_limit": 15}
    turnos = TURNOS[:3] if "--sin-investigar" in sys.argv else TURNOS
    for n, entrada in enumerate(turnos, 1):
        antes = grafo.get_state(hilo).values.get("coste", 0.0)
        print(f"\n=== Turno {n} · {entrada['tipo']} ===")
        camino = [nodo for paso in grafo.stream({"entrada": entrada}, hilo, stream_mode="updates") for nodo in paso]
        e = grafo.get_state(hilo).values
        dicho = [m for m in e["messages"] if m.type == "human"][-1].text
        print("Cliente:", dicho, "\nCamino:", " > ".join(camino), "\nPepito:", e["messages"][-1].text)
        print(f"Coste del turno: {e['coste'] - antes:.4f} $")
    print(f"\nCoste de la conversación: {grafo.get_state(hilo).values['coste']:.4f} $ (sin la voz de salida)")
