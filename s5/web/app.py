"""Web de Pepito 2.0 · el agente de la S4 construido a mano con LangGraph.

Arrancar desde la raíz del repositorio con el entorno virtual activado:
    python s5\\web\\app.py            (modelo real, gpt-5.5)
    python s5\\web\\app.py --local    (respaldo determinista, sin API)
y abrir http://127.0.0.1:8001
"""
import json
import secrets
import sys
from pathlib import Path

S5 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S5))

from fastapi import FastAPI
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from langchain.messages import SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.runtime import Runtime
from langgraph.types import Command

from comun import REGLAS, modelo
from herramientas import Sesion, buscar_piezas, consultar_pedido, tramitar_devolucion

CLIENTES = {
    "ana@correo.com": {"password": "1234", "nombre": "Ana"},
    "luis@correo.com": {"password": "1234", "nombre": "Luis"},
}
SESIONES: dict[str, str] = {}

EXTRA = ("\nSi el cliente quiere devolver un pedido, llama directamente a tramitar_devolucion. "
         "La confirmación la pide el sistema, no la pidas tú por texto.")


# ---------- El grafo: lo mismo que los pasos 6b y 7b ----------
def construir():
    tools = [consultar_pedido, buscar_piezas, tramitar_devolucion]
    llm = modelo().bind_tools(tools)

    def agente(estado: MessagesState, runtime: Runtime[Sesion]):
        quien = (f"Cliente con sesión iniciada: {runtime.context.email}."
                 if runtime.context.email else
                 "El cliente NO ha iniciado sesión. Para pedidos o devoluciones, pídele que inicie sesión.")
        sistema = SystemMessage(content=REGLAS + EXTRA + "\n" + quien)
        return {"messages": [llm.invoke([sistema] + estado["messages"])]}

    mapa = StateGraph(MessagesState, context_schema=Sesion)
    mapa.add_node("agente", agente)
    mapa.add_node("tools", ToolNode(tools))
    mapa.add_edge(START, "agente")
    mapa.add_conditional_edges("agente", tools_condition, {"tools": "tools", END: END})
    mapa.add_edge("tools", "agente")
    return mapa.compile(checkpointer=InMemorySaver())


grafo = construir()

# S6 · Observabilidad opcional: python s5\web\app.py --langfuse (con las claves en el .env)
LANGFUSE = None
IDS = {"ana@correo.com": "cliente-001", "luis@correo.com": "cliente-002"}  # nunca el email en la traza
if "--langfuse" in sys.argv:
    import re
    from langfuse import Langfuse
    from langfuse.langchain import CallbackHandler

    def _tapar(data, **kw):  # los emails no salen hacia Langfuse (Langfuse la llama con data=...)
        if isinstance(data, str):
            return re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[EMAIL]", data)
        if isinstance(data, dict):
            return {k: _tapar(v) for k, v in data.items()}
        if isinstance(data, (list, tuple)):
            return [_tapar(v) for v in data]
        return data

    # Proveedor de trazas propio para Langfuse: así las peticiones HTTP de FastAPI no se cuelan
    # como "padre" de la traza del agente (si no, Langfuse no la muestra).
    from opentelemetry.sdk.trace import TracerProvider
    Langfuse(mask=_tapar, tracer_provider=TracerProvider())
    LANGFUSE = CallbackHandler


# ---------- Streaming hacia la web ----------
def evento(**datos):
    return "data: " + json.dumps(datos, ensure_ascii=False) + "\n\n"


def recorrer(entrada, conversacion: str, token: str | None, inicio: str = "agente"):
    email = SESIONES.get(token or "", "")
    config = {"configurable": {"thread_id": conversacion}, "recursion_limit": 12}
    if LANGFUSE:  # S6: con --langfuse cada turno se ve como traza, agrupada por conversación
        config["callbacks"] = [LANGFUSE()]
        config["metadata"] = {"langfuse_session_id": conversacion,
                              "langfuse_user_id": IDS.get(email, "sin-sesion"),
                              "langfuse_tags": ["pepito", "web"]}
    yield evento(tipo="nodo", nodo=inicio)
    try:
        for modo, dato in grafo.stream(entrada, config, context=Sesion(email),
                                       stream_mode=["updates", "messages"]):
            if modo == "messages":
                trozo, meta = dato
                if meta.get("langgraph_node") == "agente" and trozo.text:
                    yield evento(tipo="texto", texto=trozo.text)
                continue
            for nodo, cambio in dato.items():
                if nodo == "__interrupt__":
                    continue
                ultimo = (cambio or {}).get("messages", [None])[-1]
                if nodo == "agente":
                    llamadas = [t["name"] for t in (getattr(ultimo, "tool_calls", None) or [])]
                    if llamadas:
                        yield evento(tipo="pide", herramientas=llamadas)
                        yield evento(tipo="nodo", nodo="tools")
                    else:
                        yield evento(tipo="nodo", nodo="END")
                elif nodo == "tools":
                    for m in (cambio or {}).get("messages", []):
                        yield evento(tipo="resultado", herramienta=m.name, texto=m.text)
                    yield evento(tipo="nodo", nodo="agente")
        estado = grafo.get_state(config)
        if estado.interrupts:
            yield evento(tipo="pausa", **estado.interrupts[0].value)
        yield evento(tipo="fin", mensajes=len(estado.values.get("messages", [])),
                     siguiente=list(estado.next))
    except Exception as e:  # en clase, mejor enseñar el error que colgarse
        yield evento(tipo="error", texto=f"{type(e).__name__}: {e}")


# ---------- API ----------
app = FastAPI(title="Recambios Pepito 2.0")


class Login(BaseModel):
    email: str
    password: str


class Mensaje(BaseModel):
    texto: str
    conversacion: str
    token: str | None = None


class Decision(BaseModel):
    conversacion: str
    confirmar: bool
    token: str | None = None


@app.get("/")
def portada():
    return FileResponse(Path(__file__).parent / "index.html")


@app.post("/api/login")
def login(d: Login):
    email = d.email.strip().lower()
    cliente = CLIENTES.get(email)
    if cliente is None or cliente["password"] != d.password:
        return {"ok": False, "error": "Email o contraseña incorrectos"}
    token = secrets.token_hex(16)
    SESIONES[token] = email
    return {"ok": True, "token": token, "nombre": cliente["nombre"]}


@app.post("/api/chat")
def chat(m: Mensaje):
    entrada = {"messages": [("human", m.texto)]}
    return StreamingResponse(recorrer(entrada, m.conversacion, m.token), media_type="text/event-stream")


@app.post("/api/reanudar")
def reanudar(d: Decision):
    return StreamingResponse(recorrer(Command(resume=d.confirmar), d.conversacion, d.token, "tools"),
                             media_type="text/event-stream")


if __name__ == "__main__":
    import uvicorn
    print("Web de Pepito 2.0 en http://127.0.0.1:8001", "(RESPALDO LOCAL)" if "--local" in sys.argv else "")
    uvicorn.run(app, host="127.0.0.1", port=8001)
