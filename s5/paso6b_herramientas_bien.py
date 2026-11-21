from dibujo import dibujar
from pathlib import Path
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import InMemorySaver
from comun import modelo, mensajes
from herramientas import Sesion, consultar_pedido, buscar_piezas

def construir(extras=()):
    tools = [consultar_pedido, buscar_piezas, *extras]
    llm = modelo().bind_tools(tools)
    def agente(e):
        return {'messages': [llm.invoke(mensajes(e))]}
    mapa = StateGraph(MessagesState, context_schema=Sesion)
    mapa.add_node('agente', agente)
    mapa.add_node('tools', ToolNode(tools))
    mapa.add_edge(START, 'agente')
    mapa.add_conditional_edges('agente', tools_condition, {'tools': 'tools', END: END})
    mapa.add_edge('tools', 'agente')
    return mapa.compile(checkpointer=InMemorySaver())

if __name__ == '__main__':
    grafo = construir()
    dibujar(grafo, 'grafo-herramientas', 'Paso 6b · agente con herramientas')
    for hilo, texto in [
        ('ana', 'Consulta mi pedido PP-1001 y busca una alternativa a su referencia de pieza. Usa ambas herramientas.'),
        ('intruso', 'Consulta mi pedido PP-1002 usando consultar_pedido.')]:
        r = grafo.invoke({'messages': [('human', texto)]},
            {'configurable': {'thread_id': hilo}, 'recursion_limit': 12},
            context=Sesion('ana@correo.com'))
        resultados = [m for m in r['messages'] if m.type == 'tool']
        if hilo == 'ana':
            assert [m.name for m in resultados] == ['consultar_pedido', 'buscar_piezas']
        else:
            assert resultados and 'Acceso denegado' in resultados[-1].text
        for m in r['messages']:
            print(m.type, m.text, getattr(m, 'tool_calls', ''))

