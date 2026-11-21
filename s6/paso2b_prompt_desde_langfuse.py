"""
PASO 2b · EL CÓDIGO PIDE UNA ETIQUETA, NO UN TEXTO
==================================================
Qué enseña:
  - El texto del prompt ya no está en el código: se descarga de Langfuse por etiqueta.
  - Si alguien mueve la etiqueta production a otra versión (en la web), la app cambia SIN desplegar.
  - Cada traza guarda qué versión del prompt usó.

Ejecutar:
  python s6\\paso2b_prompt_desde_langfuse.py            -> etiqueta production (v1)
  python s6\\paso2b_prompt_desde_langfuse.py --staging  -> etiqueta staging (v2)
"""
import sys
from comun_s6 import (DATOS, PROMPT_V1, VARIABLES, avisar_sin_langfuse, construir, ejecutar, enlace_traza,
                      hay_langfuse, prompt_langfuse, rellenar)

# La misma pregunta para las dos versiones. La v2 debería dar referencia (PF-102) y precio.
PREGUNTA = '¿Cuáles son las pastillas delanteras más baratas para un Seat Ibiza de 2015?'

if __name__ == '__main__':
    etiqueta = 'staging' if '--staging' in sys.argv else 'production'

    if not hay_langfuse():   # sin claves: usamos el prompt del código para que el script funcione igual
        avisar_sin_langfuse()
        r = ejecutar(construir(rellenar(PROMPT_V1)), PREGUNTA, 'prompt-local')
        print('Pepito:', r['respuesta'])
        raise SystemExit(0)

    from langfuse import get_client, propagate_attributes
    from langfuse.langchain import CallbackHandler

    # 1) Descargar el prompt por ETIQUETA. Se cachea: no hay una llamada a Langfuse por cada mensaje.
    #    Si Langfuse no responde, prompt_langfuse() usa el texto del código (fallback).
    p = prompt_langfuse(etiqueta)
    # 2) Rellenar las {{variables}}: marca, tono y los datos de la tienda.
    sistema = p.compile(**VARIABLES, datos=DATOS)
    print(f'Prompt pepito-sistema · etiqueta {etiqueta} · versión {p.version}\n')

    handler = CallbackHandler()
    # 3) prompt=p enlaza la traza con esta versión: en Langfuse se ve qué prompt produjo cada respuesta.
    with propagate_attributes(session_id=f'prompt-{etiqueta}', user_id='demo',
                              tags=['pepito', 's6', etiqueta], prompt=p):
        r = ejecutar(construir(sistema), PREGUNTA, f'prompt-{etiqueta}', [handler])
    print('Cliente:', PREGUNTA)
    print('Pepito:', r['respuesta'])
    print('Traza:', enlace_traza(handler))
    get_client().flush()
