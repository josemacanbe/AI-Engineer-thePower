"""
PASO 3 · DATASET Y EVALUACIÓN: ¿LA V2 ES MEJOR O SOLO NOS LO PARECE?
====================================================================
Las mismas 12 preguntas (casos.py) contra el prompt v1 (production) y el v2 (staging).
Cada respuesta recibe tres notas (juez.py):
  herramienta_correcta  métrica de código: ¿usó la herramienta que tocaba?
  breve                 métrica de código: ¿cabe en un chat (máximo 300 caracteres)?
  correccion            LLM como juez: ¿dice lo mismo que la respuesta esperada?

Al final imprime una tabla con la media de cada métrica para cada versión.
En Langfuse: Datasets > pepito-casos, los dos experimentos lado a lado, caso a caso.

Tarda unos minutos: 24 conversaciones + 24 veredictos, uno detrás de otro.
"""
import uuid
from casos import CASOS
from comun_s6 import (DATOS, PROMPT_V1, PROMPT_V2, VARIABLES, avisar_sin_langfuse, construir, ejecutar,
                      hay_langfuse, prompt_langfuse, rellenar)
from juez import breve_ok, herramienta_ok, juzgar

DATASET = 'pepito-casos'
LF = hay_langfuse()   # con claves, todo queda guardado en Langfuse; sin claves, se evalúa igual en local

if LF:
    from langfuse import Evaluation, get_client, propagate_attributes
    from langfuse.langchain import CallbackHandler
    langfuse = get_client()
else:
    avisar_sin_langfuse()


def nota(nombre, valor, comentario=None):
    """Una nota. Con Langfuse es un objeto Evaluation (se guarda como score en la traza)."""
    return Evaluation(name=nombre, value=float(valor), comment=comentario) if LF else (nombre, float(valor), comentario)


# ---- Los dos evaluadores. Langfuse los llama con cada caso: input, output, expected_output y metadata. ----
def ev_herramienta(*, input, output, expected_output, metadata=None, **kwargs):
    """Métrica de código. La herramienta esperada viaja en la metadata de cada caso del dataset."""
    esperada = (metadata or {}).get('herramienta')
    return nota('herramienta_correcta', herramienta_ok(output['herramientas'], esperada))


def ev_breve(*, input, output, **kwargs):
    """Métrica de código: ¿la respuesta es corta? Es lo que la v2 promete mejorar."""
    return nota('breve', breve_ok(output['respuesta']))


def ev_correccion(*, input, output, expected_output, **kwargs):
    """LLM como juez. El razonamiento del juez queda como comentario de la nota (se lee en Langfuse)."""
    v = juzgar(input, expected_output, output['respuesta'])
    return nota('correccion', v.correcta, v.razonamiento)


def preparar_dataset():
    """Crea el dataset pepito-casos en Langfuse la primera vez. Si ya existe, lo reutiliza
    (y si quedó a medias, añade los casos que falten)."""
    from langfuse.api import NotFoundError
    try:
        ds = langfuse.get_dataset(DATASET)
    except NotFoundError:
        langfuse.create_dataset(name=DATASET, description='12 preguntas de Recambios Pepito, con dos casos difíciles')
        ds = None
    if ds is None or len(ds.items) < len(CASOS):
        hechas = {i.input for i in ds.items} if ds else set()
        for c in CASOS:
            if c['pregunta'] not in hechas:
                # Cada caso: la pregunta (input), la respuesta esperada y, en metadata, la herramienta esperada.
                langfuse.create_dataset_item(dataset_name=DATASET, input=c['pregunta'], expected_output=c['esperada'],
                                             metadata={'herramienta': c['herramienta']})
        ds = langfuse.get_dataset(DATASET)
    return ds


def ejecutar_version(nombre, etiqueta):
    """Pasa los 12 casos por el grafo con el prompt de esa etiqueta y devuelve las notas de cada caso."""
    if LF:
        p = prompt_langfuse(etiqueta)                           # el prompt viene de Langfuse (paso 2)
        grafo = construir(p.compile(**VARIABLES, datos=DATOS))
    else:
        grafo = construir(rellenar(PROMPT_V2 if etiqueta == 'staging' else PROMPT_V1))

    def tarea(*, item, **kwargs):
        """Lo que se evalúa: una pregunta del dataset -> respuesta del agente. Cada caso en un hilo nuevo."""
        pregunta = item.input if LF else item['input']
        hilo = f'eval-{uuid.uuid4().hex[:8]}'
        if not LF:
            return ejecutar(grafo, pregunta, hilo)
        with propagate_attributes(prompt=p, tags=['pepito', 's6', 'eval', etiqueta]):   # enlaza con la versión
            return ejecutar(grafo, pregunta, hilo, [CallbackHandler()])

    if LF:
        # run_experiment: pasa cada caso por tarea(), aplica los evaluadores y lo guarda todo como un experimento.
        res = preparar_dataset().run_experiment(name=nombre, task=tarea,
                                                evaluators=[ev_herramienta, ev_breve, ev_correccion])
        return [r.evaluations for r in res.item_results]

    # Sin Langfuse: el mismo bucle, a mano y en local.
    filas = []
    for c in CASOS:
        out = tarea(item={'input': c['pregunta']})
        filas.append([ev_herramienta(input=c['pregunta'], output=out, expected_output=c['esperada'],
                                     metadata={'herramienta': c['herramienta']}),
                      ev_breve(input=c['pregunta'], output=out),
                      ev_correccion(input=c['pregunta'], output=out, expected_output=c['esperada'])])
    return filas


def medias(filas):
    """De las notas caso a caso a la media de cada métrica (1 = acierto, 0 = fallo)."""
    tot = {}
    for evals in filas:
        for e in evals:
            n, v = (e.name, e.value) if LF else (e[0], e[1])
            tot.setdefault(n, []).append(v)
    return {n: sum(v) / len(v) for n, v in tot.items()}


if __name__ == '__main__':
    resultados = {}
    for nombre, etiqueta in [('prompt-v1', 'production'), ('prompt-v2', 'staging')]:
        print(f'Ejecutando {nombre} ({etiqueta}) sobre {len(CASOS)} casos...')
        resultados[nombre] = medias(ejecutar_version(nombre, etiqueta))
    # La tabla que piden en el ejercicio: media de cada métrica para cada versión.
    print('\n| Métrica | prompt-v1 | prompt-v2 |')
    print('|---|---|---|')
    for m in ['herramienta_correcta', 'breve', 'correccion']:
        print(f"| {m} | {resultados['prompt-v1'].get(m, 0):.0%} | {resultados['prompt-v2'].get(m, 0):.0%} |")
    if LF:
        langfuse.flush()
        print('\nEn Langfuse > Datasets > pepito-casos tienes los dos experimentos lado a lado.')
