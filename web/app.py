"""Recambios Pepito SL · la web con el chatbot (todo lo de la clase junto).

Arrancar desde la carpeta pepito:
    pip install fastapi uvicorn
    python -m uvicorn web.app:app --reload
y abrir http://127.0.0.1:8000
"""
import secrets
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from langchain.agents import create_agent
from langchain.agents.middleware import ModelRequest, SummarizationMiddleware, dynamic_prompt
from langchain.tools import ToolRuntime, tool
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.checkpoint.memory import InMemorySaver

CARPETA = Path(__file__).parent.parent
load_dotenv(CARPETA / ".env")
MODELO = "openai:gpt-5.5"

# ------------------------------------------------------------------
# "BASE DE DATOS" de la tienda (en una web real, esto sería PostgreSQL)
# ------------------------------------------------------------------
CLIENTES = {
    "ana@correo.com": {"nombre": "Ana", "password": "1234"},
    "luis@correo.com": {"nombre": "Luis", "password": "1234"},
}
PEDIDOS = {
    "ana@correo.com": [
        {"id": "PP-1001", "estado": "Enviado", "llega": "jueves 6 de noviembre", "piezas": "PF-102 Pastillas Ferodo"},
        {"id": "PP-0987", "estado": "Entregado", "llega": "entregado el 20 de octubre", "piezas": "FA-310 Filtro de aceite"},
    ],
    "luis@correo.com": [
        {"id": "PP-1002", "estado": "Preparando", "llega": "lunes 10 de noviembre", "piezas": "BT-500 Batería Varta"},
    ],
}
SESIONES: dict[str, str] = {}  # token de sesión -> email (lo pone la web al iniciar sesión)

# ------------------------------------------------------------------
# RAG: el catálogo troceado y convertido en vectores (paso 5)
# ------------------------------------------------------------------
texto_catalogo = (CARPETA / "catalogo.md").read_text(encoding="utf-8")
trozos = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=0).create_documents([texto_catalogo])
store = InMemoryVectorStore.from_documents(trozos, OpenAIEmbeddings(model="text-embedding-3-small"))
UMBRAL = 0.45


# ------------------------------------------------------------------
# CONTEXTO: lo que sabe la web de quien está chateando.
# Lo pone el código a partir de la sesión, NUNCA lo escribe el cliente en el chat.
# ------------------------------------------------------------------
@dataclass
class Contexto:
    email: str | None = None
    nombre: str | None = None


# ------------------------------------------------------------------
# HERRAMIENTAS (paso 4)
# ------------------------------------------------------------------
@tool
def buscar_piezas(consulta: str) -> str:
    """Busca en el catálogo de Recambios Pepito las piezas relacionadas con lo que
    pide el cliente (una pieza, un modelo de coche o un síntoma de avería).
    Devuelve las fichas con referencia, precio y stock."""
    resultados = store.similarity_search_with_score(consulta, k=3)
    fichas = [f.page_content for f, puntuacion in resultados if puntuacion >= UMBRAL]
    return "\n\n".join(fichas) or "No hay ninguna pieza del catálogo relacionada con eso."


@tool
def mis_pedidos(runtime: ToolRuntime[Contexto]) -> str:
    """Devuelve los pedidos del cliente que está chateando: número, estado,
    fecha de llegada y contenido."""
    email = runtime.context.email  # sale de la sesión iniciada, no del chat
    if email is None:
        return "El cliente NO ha iniciado sesión. Dile que inicie sesión para ver sus pedidos."
    lineas = [f"{p['id']}: {p['estado']} ({p['llega']}). {p['piezas']}" for p in PEDIDOS.get(email, [])]
    return "\n".join(lineas) or "Este cliente no tiene pedidos."


# ------------------------------------------------------------------
# MIDDLEWARE: el system prompt cambia según haya sesión o no
# ------------------------------------------------------------------
BASE = (
    "Eres el asistente de la tienda online Recambios Pepito SL. Responde en dos o tres frases, "
    "con lo que te devuelvan tus herramientas y lo que el cliente te haya dicho en esta conversación. "
    "Para piezas usa buscar_piezas. Para pedidos usa SIEMPRE mis_pedidos, aunque antes en la conversación haya dicho que no había sesión: el cliente puede haber iniciado sesión después. No inventes precios ni estados. "
    "Escribe en texto normal, sin markdown ni asteriscos. "
    "Envíos a península en 24-48 h, gratis desde 50 €, si no 4,95 €. Devoluciones en 14 días, pieza sin montar. "
    "Teléfono 960 00 00 00. Si te preguntan algo que no sea de recambios ni de la tienda, "
    "di amablemente que solo puedes ayudar con eso."
)


@dynamic_prompt
def prompt_segun_sesion(request: ModelRequest) -> str:
    ctx = request.runtime.context
    if ctx.nombre:
        return BASE + f" El cliente ha iniciado sesión y se llama {ctx.nombre}. Salúdale por su nombre."
    return BASE + " El cliente no ha iniciado sesión."


# ------------------------------------------------------------------
# EL AGENTE: todo junto
# ------------------------------------------------------------------
agente = create_agent(
    model=MODELO,
    tools=[buscar_piezas, mis_pedidos],
    context_schema=Contexto,
    checkpointer=InMemorySaver(),  # memoria por conversación (paso 3)
    middleware=[
        prompt_segun_sesion,
        SummarizationMiddleware(model=MODELO, trigger=("messages", 20), keep=("messages", 10)),
    ],
)

# ------------------------------------------------------------------
# LA WEB (FastAPI): así se publica hoy un agente, en vez de LangServe
# ------------------------------------------------------------------
app = FastAPI(title="Recambios Pepito SL")


class Login(BaseModel):
    email: str
    password: str


class Mensaje(BaseModel):
    texto: str
    conversacion: str
    token: str | None = None


@app.get("/")
def portada():
    return FileResponse(Path(__file__).parent / "index.html")


@app.get("/api/catalogo")
def catalogo():
    fichas = []
    for bloque in texto_catalogo.split("## ")[1:]:
        cabecera, _, resto = bloque.partition("\n")
        ref, _, nombre = cabecera.partition(" · ")
        partes = [p.strip() for p in resto.strip().split(". ")]
        fichas.append({"ref": ref.strip(), "nombre": nombre.strip(), "detalle": resto.strip(),
                       "precio": next((p for p in partes if "€" in p), "")})
    return fichas


@app.post("/api/login")
def login(datos: Login):
    cliente = CLIENTES.get(datos.email.strip().lower())
    if cliente is None or cliente["password"] != datos.password:
        return {"ok": False, "error": "Email o contraseña incorrectos"}
    token = secrets.token_hex(16)
    SESIONES[token] = datos.email.strip().lower()
    return {"ok": True, "token": token, "nombre": cliente["nombre"]}


@app.post("/api/chat")
def chat(m: Mensaje):
    email = SESIONES.get(m.token or "")
    contexto = Contexto(email=email, nombre=CLIENTES[email]["nombre"] if email else None)
    config = {"configurable": {"thread_id": m.conversacion}, "recursion_limit": 10}

    antes = len(agente.get_state(config).values.get("messages", []))
    r = agente.invoke({"messages": [{"role": "user", "content": m.texto}]}, config, context=contexto)
    nuevos = r["messages"][antes:]
    herramientas = [tc["name"] for msg in nuevos for tc in (getattr(msg, "tool_calls", None) or [])]
    return {"respuesta": r["messages"][-1].text, "herramientas": herramientas}
