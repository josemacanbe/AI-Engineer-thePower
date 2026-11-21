from dibujo import dibujar
from typing import TypedDict, Literal
from pathlib import Path
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from comun import modelo, REGLAS

class Estado(TypedDict):
    mensaje: str
    intencion: str
    respuesta: str

class Consulta(BaseModel):
    tipo: Literal['pieza', 'pedido', 'devolucion', 'otro'] = Field(
        description='pieza incluye averías; pedido consulta un pedido; '
                    'devolucion quiere devolver una compra; otro es ajeno a la tienda')

def construir():
    import sys
    reglas = '--reglas' in sys.argv
    llm = modelo()
    clasificador = llm.with_structured_output(Consulta)
    def clasificar(e):
        texto = e['mensaje'].lower()
        if reglas:
            tipo = ('devolucion' if 'devolver' in texto else 'pedido' if 'pedido' in texto
                    else 'pieza' if any(x in texto for x in ['arranca', 'pieza']) else 'otro')
        else:
            tipo = clasificador.invoke(e['mensaje']).tipo
        print('[router]', tipo)
        return {'intencion': tipo}
    def pieza(e):
        if reglas:
            return {'respuesta': 'Dime el modelo y año del coche para buscar la pieza.'}
        r = llm.invoke([('system', REGLAS), ('human', e['mensaje'])])
        return {'respuesta': r.text}
    mapa = StateGraph(Estado)
    mapa.add_node('clasificar', clasificar)
    mapa.add_node('pieza', pieza)
    mapa.add_node('pedido', lambda e: {'respuesta': 'Inicia sesión para consultar tu pedido.'})
    mapa.add_node('devolucion', lambda e: {'respuesta': '14 días, pieza sin montar y embalaje original.'})
    mapa.add_node('otro', lambda e: {'respuesta': 'Solo puedo ayudar con Recambios Pepito.'})
    mapa.add_edge(START, 'clasificar')
    rutas = {x: x for x in ('pieza', 'pedido', 'devolucion', 'otro')}
    mapa.add_conditional_edges('clasificar', lambda e: e['intencion'], rutas)
    for nodo in rutas:
        mapa.add_edge(nodo, END)
    return mapa.compile()

if __name__ == '__main__':
    grafo = construir()
    dibujar(grafo, 'grafo-router', 'Paso 4 · router con cuatro caminos')
    for texto in ['No arranca mi coche', '¿Dónde está mi pedido?',
                  'Quiero devolver las pastillas', 'Recomiéndame una película']:
        print('Cliente', texto)
        print(grafo.invoke({'mensaje': texto})['respuesta'])
