"""Paso 3. Deep research: dividir, buscar en paralelo y redactar con fuentes."""
import operator
import sys
import time
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from pydantic import BaseModel, Field

from comun import BUSQUEDA, LOCAL, MODELO, chat, cliente, coste_tokens, estructurar

MAX_SUBPREGUNTAS = 4       # LÍMITE 1: una petición de búsqueda por subpregunta
MAX_SEGUNDOS = 90          # LÍMITE 2: tiempo para buscar. Lo que no llegue, se declara sin confirmar

PREGUNTA = ("Tengo un Seat Ibiza de 2015 y en enero voy de Valencia al Pirineo. "
            "¿Qué reviso en la batería y los neumáticos, y qué me piden si hay nieve?")


class Plan(BaseModel):
    subpreguntas: list[str] = Field(description="De 3 a 4 preguntas concretas, independientes y buscables en la web")


class Investigacion(TypedDict, total=False):
    pregunta: str
    inicio: float
    subpreguntas: list[str]
    hallazgos: Annotated[list[dict], operator.add]   # cada búsqueda añade el suyo sin pisar a las demás
    coste: Annotated[float, operator.add]
    informe: str


def planificar(e: Investigacion) -> dict:
    if LOCAL:
        subs, coste = ["¿Cómo afecta el frío a la batería?", "¿Qué profundidad mínima deben tener los neumáticos?",
                       "¿Cuándo son obligatorias las cadenas en España?"], 0.0
    else:
        plan, coste = estructurar(Plan, "Divide esta petición en subpreguntas para buscar en la web. "
                                        f"Prioriza fuentes oficiales.\n\n{e['pregunta']}")
        subs = plan.subpreguntas
    return {"subpreguntas": subs[:MAX_SUBPREGUNTAS], "inicio": time.time(), "coste": coste}   # el límite lo pone el código


def repartir(e: Investigacion):
    """Un Send por subpregunta: LangGraph lanza un nodo 'buscar' para cada una, en paralelo."""
    return [Send("buscar", {"sub": s, "inicio": e["inicio"]}) for s in e["subpreguntas"]]


def buscar(e: dict) -> dict:
    sub = e["sub"]
    if LOCAL:
        return {"hallazgos": [{"sub": sub, "texto": "Dato de ejemplo grabado, sin valor real.",
                               "fuentes": [{"titulo": "Fuente simulada", "url": f"https://example.com/{len(sub)}"}]}]}
    quedan = MAX_SEGUNDOS - (time.time() - e["inicio"])
    if quedan < 5:
        return {"hallazgos": [{"sub": sub, "texto": "", "fuentes": [], "error": "sin tiempo"}]}
    try:
        r = cliente(quedan).responses.create(
            model=MODELO, reasoning={"effort": "low"},
            tools=[{"type": "web_search", "search_context_size": "low"}], tool_choice="required",
            input=f"Busca y responde en 3 frases, citando las fuentes: {sub}")
    except Exception as error:   # una búsqueda caída no tira el informe
        return {"hallazgos": [{"sub": sub, "texto": "", "fuentes": [], "error": type(error).__name__}]}
    citas = {a.url: a.title for item in r.output if item.type == "message"
             for parte in item.content for a in (getattr(parte, "annotations", None) or [])
             if a.type == "url_citation"}
    llamadas = sum(item.type == "web_search_call" for item in r.output)
    return {"hallazgos": [{"sub": sub, "texto": r.output_text, "llamadas": llamadas,
                           "fuentes": [{"titulo": t, "url": u} for u, t in citas.items()]}],
            "coste": coste_tokens(r.usage) + llamadas * BUSQUEDA}


def redactar(e: Investigacion) -> dict:
    buenos = [h for h in e["hallazgos"] if h["fuentes"]]          # sin fuente, no entra en el informe
    pendientes = [h["sub"] for h in e["hallazgos"] if not h["fuentes"]]
    fuentes = list({f["url"]: f for h in buenos for f in h["fuentes"]}.values())
    coste = 0.0
    if not buenos:
        texto = "No he podido confirmar nada con fuentes."
    elif LOCAL:
        texto = "Informe de ejemplo con los hallazgos simulados [1]."
    else:
        num = {f["url"]: i for i, f in enumerate(fuentes, 1)}
        material = "\n\n".join(
            f"{h['sub']}\n{h['texto']}\nFuentes: " + ", ".join(f"[{num[f['url']]}] {f['url']}" for f in h["fuentes"])
            for h in buenos)
        r = chat().invoke("Redacta un informe breve en español (máximo 180 palabras) para un cliente de una tienda de "
                          "recambios. Usa solo este material y cita con los números [n] que aparecen. No escribas URLs "
                          f"ni añadas datos.\n\nPetición: {e['pregunta']}\n\n{material}")
        texto, coste = r.text, coste_tokens(r.usage_metadata)
    # La lista de enlaces la escribe el código, solo con las citadas: ninguna URL sale inventada por el modelo.
    citadas = [f"[{i}] {' '.join(f['titulo'].split())[:80]} · {f['url']}"
               for i, f in enumerate(fuentes, 1) if f"[{i}]" in texto]
    if citadas:
        texto += "\n\nFuentes\n" + "\n".join(citadas)
    if pendientes:
        texto += "\n\nSin confirmar: " + "; ".join(pendientes)
    return {"informe": texto, "coste": coste}


def crear_investigador():
    g = StateGraph(Investigacion)
    for nodo in (planificar, buscar, redactar):
        g.add_node(nodo.__name__, nodo)
    g.add_edge(START, "planificar")
    g.add_conditional_edges("planificar", repartir, ["buscar"])
    g.add_edge("buscar", "redactar")      # redactar espera a todas las búsquedas
    g.add_edge("redactar", END)
    return g.compile()


if __name__ == "__main__":
    textos = [a for a in sys.argv[1:] if not a.startswith("--")]
    for a in sys.argv[1:]:
        if a.startswith("--segundos="):      # para forzar el límite en clase
            MAX_SEGUNDOS = int(a.split("=")[1])
    pregunta, t0, total = textos[0] if textos else PREGUNTA, time.time(), 0.0
    print("Cliente:", pregunta, "\n")
    for paso in crear_investigador().stream({"pregunta": pregunta}, stream_mode="updates"):
        for nodo, datos in paso.items():
            total += datos.get("coste", 0.0)
            marca = f"[{time.time() - t0:5.1f} s] {nodo}"
            if nodo == "planificar":
                print(marca, *(f"\n     · {s}" for s in datos["subpreguntas"]))
            elif nodo == "buscar":
                h = datos["hallazgos"][0]
                print(f"{marca}: {len(h['fuentes'])} fuentes, {h.get('llamadas', 0)} búsquedas · {h['sub'][:70]} {h.get('error', '')}")
            else:
                print(f"{marca}\n\n{datos['informe']}")
    print(f"\nCoste: {total:.4f} $")
