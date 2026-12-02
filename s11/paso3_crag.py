"""Paso 3. Rutear en LangGraph, consultar otra fuente y citar evidencias."""

import argparse

from langgraph.graph import END, START, StateGraph

from comun import Estado, PREGUNTA, corregir, evaluar, interpretar, recuperar, responder


def crear_grafo():
    grafo = StateGraph(Estado)
    grafo.add_node("interpretar", lambda e: interpretar(e["pregunta"]))
    grafo.add_node("recuperar", recuperar)
    grafo.add_node("evaluar", evaluar)
    grafo.add_node("corregir", corregir)
    grafo.add_node("responder", responder)
    grafo.add_edge(START, "interpretar")
    grafo.add_edge("interpretar", "recuperar")
    grafo.add_edge("recuperar", "evaluar")
    grafo.add_conditional_edges("evaluar", lambda e: e["decision"], {
        "correcta": "responder",
        "ambigua": "corregir",
        "incorrecta": "corregir",
        "aclarar": "responder",
    })
    grafo.add_edge("corregir", "responder")
    grafo.add_edge("responder", END)
    return grafo.compile()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pregunta", nargs="?", default=PREGUNTA)
    parser.add_argument("--grafo", action="store_true", help="Imprime el diagrama Mermaid.")
    args = parser.parse_args()
    grafo = crear_grafo()
    if args.grafo:
        print(grafo.get_graph().draw_mermaid())
    else:
        print(f"Cliente: {args.pregunta}")
        for actualizacion in grafo.stream({"pregunta": args.pregunta}, stream_mode="updates"):
            for nodo, datos in actualizacion.items():
                if nodo == "recuperar":
                    datos = [(f.id, puntos) for f, puntos in datos["recuperadas"]]
                print(f"[{nodo}] {datos}")
