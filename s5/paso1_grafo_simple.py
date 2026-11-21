from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class Estado(TypedDict):
    mensaje: str
    respuesta: str

def recibir(estado: Estado):
    print('1. recibir', estado['mensaje'])
    return {'respuesta': 'Bienvenido a Recambios Pepito'}

def responder(estado: Estado):
    print('2. responder', estado['respuesta'])
    return {'respuesta': estado['respuesta'] + '. ¿Qué pieza necesitas?'}

def construir():
    mapa = StateGraph(Estado)
    mapa.add_node('recibir', recibir)
    mapa.add_node('responder', responder)
    mapa.add_edge(START, 'recibir')
    mapa.add_edge('recibir', 'responder')
    mapa.add_edge('responder', END)
    return mapa.compile()

if __name__ == '__main__':
    print(construir().invoke({'mensaje': 'Hola'}))
