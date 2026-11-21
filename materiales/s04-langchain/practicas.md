# S4 LangChain · Casos prácticos (Recambios Pepito)

Código de la clase S4 de AI Engineer. Un asistente para una tienda de recambios que va creciendo paso a paso hasta ser un agente con herramientas, memoria y web.

## Cómo arrancarlo desde la raíz del repositorio

1. Crea un entorno virtual e instala dependencias: `pip install -r requirements.txt`
2. Copia `.env.example` como `.env` y pon tus claves (OpenAI y, para el paso 1b y 1c, Google AI Studio, que tiene nivel gratuito).
3. Ejecuta cada paso en orden: `python paso1a_modelo.py`, `python paso1b_cambiar_modelo.py`...
4. La web final: `python -m uvicorn web.app:app --reload` y abre http://127.0.0.1:8000 (usuarios de prueba ana@correo.com / luis@correo.com, contraseña 1234).

## Orden de la clase

| Paso | Archivos | Qué se ve |
|---|---|---|
| 1 | paso1a, paso1b, paso1c | El modelo a pelo, cambiar de proveedor, stream, batch y plan B con with_fallbacks |
| 2 | paso2 + datos.md | Prompt, reglas y la primera cadena |
| 3 | paso3a → paso3b | Salida estructurada y enrutado (primero la versión que falla, luego la buena) |
| 4 | paso4a → paso4b → paso4c + catalogo.md | RAG y por qué importa cómo trocear |
| 5 | paso5a → paso5b | Memoria de conversación |
| 6 | paso6_herramientas.py | Agente con create_agent, herramientas y middleware |
| 7 | web/ | Todo junto en una web con login |

Las versiones "a" fallan a propósito, para ver el problema antes de la solución.

Si Gemini da error de modelo o de cuota, `python modelos_gemini.py` lista los modelos disponibles para tu clave.
