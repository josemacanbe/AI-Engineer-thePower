"""
PASO 4 · LO MISMO EN LANGSMITH, SIN TOCAR EL GRAFO
==================================================
Qué enseña:
  - LangSmith es de los creadores de LangChain: con variables de entorno, LangChain y LangGraph
    mandan las trazas SOLOS. No hay callback ni nada en el config.
  - La evaluación sigue el mismo flujo que en Langfuse: dataset, función objetivo, evaluadores, experimento.

Ejecutar:  python s6\\paso4_langsmith.py
"""
import logging
import os
import uuid

# Al evaluar, el trazador de LangSmith a veces avisa de "No indexed run ID" en algunas llamadas internas.
# No afecta al resultado (las trazas y las notas se guardan), así que silenciamos ese aviso para la clase.
logging.getLogger('langchain_core.callbacks.manager').setLevel(logging.ERROR)

# Activar el trazado ANTES de importar LangChain (lo lee al arrancar).
# Lo normal es tenerlo en el .env: LANGSMITH_TRACING=true y LANGSMITH_PROJECT=pepito-s6.
os.environ.setdefault('LANGSMITH_TRACING', 'true')
os.environ.setdefault('LANGSMITH_PROJECT', 'pepito-s6')

from casos import CASOS                                                        # noqa: E402
from comun_s6 import PROMPT_V2, construir, ejecutar, hay_langsmith, rellenar   # noqa: E402
from juez import breve_ok, herramienta_ok, juzgar                                       # noqa: E402

DATASET = 'pepito-casos'

if __name__ == '__main__':
    if not hay_langsmith():
        print('[SIN LANGSMITH] Falta LANGSMITH_API_KEY en el .env.')
        print('                Crea la clave en https://smith.langchain.com > Settings > API Keys.')
        raise SystemExit(0)

    # 1) Una conversación normal. Fijaos: ejecutar() SIN callbacks. Aun así, la traza llega a LangSmith.
    grafo = construir(rellenar(PROMPT_V2))
    r = ejecutar(grafo, 'Consulta mi pedido PP-1001 y busca una alternativa a su pieza', 'langsmith-demo')
    print('Traza enviada a LangSmith (proyecto pepito-s6). Pepito:', r['respuesta'], '\n')

    # 2) El dataset: los mismos 12 casos. Si ya existe, no se vuelve a crear.
    from langsmith import Client
    client = Client()
    if not client.has_dataset(dataset_name=DATASET):
        ds = client.create_dataset(DATASET, description='12 preguntas de Recambios Pepito, con dos casos difíciles')
        client.create_examples(dataset_id=ds.id, examples=[
            {'inputs': {'pregunta': c['pregunta']},                                   # lo que entra
             'outputs': {'esperada': c['esperada'], 'herramienta': c['herramienta']}}  # la referencia
            for c in CASOS])

    # 3) La función objetivo: lo que se evalúa (pregunta -> respuesta). Cada caso en un hilo nuevo.
    def objetivo(inputs: dict) -> dict:
        return ejecutar(grafo, inputs['pregunta'], f'ls-{uuid.uuid4().hex[:8]}')

    # 4) Los evaluadores. LangSmith les pasa inputs, outputs (lo que devolvió objetivo) y reference_outputs.
    def correccion(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
        v = juzgar(inputs['pregunta'], reference_outputs['esperada'], outputs['respuesta'])   # el mismo juez
        return {'key': 'correccion', 'score': v.correcta, 'comment': v.razonamiento}

    def herramienta_correcta(outputs: dict, reference_outputs: dict) -> bool:
        return herramienta_ok(outputs['herramientas'], reference_outputs.get('herramienta'))  # la misma métrica

    def breve(outputs: dict) -> bool:
        return breve_ok(outputs['respuesta'])                                                   # la misma métrica

    # 5) El experimento: pasa los 12 casos, los puntúa y lo guarda en LangSmith.
    res = client.evaluate(objetivo, data=DATASET, evaluators=[correccion, herramienta_correcta, breve],
                          experiment_prefix='prompt-v2', max_concurrency=1)   # de uno en uno: sin avisos del tracer
    print('Experimento:', res.experiment_name)
    print('Míralo en LangSmith > Datasets & Experiments > pepito-casos.')
