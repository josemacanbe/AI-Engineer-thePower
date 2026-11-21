from dibujo import dibujar
from langchain.messages import AIMessage
from langchain.tools import tool
from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode
from langgraph.errors import GraphRecursionError

@tool
def comprobar() -> str:
    """Devuelve un dato local para reproducir un bucle sin gastar tokens."""
    print('[tool] comprobar')
    return 'Comprobado'

def agente(e):
    # Doble determinista del modelo, fallo del cableado, sin API.
    print('[agente] vuelve a pedir una herramienta')
    return {'messages': [AIMessage(content='', tool_calls=[
        {'name': 'comprobar', 'args': {}, 'id': str(len(e['messages']))}])]}

if __name__ == '__main__':
    mapa = StateGraph(MessagesState)
    mapa.add_node('agente', agente)
    mapa.add_node('tools', ToolNode([comprobar]))
    mapa.add_edge(START, 'agente')
    mapa.add_edge('agente', 'tools')  # Falta la decisión de terminar.
    mapa.add_edge('tools', 'agente')
    dibujar(mapa.compile(), 'grafo-bucle-falla', 'Paso 6a · bucle sin salida (fallo)')
    try:
        mapa.compile().invoke({'messages': [('human', 'Hola')]}, {'recursion_limit': 6})
        raise AssertionError('El bucle debería alcanzar el límite')
    except GraphRecursionError as error:
        print(type(error).__name__)
        print('FALLO ESPERADO. Te paso con una persona del equipo.')
