from dibujo import dibujar
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command

class Estado(TypedDict):
    resultado: str

def confirmar(e):
    decision = interrupt('¿Confirmas la devolución simulada?')
    return {'resultado': 'Confirmada' if decision is True else 'Cancelada'}

if __name__ == '__main__':
    mapa = StateGraph(Estado)
    mapa.add_node('confirmar', confirmar)
    mapa.add_edge(START, 'confirmar')
    mapa.add_edge('confirmar', END)
    grafo = mapa.compile()  # El fallo está aquí, falta persistencia.
    dibujar(grafo, 'grafo-interrupt-falla', 'Paso 7a · pausa sin checkpointer (fallo)')
    config = {'configurable': {'thread_id': 'ana'}}
    print('Primera llamada', grafo.invoke({'resultado': 'pendiente'}, config))
    try:
        print('Reanudación', grafo.invoke(Command(resume=True), config))
        raise AssertionError('No debería poder reanudar sin checkpoint')
    except RuntimeError as error:
        print(type(error).__name__, str(error))
        print('FALLO ESPERADO. La pausa no se ha guardado.')
