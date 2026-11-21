from dibujo import dibujar
from herramientas import Sesion, tramitar_devolucion
from langgraph.types import Command
from paso6b_herramientas_bien import construir

if __name__ == '__main__':
    grafo = construir(extras=[tramitar_devolucion])
    dibujar(grafo, 'grafo-streaming', 'Paso 8 · el grafo completo')
    config = {'configurable': {'thread_id': 'ana-stream'}, 'recursion_limit': 12}
    entrada = {'messages': [('human',
        'Consulta PP-1001 y busca una alternativa a su referencia con las herramientas.')]}
    # updates muestra cambios, values el estado completo y messages los fragmentos del LLM.
    for modo, dato in grafo.stream(entrada, config,
            context=Sesion('ana@correo.com'), stream_mode=['updates', 'values', 'messages']):
        if modo == 'updates':
            print('UPDATE', ', '.join(dato))
        elif modo == 'values':
            print('VALUES', len(dato.get('messages', [])), 'mensajes')
        else:
            fragmento, meta = dato
            if fragmento.text:
                print('FRAGMENTO', meta.get('langgraph_node'), repr(fragmento.text))
    print('FIN', grafo.get_state(config).next)

    # El mismo grafo conserva herramientas, memoria y aprobación.
    pausa = grafo.invoke({'messages': [('human',
        'Usa tramitar_devolucion para iniciar la devolución de PP-1001.')]},
        config, context=Sesion('ana@correo.com'))
    assert '__interrupt__' in pausa
    print('PAUSA', pausa['__interrupt__'][0].value)
    fin = grafo.invoke(Command(resume=False), config, context=Sesion('ana@correo.com'))
    print('REANUDADO', fin['messages'][-1].text)
    print('FIN', grafo.get_state(config).next)
