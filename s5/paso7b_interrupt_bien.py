from dibujo import dibujar
from langgraph.types import Command
from herramientas import Sesion, tramitar_devolucion
from paso6b_herramientas_bien import construir

if __name__ == '__main__':
    grafo = construir(extras=[tramitar_devolucion])
    dibujar(grafo, 'grafo-interrupt', 'Paso 7b · agente con confirmación humana')
    for hilo, decision in [('ana-confirma', True), ('ana-cancela', False)]:
        config = {'configurable': {'thread_id': hilo}, 'recursion_limit': 12}
        r = grafo.invoke({'messages': [('human',
            'Usa tramitar_devolucion para iniciar la devolución de PP-1001.')]},
            config, context=Sesion('ana@correo.com'))
        if '__interrupt__' not in r:
            raise AssertionError('El modelo no ha solicitado la herramienta sensible')
        print('PAUSA', r['__interrupt__'][0].value)
        print('Pendiente', grafo.get_state(config).next)
        r = grafo.invoke(Command(resume=decision), config, context=Sesion('ana@correo.com'))
        print('DECISIÓN', decision)
        print(r['messages'][-1].text)
        print('Pendiente', grafo.get_state(config).next)
