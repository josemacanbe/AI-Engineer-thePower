"""
PASO 2a · SACAR EL PROMPT DEL CÓDIGO
====================================
Sube a Langfuse las dos versiones del prompt 'pepito-sistema':
  versión 1 -> etiqueta production (la que usa la app)
  versión 2 -> etiqueta staging    (la que estamos probando)

Se ejecuta UNA vez, antes de clase. En clase se enseña en la web de Langfuse (Prompts > pepito-sistema).
También se podría hacer a mano desde esa misma web, sin código.
"""
from comun_s6 import PROMPT_V1, PROMPT_V2, avisar_sin_langfuse, hay_langfuse

NOMBRE = 'pepito-sistema'

if __name__ == '__main__':
    if not hay_langfuse():
        avisar_sin_langfuse()
        raise SystemExit(0)
    from langfuse import get_client
    langfuse = get_client()

    # Si ya están subidos, no volvemos a crear versiones (cada create_prompt crea una versión nueva).
    try:
        actual = langfuse.get_prompt(NOMBRE, label='staging', cache_ttl_seconds=0)
        if actual.prompt == PROMPT_V2:
            print(f'Ya estaban subidos (staging es la versión {actual.version}). No hago nada.')
            raise SystemExit(0)
    except SystemExit:
        raise
    except Exception:
        pass  # todavía no existe: lo creamos

    # create_prompt: nombre, texto con {{variables}}, etiquetas y un mensaje como el de un commit de git.
    v1 = langfuse.create_prompt(name=NOMBRE, prompt=PROMPT_V1, labels=['production'],
                                commit_message='v1: tono cercano, sin reglas extra')
    v2 = langfuse.create_prompt(name=NOMBRE, prompt=PROMPT_V2, labels=['staging'],
                                commit_message='v2: referencias, herramienta siempre y "no lo sé"')
    print(f'Subidas: versión {v1.version} (production) y versión {v2.version} (staging).')
    print('Míralas en Langfuse > Prompts > pepito-sistema.')
