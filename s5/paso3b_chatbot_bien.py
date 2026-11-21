from dibujo import dibujar
from typing import TypedDict, Annotated
from langchain.messages import AnyMessage, HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from comun import modelo, mensajes

class Estado(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]

def construir():
    llm = modelo()
    def chatbot(estado):
        return {'messages': [llm.invoke(mensajes(estado))]}
    mapa = StateGraph(Estado)
    mapa.add_node('chatbot', chatbot)
    mapa.add_edge(START, 'chatbot')
    mapa.add_edge('chatbot', END)
    return mapa.compile()

if __name__ == '__main__':
    import sys
    grafo = construir()
    dibujar(grafo, 'grafo-paso3b', 'Paso 3b · chatbot con add_messages')
    estado = {'messages': []}
    preguntas = ['Soy Ana. Salúdame.', '¿Qué nombre te he dicho?']
    if '--chat' in sys.argv:
        preguntas = iter(lambda: input('Tú (salir para terminar)> '), 'salir')
    for texto in preguntas:
        # Sin checkpointer, reenviamos explícitamente el historial.
        estado['messages'].append(HumanMessage(content=texto))
        estado = grafo.invoke(estado)
        print('Cliente', texto)
        print('Pepito', estado['messages'][-1].text)
        print('Mensajes conservados', len(estado['messages']))
