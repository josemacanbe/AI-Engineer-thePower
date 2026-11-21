# S5 LangGraph · Recambios Pepito SL

Clase del martes 10 de noviembre de 2026, 18:30 a 20:00, Europe/Madrid.
En la S4 create_agent nos lo daba hecho. Hoy construimos el bucle a mano.

## Arranque

Ejecuta los comandos desde la raíz del repositorio con el entorno virtual activado.

```powershell
python s5\paso1_grafo_simple.py
```

El programa carga el `.env` de pepito con python-dotenv sin imprimirlo ni copiarlo.
El modelo real es `openai:gpt-5.5`, con `timeout=30, max_retries=1` por llamada.
El límite del grafo controla pasos, no un timeout global. Un paso puede llamar al proveedor y reintentar una vez.
`comun.py` contiene la configuración compartida y lee `datos.md` con una ruta estable.

## Orden de clase

1. `paso1_grafo_simple.py`. TypedDict, funciones, aristas, START y END. Sin API.

```powershell
python s5\paso1_grafo_simple.py
```

2. `paso2_dibujar.py`. Exporta grafo-simple.md (entregable) y grafo-simple.html, que se abre solo en el navegador con el dibujo (mermaid local en `vendor/`, sin internet). Helper en `dibujo.py`. Actualizado 2026-11-10.

```powershell
python s5\paso2_dibujar.py
```

3. `paso3a_sin_reducer.py`. Fallo preparado, el estado conserva solo un mensaje. Dos llamadas reales al modelo.

```powershell
python s5\paso3a_sin_reducer.py
```

4. `paso3b_chatbot_bien.py`. add_messages conserva dos y cuatro mensajes. --chat abre conversación por terminal, salir termina.

```powershell
python s5\paso3b_chatbot_bien.py
```

5. `paso4_router.py`. Salida estructurada y cuatro rutas. --reglas ejecuta la variante de router sin LLM.

```powershell
python s5\paso4_router.py
```

6. `paso5_memoria.py`. Checkpointer, Ana y Luis aislados. get_state de Ana con cuatro mensajes.

```powershell
python s5\paso5_memoria.py
```

7. `paso6a_bucle_falla.py`. Fallo preparado y determinista, llega a GraphRecursionError con límite 6. Se captura como resultado esperado.

```powershell
python s5\paso6a_bucle_falla.py
```

8. `paso6b_herramientas_bien.py`. ToolNode, tools_condition, dos tools encadenadas y denegación del pedido ajeno dentro de la herramienta.

```powershell
python s5\paso6b_herramientas_bien.py
```

9. `paso7a_interrupt_sin_checkpointer.py`. Fallo preparado, la primera pausa existe pero Command no puede reanudar sin checkpoint. Error capturado.

```powershell
python s5\paso7a_interrupt_sin_checkpointer.py
```

10. `paso7b_interrupt_bien.py`. Agente con la herramienta sensible. True confirma y False cancela. Usa el mismo hilo al reanudar.

```powershell
python s5\paso7b_interrupt_bien.py
```

11. `paso8_streaming.py`. Grafo acumulado, memoria, tools, updates/values/messages y pausa humana que se reanuda cancelando.

```powershell
python s5\paso8_streaming.py
```

## Conversación interactiva y V1 sin modelo

```powershell
python s5\paso3b_chatbot_bien.py --chat
python s5\paso4_router.py --reglas
```

Sin --chat, el paso 3b ejecuta dos preguntas reproducibles y sale. --chat conserva el historial durante el proceso, sin checkpoint.
--reglas ejecuta el router y todas las respuestas sin llamar a la API, útil para enlazar la V1 del ejercicio.
El `.md` generado lleva un bloque Mermaid. Abrirlo en un editor que renderice Mermaid. La diapositiva lleva un dibujo de respaldo.

## Repetir la comprobación

```powershell
python s5\verificar.py
```

Ejecuta los once scripts, máximo tres a la vez. Sobrescribe las salidas reales con la nueva ejecución, registra errores y limita cada script a 180 segundos durante la preparación.
El último manifiesto manda sobre esta nota. No ejecutar verificar.py en directo, usar solo el paso que toque.

## Respaldo sin red

```powershell
python s5\paso6b_herramientas_bien.py --local
python s5\verificar.py --local
```

`--local` usa `respaldo.py`, un doble determinista identificado en pantalla. No llama a OpenAI y no verifica la inteligencia ni la calidad del modelo.
Ejecuta el motor real de LangGraph, ToolNode, checkpointer e interrupt con mensajes programados.
Sus salidas están separadas en `salidas/local/`. Sirve para explicar el mecanismo si falla la red, anunciando siempre la simulación.
El doble no hace streaming token a token, por eso puede emitir mensajes completos como fragmentos.

