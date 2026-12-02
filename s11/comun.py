"""Recuperación, evaluación y respuesta con funciones separadas para la clase."""

import re
import unicodedata
from typing import TypedDict

from langchain_core.runnables import RunnableLambda

from datos import CATALOGO, PROVEEDOR, Ficha


SIN_EVIDENCIA = "No tengo evidencia suficiente para confirmar la consulta."
PATRON_SKU = re.compile(r"\b[A-Z]{2}-\d{3}\b", re.IGNORECASE)


class Estado(TypedDict, total=False):
    pregunta: str
    sku: str
    campos: list[str]
    recuperadas: list[tuple[Ficha, int]]
    decision: str
    faltan: list[str]
    evidencia: dict[str, tuple[str, str]]
    consulto_proveedor: bool
    respuesta: str


def palabras(texto: str) -> set[str]:
    normalizado = unicodedata.normalize("NFKD", texto.lower())
    sin_tildes = "".join(c for c in normalizado if not unicodedata.combining(c))
    return set(re.findall(r"[a-z0-9]+", sin_tildes))


def interpretar(pregunta: str) -> dict:
    referencias = set(PATRON_SKU.findall(pregunta.upper()))
    tokens = palabras(pregunta)
    campos = []
    if tokens & {"precio", "cuesta", "vale"}:
        campos.append("precio")
    if {"start", "stop"} <= tokens or "startstop" in tokens:
        campos.append("start_stop")
    if tokens & {"garantia"}:
        campos.append("garantia")
    return {"sku": next(iter(referencias)) if len(referencias) == 1 else "", "campos": campos}


def recuperar(estado: Estado, catalogo=CATALOGO, k=3) -> dict:
    """Ranking léxico simple. Puntos de coincidencia, sin probabilidad ni unidad."""
    consulta = palabras(estado["pregunta"])
    ranking = [
        (ficha, len(consulta & palabras(f"{ficha.sku} {ficha.texto}")))
        for ficha in catalogo
    ]
    ranking.sort(key=lambda resultado: resultado[1], reverse=True)
    return {"recuperadas": [(f, puntos) for f, puntos in ranking if puntos][:k]}


def seleccionar(fichas: list[Ficha], estado: Estado, campos: list[str]) -> dict:
    """Acepta hechos vigentes del SKU pedido. Si hay desacuerdo, deja el campo sin resolver."""
    evidencia = {}
    for campo in campos:
        candidatas = [
            (f.hechos[campo], f.id)
            for f in fichas
            if f.sku == estado["sku"] and f.vigente and campo in f.hechos
        ]
        if len({valor for valor, _ in candidatas}) == 1:
            evidencia[campo] = candidatas[0]
    return evidencia


def evaluar(estado: Estado) -> dict:
    campos = estado["campos"]
    evidencia = seleccionar([f for f, _ in estado["recuperadas"]], estado, campos)
    faltan = [campo for campo in campos if campo not in evidencia]
    if not estado["sku"] or not campos:
        decision = "aclarar"
    elif not faltan:
        decision = "correcta"
    elif evidencia:
        decision = "ambigua"
    else:
        decision = "incorrecta"
    return {"evidencia": evidencia, "faltan": faltan, "decision": decision}


def corregir(estado: Estado, proveedor=PROVEEDOR) -> dict:
    hallazgos = seleccionar(list(proveedor), estado, estado["faltan"])
    return {"evidencia": {**estado["evidencia"], **hallazgos}, "consulto_proveedor": True}


def responder(estado: Estado) -> dict:
    if estado["decision"] == "aclarar":
        return {"respuesta": "Indica un solo SKU y si quieres consultar precio, Start-Stop o garantía."}
    evidencia = estado["evidencia"]
    partes = [f"{nombre}: {valor} [{fuente}]" for nombre, (valor, fuente) in evidencia.items()]
    faltan = [nombre for nombre in estado["campos"] if nombre not in evidencia]
    if faltan:
        partes.append(f"{SIN_EVIDENCIA} Pendiente: {', '.join(faltan)}.")
    return {"respuesta": " ".join(partes)}


def respuesta_base(estado: Estado) -> dict:
    """Control deliberadamente ingenuo: presenta lo del primer resultado sin validar."""
    if not estado["recuperadas"]:
        return {"respuesta": SIN_EVIDENCIA, "evidencia": {}}
    ficha, _ = estado["recuperadas"][0]
    campos = {c: (ficha.hechos[c], ficha.id) for c in estado["campos"] if c in ficha.hechos}
    return {
        "respuesta": f"{ficha.sku}. {ficha.texto} {ficha.hechos} [{ficha.id}]",
        "evidencia": campos,
    }


# El baseline y el grafo comparten el mismo recuperador.
rag_base = (
    RunnableLambda(lambda q: {"pregunta": q, **interpretar(q)})
    | RunnableLambda(lambda estado: {**estado, **recuperar(estado)})
    | RunnableLambda(lambda estado: {**estado, **respuesta_base(estado)})
)


PREGUNTA = "¿La batería BT-500 admite Start-Stop?"


def imprimir_recuperadas(estado: Estado) -> None:
    for ficha, puntos in estado["recuperadas"]:
        vigencia = "vigente" if ficha.vigente else "obsoleta"
        print(f"  {puntos} puntos | {ficha.id} | {vigencia} | {ficha.texto}")
