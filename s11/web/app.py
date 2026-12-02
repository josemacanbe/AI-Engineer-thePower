"""Recambios Pepito SL · Laboratorio de RAG (S11).

Compara, con la misma pregunta, tres formas de contestar:
  1. Sin RAG: solo el modelo, sin catálogo.
  2. RAG ingenuo: las fichas más parecidas, sin revisar, directas al modelo.
  3. CRAG: un grafo de LangGraph que decide si hace falta el catálogo,
     evalúa cada ficha (SKU, vigencia y cobertura), pregunta al proveedor
     lo que falta y responde citando la fuente de cada dato.

Arrancar desde la raíz del repositorio, con el entorno activado:
    python -m uvicorn app:app --app-dir s11/web --port 8011
y abrir http://127.0.0.1:8011

Con OPENAI_API_KEY en el .env de la raíz usa embeddings y GPT. Sin clave funciona en modo
local (búsqueda por palabras y respuestas de plantilla), igual que los pasos de clase.
"""

import inspect
import math
import os
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from catalogo_tienda import CATALOGO, NOMBRES_CAMPO, PEDIDOS, PROVEEDOR, Ficha

AQUI = Path(__file__).parent
load_dotenv(AQUI.parents[1] / ".env")
MODELO = os.getenv("PEPITO_MODELO", "openai:gpt-5.5")
TOP_K = 5
UMBRAL_PALABRAS = 2      # coincidencias mínimas para considerar relevante una ficha
UMBRAL_EMBEDDINGS = 0.35  # similitud coseno mínima con embeddings


# ------------------------------------------------------------------
# IA opcional: si la clave falla, la web sigue en modo local
# ------------------------------------------------------------------
IA = {"ok": False, "motivo": "Sin clave de OpenAI en el .env de la raíz", "llm": None, "emb": None, "vectores": []}


def preparar_ia():
    if not os.getenv("OPENAI_API_KEY"):
        return
    try:
        from langchain.chat_models import init_chat_model
        from langchain_openai import OpenAIEmbeddings

        emb = OpenAIEmbeddings(model="text-embedding-3-small")
        IA["vectores"] = emb.embed_documents([f.como_texto() for f in CATALOGO])
        IA.update(ok=True, motivo="", llm=init_chat_model(MODELO), emb=emb)
    except Exception:  # clave caducada, sin red...
        IA["motivo"] = "OpenAI no está disponible. Se ha activado el modo local."


preparar_ia()


def preguntar_modelo(sistema: str, pregunta: str) -> str:
    respuesta = IA["llm"].invoke([{"role": "system", "content": sistema}, {"role": "user", "content": pregunta}])
    return respuesta.text.strip()


# ------------------------------------------------------------------
# Utilidades de texto
# ------------------------------------------------------------------
PATRON_SKU = re.compile(r"\b[A-Z]{2}-\d{3}\b", re.IGNORECASE)
PATRON_PEDIDO = re.compile(r"\bPP-\d{4}\b", re.IGNORECASE)
VACIAS = {"el", "la", "los", "las", "de", "del", "y", "o", "a", "en", "para", "por", "con", "un", "una",
          "que", "es", "se", "mi", "me", "lo", "al", "tiene", "hay", "cual", "como", "esta", "este", "su",
          "sus", "le", "si", "no", "precio", "cuesta", "cuestan", "vale", "valen", "cuanto", "stock",
          "garantia", "uds", "compatible", "teneis", "tienes", "quiero", "necesito", "coche", "sirve"}
COCHES = {"ibiza": "Ibiza", "leon": "León", "polo": "Polo", "golf": "Golf", "fabia": "Fabia",
          "octavia": "Octavia", "mii": "Mii", "citigo": "Citigo"}
GENERAL = re.compile(r"^\W*(que es|que son|como funciona|para que sirve|explica|que diferencia|diferencia entre|por que)")


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in texto if not unicodedata.combining(c))


