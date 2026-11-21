"""
PASO 1 · TRAZAS DEL GRAFO EN LANGFUSE
=====================================
Qué enseña:
  - El grafo de la S5 no se toca. Solo añadimos un callback (CallbackHandler).
  - Cada traza lleva quién (user_id), en qué conversación (session_id) y etiquetas (tags).
  - Los emails se tapan ANTES de salir hacia Langfuse (mask).

Ejecutar:  python s6\\paso1_trazas_langfuse.py
Reserva R4 (plan B visto en la traza):  python s6\\paso1_trazas_langfuse.py --forzar-fallo
"""
from comun_s6 import (PROMPT_V1, avisar_sin_langfuse, construir, ejecutar, enlace_traza, enmascarar,
                      hay_langfuse, rellenar)

# Dos conversaciones de prueba. Cada tupla: (thread_id, user_id, email de la sesión, mensajes).
#   - Ana: una avería (sin herramientas) y su pedido con alternativa (dos herramientas).
#   - Luis: escribe su email en el chat (para ver la máscara) y pide el pedido de Ana (acceso denegado).
CONVERSACIONES = [
    ('hilo-ana', 'cliente-001', 'ana@correo.com',
     ['Por las mañanas no me arranca el coche',
      'Consulta mi pedido PP-1001 y busca una alternativa a su pieza']),
    ('hilo-luis', 'cliente-002', 'luis@correo.com',
     ['Hola, soy luis@correo.com. ¿Cómo va el pedido PP-1001?']),
]

def turno(grafo, texto, thread_id, user_id, email, handler):
    """Un turno, con Langfuse si hay handler. Ver los comentarios 3) más abajo."""
    if not handler:
        return ejecutar(grafo, texto, thread_id, None, email)
    from langfuse import propagate_attributes
    # 3) El contexto de la traza:
    #    session_id = el thread_id -> en Langfuse > Sessions se ve la conversación entera.
    #    user_id    = un id INTERNO, nunca el email (es un dato personal guardado en un tercero).
    #    tags       = etiquetas para filtrar (versión, entorno, experimento...).
    with propagate_attributes(user_id=user_id, session_id=thread_id, tags=['pepito', 's6']):
        return ejecutar(grafo, texto, thread_id, [handler], email)   # <- callbacks=[handler]


if __name__ == '__main__':
    import sys
    if '--forzar-fallo' in sys.argv:
        # Reserva R4: una sola pregunta. El plan gratuito de Gemini corta si le hacemos muchas llamadas seguidas.
        CONVERSACIONES = [CONVERSACIONES[0][:3] + (CONVERSACIONES[0][3][:1],)]

    # El mismo grafo de la S5 con el prompt v1.
    grafo = construir(rellenar(PROMPT_V1))

    handler = None
    if hay_langfuse():
        from langfuse import Langfuse, get_client
        from langfuse.langchain import CallbackHandler
        # 1) Creamos el cliente de Langfuse con la máscara: todo lo que salga pasa antes por enmascarar().
        Langfuse(mask=enmascarar)
        # 2) El callback: lo único que conecta el grafo con Langfuse. Lee las claves del .env.
        handler = CallbackHandler()
    else:
        avisar_sin_langfuse()

    for thread_id, user_id, email, mensajes in CONVERSACIONES:
        for texto in mensajes:
            try:
                r = turno(grafo, texto, thread_id, user_id, email, handler)
            except Exception as error:
                # Si fallan OpenAI y todos los respaldos: un mensaje fijo y seguimos. La app no se cae.
                print(f'[{thread_id}] Cliente: {texto}')
                print(f'[{thread_id}] [TODOS LOS MODELOS HAN FALLADO] {type(error).__name__}')
                print(f'[{thread_id}] Pepito: Ahora mismo no puedo responder. Llámanos al 960 00 00 00.')
                if handler:
                    print(f'[{thread_id}] Traza (con el error en rojo): {enlace_traza(handler)}')
                print()
                continue
            print(f'[{thread_id}] Cliente: {texto}')
            print(f'[{thread_id}] Herramientas: {r["herramientas"] or "ninguna"}')
            print(f'[{thread_id}] Pepito: {r["respuesta"]}')
            if handler:
                print(f'[{thread_id}] Traza: {enlace_traza(handler)}')   # clic y se abre en Langfuse
            print()

    if handler:
        # Las trazas se envían en segundo plano. flush() espera a que salgan antes de cerrar el script.
        get_client().flush()
        print('Listo. En Langfuse: Tracing (una traza por turno) y Sessions (una por conversación).')
