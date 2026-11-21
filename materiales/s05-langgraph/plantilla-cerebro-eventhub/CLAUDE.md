# CLAUDE.md · EventHub

> Lo lee la IA al empezar cada sesión. Mantenlo corto y al día.

## Quién soy
- Nombre: (tu nombre). Alumno del programa AI Engineer de thePower.
- Nivel: (por ejemplo, desarrollador backend, Python intermedio).

## Qué es el proyecto
Asistente conversacional de EventHub, una plataforma ficticia de entradas para conciertos, teatro y festivales. Responde con datos de la empresa y consulta eventos y pedidos con herramientas.

## Stack
- Python 3.11+, entorno virtual, claves en `.env` (nunca en el repositorio).
- LangChain y LangGraph. Modelo por defecto: OpenAI.
- Datos: `events.json`, `policies.md`, `orders.json`.

## Cómo se ejecuta
- `python v4/main.py` (ajústalo a tu estructura).

## Reglas
- Antes de cambiar código, lee `index.md` y la nota de la versión en `versiones/`.
- Cada nodo devuelve solo lo que modifica.
- La seguridad (quién puede ver qué pedido) va en el código de la herramienta, no en el prompt.
- No muestres ni copies el `.env`.
- Al terminar una tarea, añade una línea a `log.md`. Si decides algo importante, crea una nota en `decisiones/`.
- Si algo no está claro, pregunta antes de inventar.
