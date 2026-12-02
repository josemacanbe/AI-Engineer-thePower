# EventHub · Confirmar antes de responder

**Tiempo.** 10 minutos de trabajo y 5 de revisión. Puedes usar pseudocódigo o adaptar los nodos de `s11/paso3_crag.py`.

Un concierto de EventHub ha cambiado de recinto. El buscador sigue devolviendo la ficha anterior de EVT-204. Queremos contestar usando datos vigentes y citando su procedencia.

| Fuente | ID | Evento | Vigente | Dato |
|---|---|---|---|---|
| Local, ficha antigua | EH-204-A | EVT-204 | No | Recinto Pabellón Sur |
| Local, ficha de entradas | EH-204-P | EVT-204 | Sí | Precio 35 € |
| Local, evento vecino | EH-205 | EVT-205 | Sí | Recinto Teatro Central |
| Organizador | ORG-204-R | EVT-204 | Sí | Recinto Sala Norte |

## Qué tienes que construir

1. Recupera candidatos y clasifica el contexto como suficiente, parcial o insuficiente. Comprueba evento, vigencia y campo.
2. Consulta la fuente del organizador si falta evidencia. Si no aparece el dato, responde con lo que sí tienes y deja el campo pendiente.
3. Haz visibles tanto la decisión como los IDs usados. Limita el flujo a una consulta de respaldo.

## Consultas que debes probar

| Consulta | Qué debe demostrar |
|---|---|
| ¿Cuánto cuesta EVT-204? | El precio sale del catálogo sin consultar al organizador. |
| ¿Dónde se celebra EVT-204? | La ficha antigua queda fuera y se usa el recinto del organizador. |
| ¿Precio y accesibilidad de EVT-204? | El precio conserva su cita y se declara que falta información sobre accesibilidad. |

**Entrega.** El diagrama o las funciones de evaluación y enrutado, más las tres salidas con la ruta tomada y la fuente de cada dato. Como reto extra, introduce dos recintos vigentes contradictorios y muestra cómo actuaría tu flujo.