## Seguridad y límites de la demo

- No abrir el `.env` ni páginas de claves compartiendo pantalla. Comprobar antes caducidad y saldo.
- Sesion.email simula la identidad que fijaría un servidor autenticado. El modelo nunca proporciona ese email a la herramienta.
- thread_id selecciona memoria y no es autenticación. El servidor real debe autorizar acceso a los hilos.
- Consultar un pedido verifica propiedad en Python antes de devolver datos. La prueba adversa llega a la herramienta, no depende de una negativa del modelo.
- Las devoluciones son solicitudes simuladas. No se cambia una base de datos ni se devuelve dinero. En un servicio real se validan plazo, pieza e idempotencia.
- La confirmación en 7b se representa con un booleano prefijado en el programa. Una interfaz real lo recogería de la persona.
- Al reanudar, el nodo empieza otra vez. Efectos sensibles después del interrupt y con clave de idempotencia en producción.
- InMemorySaver dura solo este proceso. PostgreSQL y reinicios persistentes no se han probado aquí.
- El streaming muestra avances del grafo, no promete una duración fija ni que toda tool vaya a emitir tokens.

## Versiones y fuentes

Entorno comprobado, Python de pepito, LangChain 1.4.9, LangGraph 1.2.19, langchain-openai 1.7.4. Dependencias directas fijadas en requirements.txt para reproducir este material.

- https://docs.langchain.com/oss/python/langgraph/graph-api
- https://docs.langchain.com/oss/python/langgraph/quickstart
- https://docs.langchain.com/oss/python/langgraph/interrupts
- https://docs.langchain.com/oss/python/langgraph/streaming

Se ha usado la API actual. stream_mode sigue documentado, aunque desde 1.2 la documentación recomienda además stream_events para nuevas aplicaciones. No se migra la demo porque stream_mode es un objetivo explícito de la clase.

## Material docente

La presentación y la plantilla EventHub están en [materiales de LangGraph](../materiales/s05-langgraph/).
El ejercicio EventHub pide cuatro versiones, diagramas V1/V4, dos herramientas en una respuesta y get_state con cuatro mensajes. PostgreSQL es el extra opcional. HITL y streaming son ampliaciones de clase.


## Web de Pepito 2.0 (gancho de apertura, añadida 2026-11-10)

El mismo agente del paso 8 (memoria, dos herramientas, pausa humana y streaming) con una web. A la izquierda el chat, a la derecha el grafo que se ilumina nodo a nodo, el registro de pasos y los mensajes guardados en el hilo. En una devolución el grafo se para y salen los botones Confirmar y Cancelar, que reanudan con `Command(resume=True/False)` en el mismo hilo.

```
python s5\web\app.py
python s5\web\app.py --local
```

Abrir http://127.0.0.1:8001 (puerto 8001, para no chocar con la web de la S4). Login con el desplegable, Ana o Luis (contraseña 1234 automática). Botones de ejemplo debajo del chat. Probado con `--local` el 2026-11-10 (dos herramientas, pausa, confirmación y acceso denegado sin sesión). Con el modelo real lo prueba Josema antes de clase.

## Dibujos de cada paso (añadido 2026-11-10)

Todos los pasos con grafo (2 a 8) abren su dibujo en el navegador al arrancar, antes de ejecutar: `grafo-paso3a`, `grafo-paso3b`, `grafo-router`, `grafo-memoria`, `grafo-bucle-falla`, `grafo-herramientas`, `grafo-interrupt-falla`, `grafo-interrupt` y `grafo-streaming` (.html para proyectar y .md entregable). Con verificar.py no se abren pestañas. Probados todos con --local el 2026-11-10.

## comun.py y el plan B (añadido 2026-11-10)

`comun.py` reúne lo de la S4 para no repetirlo en cada paso, el .env, el modelo con `init_chat_model`, las reglas con `datos.md` y `mensajes(estado)`. `modelo()` usa `with_fallbacks`, OpenAI gpt-5.5 primero y Gemini 3.5 Flash y 3.1 Flash Lite de respaldo si están el paquete y la `GOOGLE_API_KEY` (si no, solo OpenAI). `with_fallbacks` reenvía `bind_tools` y `with_structured_output` a todos los modelos. Para enseñarlo en directo, cualquier paso con modelo o la web admiten `--forzar-fallo`, que pide a OpenAI un modelo inexistente y salta a Gemini. Mecánica probada el 2026-11-10 con un principal roto y el doble local (también dentro del grafo con streaming); con Gemini real lo prueba Josema.