def palabras(texto: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", normalizar(texto)))


def ficha_json(ficha: Ficha) -> dict:
    return {"id": ficha.id, "sku": ficha.sku, "nombre": ficha.nombre, "categoria": ficha.categoria,
            "texto": ficha.texto, "hechos": ficha.hechos, "vigente": ficha.vigente,
            "fecha": ficha.fecha, "fuente": ficha.fuente}


# ------------------------------------------------------------------
# El grafo CRAG
# ------------------------------------------------------------------
class Estado(TypedDict, total=False):
    pregunta: str
    modo: str
    sku: str
    pedido: str
    campos: list[str]
    coche: str
    ruta: str
    motivo: str
    recuperadas: list[dict]
    decision: str
    evidencia: dict
    faltan: list[str]
    conflictos: list[str]
    candidatas: list[str]
    proveedor: list[str]
    respuesta: str


def interpretar(estado: Estado) -> dict:
    """Saca de la pregunta el SKU, el pedido, los campos que se piden y el coche."""
    pregunta = estado["pregunta"]
    tokens = palabras(pregunta)
    texto = normalizar(pregunta)
    skus = {s.upper() for s in PATRON_SKU.findall(pregunta)}
    pedido = next(iter(p.upper() for p in PATRON_PEDIDO.findall(pregunta)), "")
    skus.discard(pedido)
    campos = []
    if tokens & {"precio", "cuesta", "cuestan", "vale", "valen", "cuanto"}:
        campos.append("precio")
    if tokens & {"stock", "disponible", "disponibles", "quedan", "unidades", "disponibilidad"} or (
            skus and tokens & {"teneis", "tienes", "hay"}):
        campos.append("stock")
    if "garantia" in tokens:
        campos.append("garantia")
    if {"start", "stop"} <= tokens or "startstop" in tokens:
        campos.append("start_stop")
    if "homolog" in texto or tokens & {"legal", "itv"}:
        campos.append("homologada")
    coche = next((nombre for clave, nombre in COCHES.items() if clave in tokens), "")
    if tokens & {"compatible", "sirve", "valida", "montar", "monta"} or (skus and coche):
        campos.append("compatible")
    return {"sku": next(iter(skus)) if len(skus) == 1 else "", "pedido": pedido,
            "campos": campos, "coche": coche}


def puntuar(pregunta: str, modo: str) -> list[tuple[Ficha, float]]:
    """Ranking del catálogo. Con IA, similitud coseno de embeddings. Sin IA, palabras en común."""
    if modo == "ia":
        q = IA["emb"].embed_query(pregunta)
        nq = math.sqrt(sum(x * x for x in q))
        puntos = []
        for ficha, v in zip(CATALOGO, IA["vectores"]):
            nv = math.sqrt(sum(x * x for x in v))
            puntos.append((ficha, round(sum(a * b for a, b in zip(q, v)) / (nq * nv), 3)))
    else:
        consulta = palabras(pregunta) - VACIAS
        puntos = [(f, float(len(consulta & palabras(f.como_texto())))) for f in CATALOGO]
    return sorted(puntos, key=lambda p: p[1], reverse=True)


def umbral(modo: str) -> float:
    return UMBRAL_EMBEDDINGS if modo == "ia" else UMBRAL_PALABRAS


def router(estado: Estado) -> dict:
    """Decide si hace falta RAG: pedido → herramienta, cultura general → modelo, resto → catálogo."""
    if estado["pedido"]:
        return {"ruta": "pedido", "motivo": "Es un dato exacto de un pedido. Se consulta con una herramienta, no con RAG."}
    if estado["sku"]:
        return {"ruta": "catalogo", "motivo": f"Pregunta por la referencia {estado['sku']}. Hace falta el catálogo."}
    if GENERAL.search(normalizar(estado["pregunta"])):
        return {"ruta": "general", "motivo": "Es conocimiento general. El modelo ya lo sabe y el catálogo no aporta nada."}
    mejor = puntuar(estado["pregunta"], estado["modo"])[0][1]
    if mejor >= umbral(estado["modo"]):
        return {"ruta": "catalogo", "motivo": f"El catálogo tiene fichas relacionadas (mejor puntuación {mejor})."}
    return {"ruta": "general", "motivo": f"Ninguna ficha se parece lo suficiente (mejor puntuación {mejor}). Contesta el modelo."}


def recuperar(estado: Estado) -> dict:
    """Las TOP_K fichas más parecidas. Igual que un RAG normal: todavía sin revisar nada."""
    ranking = puntuar(estado["pregunta"], estado["modo"])[:TOP_K]
    return {"recuperadas": [{**ficha_json(f), "puntos": p} for f, p in ranking]}


def revisar(ficha: dict, estado: Estado) -> dict:
    """Las tres comprobaciones de clase sobre una ficha: identidad, vigencia y cobertura."""
    sku_ok = (ficha["sku"] == estado["sku"]) if estado["sku"] else None
    cubre = [c for c in estado.get("campos") or ["precio", "stock"] if c in ficha["hechos"]]
    relevante = ficha["puntos"] >= umbral(estado["modo"])
    motivos = []
    if sku_ok is False:
        motivos.append(f"otro SKU ({ficha['sku']})")
    if not ficha["vigente"]:
        motivos.append(f"obsoleta ({ficha['fecha']})")
    if estado["sku"] and sku_ok and ficha["vigente"] and not cubre:
        motivos.append("no tiene el dato pedido")
    if not estado["sku"] and not relevante:
        motivos.append("poco parecida")
    if not estado["sku"] and estado["coche"] and estado["coche"].lower() not in normalizar(ficha["hechos"].get("compatible", "")):
        motivos.append(f"no indica {estado['coche']}")
    return {"sku_ok": sku_ok, "vigente": ficha["vigente"], "cubre": cubre, "valida": not motivos, "motivos": motivos}


def seleccionar(fichas: list[dict], sku: str, campos: list[str]) -> tuple[dict, list[str]]:
    """Por cada campo, el valor de las fichas válidas. Si discrepan, el campo queda sin resolver."""
    evidencia, conflictos = {}, []
    for campo in campos:
        valores = {(f["hechos"][campo], f["id"]) for f in fichas
                   if f["sku"] == sku and f["vigente"] and campo in f["hechos"]}
        distintos = {valor for valor, _ in valores}
        if len(distintos) == 1:
            evidencia[campo] = sorted(valores)[0]
        elif len(distintos) > 1:
            conflictos.append(campo)
    return evidencia, conflictos


def evaluar(estado: Estado) -> dict:
    """Revisa cada ficha y decide: correcta, ambigua, incorrecta o sin resultado."""
    recuperadas = [{**f, "revision": revisar(f, estado)} for f in estado["recuperadas"]]
    if estado["sku"]:
        campos = estado["campos"] or ["precio", "stock"]
        evidencia, conflictos = seleccionar(recuperadas, estado["sku"], campos)
        faltan = [c for c in campos if c not in evidencia]
        decision = "correcta" if not faltan else ("ambigua" if evidencia else "incorrecta")
        return {"recuperadas": recuperadas, "campos": campos, "evidencia": evidencia,
                "faltan": faltan, "conflictos": conflictos, "decision": decision}
    candidatas = [f["id"] for f in recuperadas if f["revision"]["valida"]][:3]
    return {"recuperadas": recuperadas, "candidatas": candidatas, "evidencia": {}, "faltan": [],
            "conflictos": [], "decision": "correcta" if candidatas else "sin_resultado"}


def corregir(estado: Estado) -> dict:
    """Pregunta al proveedor SOLO por los campos que faltan y conserva lo que ya teníamos."""
    proveedor = [{**ficha_json(f), "puntos": None} for f in PROVEEDOR if f.sku == estado["sku"]]
    hallazgos, _ = seleccionar(proveedor, estado["sku"], estado["faltan"])
    evidencia = {**estado["evidencia"], **hallazgos}
    return {"evidencia": evidencia, "faltan": [c for c in estado["faltan"] if c not in evidencia],
            "proveedor": [f["id"] for f in proveedor]}


ETIQUETA = {"precio": "Precio", "stock": "Stock", "garantia": "Garantía", "start_stop": "Start-Stop",
            "compatible": "Compatibilidad", "homologada": "Homologación"}


def datos_verificados(estado: Estado) -> tuple[list[str], list[str]]:
    """Las frases que se pueden decir, cada una con su fuente, y lo que queda pendiente."""
    if estado.get("candidatas"):
        por_id = {f["id"]: f for f in estado["recuperadas"]}
        lineas = []
        for id_ in estado["candidatas"]:
            f = por_id[id_]
            extra = ", ".join(f"{NOMBRES_CAMPO[k].lower()} {v}" for k, v in f["hechos"].items()
                              if k in ("precio", "stock", "compatible"))
            lineas.append(f"{f['sku']} {f['nombre']}: {extra} [{id_}]")
        return lineas, []
    lineas = [f"{ETIQUETA[c]} de {estado['sku']}: {valor} [{fuente}]"
              for c, (valor, fuente) in estado.get("evidencia", {}).items()]
    if estado.get("coche") and "compatible" in estado.get("evidencia", {}):
        lista = estado["evidencia"]["compatible"][0]
        si = estado["coche"].lower() in normalizar(lista)
        lineas.append(f"El {estado['coche']} {'aparece' if si else 'NO aparece'} en la lista de compatibles")
    pendientes = [ETIQUETA[c].lower() for c in estado.get("faltan", [])]
    return lineas, pendientes


def responder(estado: Estado) -> dict:
    """Redacta la respuesta solo con datos verificados y citas. Si falta algo, lo dice."""
    if estado["decision"] == "sin_resultado":
        return {"respuesta": "No encuentro ninguna pieza vigente del catálogo que encaje con lo que buscas. "
                             "Si me das la referencia o el modelo de coche, lo reviso."}
    lineas, pendientes = datos_verificados(estado)
    plantilla = " ".join(lineas) + (f" No puedo confirmar todavía: {', '.join(pendientes)}." if pendientes else "")
    if estado["modo"] != "ia":
        return {"respuesta": plantilla}
    sistema = ("Eres el asistente de Recambios Pepito SL. Redacta la respuesta al cliente en dos o tres frases, "
               "en texto normal sin markdown, usando SOLO estos datos verificados. Copia el identificador de la "
               "fuente entre corchetes después de cada dato, por ejemplo [CAT-BT500]. Si hay pendientes, di "
               "claramente que no los puedes confirmar. No añadas ningún dato que no esté aquí.\n"
               f"Datos verificados:\n- " + "\n- ".join(lineas) +
               (f"\nPendientes: {', '.join(pendientes)}" if pendientes else ""))
    return {"respuesta": preguntar_modelo(sistema, estado["pregunta"])}


def general(estado: Estado) -> dict:
    """Sin RAG: conocimiento general que el modelo ya tiene."""
    if estado["modo"] != "ia":
        return {"respuesta": "Pregunta general. Aquí contestaría el modelo directamente, sin buscar en el catálogo "
                             "(activa el modo IA para verlo)."}
    return {"respuesta": preguntar_modelo(SISTEMA_SIN_RAG, estado["pregunta"])}


def pedido(estado: Estado) -> dict:
    """Herramienta: un dato exacto se consulta en la base de datos, no se busca por parecido."""
    datos = PEDIDOS.get(estado["pedido"])
    return {"respuesta": f"Pedido {estado['pedido']}: {datos} [BD-PEDIDOS]" if datos
            else f"No existe ningún pedido {estado['pedido']}."}


def crear_grafo():
    g = StateGraph(Estado)
    for nombre, funcion in NODOS.items():
        g.add_node(nombre, funcion)
    g.add_edge(START, "interpretar")
    g.add_edge("interpretar", "router")
    g.add_conditional_edges("router", lambda e: e["ruta"],
                            {"pedido": "pedido", "general": "general", "catalogo": "recuperar"})
    g.add_edge("recuperar", "evaluar")
    g.add_conditional_edges("evaluar", lambda e: e["decision"], {
        "correcta": "responder", "sin_resultado": "responder",
        "ambigua": "corregir", "incorrecta": "corregir"})
    g.add_edge("corregir", "responder")
    for final in ("responder", "general", "pedido"):
        g.add_edge(final, END)
    return g.compile()


NODOS = {"interpretar": interpretar, "router": router, "recuperar": recuperar, "evaluar": evaluar,
         "corregir": corregir, "responder": responder, "general": general, "pedido": pedido}
GRAFO = crear_grafo()


# ------------------------------------------------------------------
# Las otras dos formas de contestar, para comparar
# ------------------------------------------------------------------
SISTEMA_SIN_RAG = ("Eres el asistente de la tienda online de recambios Recambios Pepito SL. "
                   "Responde al cliente en dos o tres frases, en texto normal sin markdown.")


def sin_rag(pregunta: str, modo: str) -> dict:
    if modo != "ia":
        return {"respuesta": "Sin modelo no hay respuesta. Activa el modo IA para ver qué contesta solo de memoria.",
                "fuentes": []}
    return {"respuesta": preguntar_modelo(SISTEMA_SIN_RAG, pregunta), "fuentes": []}


def rag_ingenuo(pregunta: str, modo: str) -> dict:
    """Lo que hace un RAG montado deprisa: top 3 por parecido, sin mirar SKU, vigencia ni cobertura."""
    top = puntuar(pregunta, modo)[:3]
    fuentes = [{**ficha_json(f), "puntos": p} for f, p in top]
    if modo != "ia":
        primera = top[0][0]
        datos = ". ".join(f"{NOMBRES_CAMPO[k]}: {v}" for k, v in primera.hechos.items())
        return {"respuesta": f"{primera.sku} {primera.nombre}. {datos} [{primera.id}]", "fuentes": fuentes}
    contexto = "\n".join(f"[{f.id}] {f.como_texto()}" for f, _ in top)
    sistema = SISTEMA_SIN_RAG + f"\nUsa esta información del catálogo para responder:\n{contexto}"
    return {"respuesta": preguntar_modelo(sistema, pregunta), "fuentes": fuentes}


TITULOS = {"interpretar": "Interpretar la pregunta", "router": "¿Hace falta RAG?", "recuperar": "Recuperar fichas",
           "evaluar": "Evaluar la evidencia", "corregir": "Corregir con el proveedor",
           "responder": "Responder con citas", "general": "Modelo directo, sin RAG", "pedido": "Herramienta de pedidos"}


def describir(nodo: str, datos: dict) -> str:
    if nodo == "interpretar":
        partes = [f"SKU {datos['sku']}" if datos["sku"] else "sin SKU",
                  f"pedido {datos['pedido']}" if datos["pedido"] else "",
                  f"campos: {', '.join(datos['campos'])}" if datos["campos"] else "sin campos concretos",
                  f"coche: {datos['coche']}" if datos["coche"] else ""]
        return " · ".join(p for p in partes if p)
    if nodo == "router":
        return f"Ruta «{datos['ruta']}». {datos['motivo']}"
    if nodo == "recuperar":
        return ", ".join(f"{f['id']} ({f['puntos']})" for f in datos["recuperadas"])
    if nodo == "evaluar":
        validas = [f["id"] for f in datos["recuperadas"] if f["revision"]["valida"]]
        descartes = [f"{f['id']}: {', '.join(f['revision']['motivos'])}" for f in datos["recuperadas"]
                     if not f["revision"]["valida"]]
        texto = f"Decisión «{datos['decision']}». Válidas: {', '.join(validas) or 'ninguna'}."
        if datos.get("faltan"):
            texto += f" Faltan: {', '.join(datos['faltan'])}."
        if datos.get("conflictos"):
            texto += f" Datos contradictorios: {', '.join(datos['conflictos'])}."
        return texto + (f" Descartadas → {' | '.join(descartes)}" if descartes else "")
    if nodo == "corregir":
        conseguidos = ", ".join(f"{c} [{f}]" for c, (_, f) in datos["evidencia"].items())
        return (f"Consulta {', '.join(datos['proveedor']) or 'proveedor sin ficha'}. Evidencia: {conseguidos or 'ninguna'}."
                + (f" Sigue faltando: {', '.join(datos['faltan'])}." if datos["faltan"] else ""))
    return datos.get("respuesta", "")


def ejecutar_crag(pregunta: str, modo: str) -> dict:
    traza, estado = [], {"pregunta": pregunta, "modo": modo}
    for actualizacion in GRAFO.stream(estado, stream_mode="updates"):
        for nodo, datos in actualizacion.items():
            estado.update(datos)
            traza.append({"nodo": nodo, "titulo": TITULOS[nodo], "detalle": describir(nodo, datos)})
    return {"traza": traza, "estado": estado}


# ------------------------------------------------------------------
# La web
# ------------------------------------------------------------------
app = FastAPI(title="Recambios Pepito SL · Laboratorio RAG")


class Pregunta(BaseModel):
    texto: str
    modo: str = "ia"


@app.get("/")
def portada():
    return FileResponse(AQUI / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/api/estado")
def estado_web():
    return {"ia": IA["ok"], "motivo": IA["motivo"], "modelo": MODELO, "fichas": len(CATALOGO),
            "proveedor": len(PROVEEDOR)}


@app.get("/api/catalogo")
def catalogo():
    return {"catalogo": [ficha_json(f) for f in CATALOGO], "proveedor": [ficha_json(f) for f in PROVEEDOR]}


@app.get("/api/codigo")
def codigo():
    funciones = {**NODOS, "revisar": revisar, "seleccionar": seleccionar, "crear_grafo": crear_grafo,
                 "rag_ingenuo": rag_ingenuo}
    return {nombre: inspect.getsource(f) for nombre, f in funciones.items()}


@app.post("/api/preguntar")
def preguntar(p: Pregunta):
    modo = "ia" if p.modo == "ia" and IA["ok"] else "local"
    texto = p.texto.strip()[:300]
    with ThreadPoolExecutor(max_workers=3) as pool:
        f_sin = pool.submit(sin_rag, texto, modo)
        f_ing = pool.submit(rag_ingenuo, texto, modo)
        f_crag = pool.submit(ejecutar_crag, texto, modo)
        crag = f_crag.result()
        resultado = {"modo": modo, "sin_rag": f_sin.result(), "ingenuo": f_ing.result()}
    e = crag["estado"]
    resultado["crag"] = {
        "respuesta": e.get("respuesta", ""), "ruta": e.get("ruta"), "decision": e.get("decision"),
        "traza": crag["traza"], "recuperadas": e.get("recuperadas", []), "campos": e.get("campos", []),
        "evidencia": {c: {"valor": v, "fuente": f} for c, (v, f) in e.get("evidencia", {}).items()},
        "faltan": e.get("faltan", []), "conflictos": e.get("conflictos", []),
        "candidatas": e.get("candidatas", []), "sku": e.get("sku", ""), "coche": e.get("coche", ""),
    }
    return resultado
