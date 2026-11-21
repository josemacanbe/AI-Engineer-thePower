from dibujo import dibujar
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.checkpoint.memory import InMemorySaver
from comun import modelo, mensajes

def construir():
    llm = modelo()
    def chatbot(e):
        return {'messages': [llm.invoke(mensajes(e))]}
    mapa = StateGraph(MessagesState)
    mapa.add_node('chatbot', chatbot)
    mapa.add_edge(START, 'chatbot')
    mapa.add_edge('chatbot', END)
    return mapa.compile(checkpointer=InMemorySaver())

if __name__ == '__main__':
    grafo = construir()
    dibujar(grafo, 'grafo-memoria', 'Paso 5 · chatbot con checkpointer')
    for hilo, texto in [('ana', 'Soy Ana'), ('ana', '¿Cómo me llamo?'),
                        ('luis', '¿Cómo me llamo?')]:
        config = {'configurable': {'thread_id': hilo}}
        r = grafo.invoke({'messages': [('human', texto)]}, config)
        print(hilo, texto, '=>', r['messages'][-1].text)
    snap = grafo.get_state({'configurable': {'thread_id': 'ana'}})
    print('get_state Ana', len(snap.values['messages']), 'mensajes')
    for m in snap.values['messages']:
        print(m.type, m.text)
    assert len(snap.values['messages']) == 4
    luis = grafo.get_state({'configurable': {'thread_id': 'luis'}})
    assert len(luis.values['messages']) == 2
    assert not any('Soy Ana' in m.text for m in luis.values['messages'])
    print('Siguiente nodo', snap.next)
