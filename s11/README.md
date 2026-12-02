# RAG avanzado con Recambios Pepito SL

Seguimos el catálogo de la S4. Un cliente pregunta si la batería BT-500 admite Start-Stop. El primer resultado habla de la pieza correcta, pero está obsoleto. Entre los resultados también hay una ficha vigente de otra batería y una ficha vigente que solo da el precio de la BT-500.

## Ejecutar la práctica

Desde la raíz de Recambios Pepito SL, con Python 3.12 y el entorno virtual activo.

```powershell
python -m pip install -r s11/requirements.txt
python s11/paso1_rag_base.py
python s11/paso2_evaluar.py
python s11/paso3_crag.py
python s11/paso4_comparar.py
```

| Paso | Qué mirar |
|---|---|
| 1 · RAG base | Mismo recuperador que el grafo. La primera ficha devuelve un «sí» respaldado por una ficha obsoleta. |
| 2 · Evaluación | SKU, vigencia y cobertura por campo. Las decisiones correcta, incorrecta y ambigua describen el contexto local. |
| 3 · Corrección | LangGraph consulta el snapshot del proveedor solo cuando falta un dato. El nodo final cita cada hecho y deja explícitos los huecos. |
| 4 · Comparación | Nueve casos preparados para comprobar fuentes, valores, abstención y llamadas al proveedor. |

```powershell
python s11/paso3_crag.py "¿Precio de BT-500 y admite Start-Stop?"
python s11/paso3_crag.py "¿Precio y garantía de la FH-330?"
python s11/paso3_crag.py --grafo
```

El recuperador usa coincidencia léxica y el evaluador aplica reglas sobre fichas estructuradas. La respuesta es extractiva. La fuente externa es un snapshot ficticio incluido en `datos.py`, así que la sesión funciona sin claves, modelo remoto ni búsqueda real. El objetivo es observar las decisiones y el efecto de la evidencia con resultados repetibles. Los 9 casos son una prueba de comportamiento, con un baseline deliberadamente ingenuo y corpus pequeño.

En el paper, el evaluador puntúa la relevancia, se filtran fragmentos y se puede ampliar con búsqueda web. Aquí conservamos esa idea, usando los hechos de las fichas de recambios como fragmentos y al proveedor autorizado como segunda fuente. En producción, también habría que medir los fallos del evaluador con preguntas independientes y definir cómo se resuelven discrepancias entre fuentes. [Paper de CRAG](https://arxiv.org/abs/2401.15884).

## Laboratorio web

Abre el [laboratorio RAG](web/) para comparar las tres estrategias con la misma pregunta e inspeccionar el grafo y sus fuentes.

## Material de clase y práctica de EventHub

[Presentación](../materiales/s11-rag-avanzado/RAG-avanzado.pdf) · [Vídeo Evolución de RAG](../materiales/s11-rag-avanzado/evolucion-de-rag.mp4)

Usa el [enunciado](../materiales/s11-rag-avanzado/ejercicio-eventhub.md). Puedes partir del esquema de estado y las rutas del paso 3.
