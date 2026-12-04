# EventHub · Ver, escuchar e investigar

**Para hacer por tu cuenta.** En clase trabajamos con Recambios Pepito SL. Aquí aplicas lo mismo a EventHub, tu caso práctico de la plataforma.

Un cliente manda la foto de su entrada y pregunta «¿a qué hora abren puertas?». Luego pide «Quiero ir al festival. Hazme un plan con cómo llegar desde Valencia, dónde dormir cerca y qué llevar según el tiempo previsto».

## Qué tienes que diseñar antes de programar

1. El esquema Pydantic `Entrada` (evento, fecha, recinto, número de pedido). Decide qué campos pueden ser `null`.
2. De 3 a 5 subpreguntas para el plan del festival, independientes entre sí.
3. Dos límites (búsquedas y tiempo) y el mensaje que ve el usuario cuando se alcanzan.

## Qué tienes que construir después

Puedes partir de los cuatro pasos de `s12/`.

| Parte | Qué debe demostrar |
|---|---|
| Imagen | La foto de una entrada devuelve una estructura validada y se usa en una pregunta de seguimiento |
| Voz | Una nota de voz recibe respuesta en texto y audio |
| Investigar | Un subgrafo busca, redacta un informe breve con fuentes enlazadas y respeta sus límites |
| Memoria | La foto del turno 1 se puede usar en el turno 3 con el mismo `thread_id` |
| Coste | El coste por conversación está medido con Langfuse |

**Entrega.** Una demo grabada o capturas de las tres conversaciones y el diagrama del grafo con el subgrafo `investigar` visible (`get_graph(xray=True).draw_mermaid()`).

**Pista.** La hora de puertas no suele estar en la foto. ¿De dónde la sacas?
