# S8 · Gemini + Claude (Recambios Pepito)

Elegir modelo con datos. La misma tarea (clasificar los mensajes de clientes de Pepito en pieza, pedido, devolucion, envio u otro, sacar el id de pedido y si es urgente) con Gemini y Claude, lo exclusivo de cada uno con su SDK nativo y cuándo compensa el fine-tuning.

## Preparación (una vez)

1. Con el `.venv` de pepito activado: `pip install -r s8\requirements.txt`
2. En el `.env` (añade también tu `GOOGLE_API_KEY` para Gemini):
   ```
   ANTHROPIC_API_KEY=sk-ant-...
   ```
   Se crea en platform.claude.com > API Keys y hace falta saldo.
3. Para el paso 1 hace falta también una `OPENAI_API_KEY` válida (la de la S4).
4. Solo para lanzar el fine-tuning de verdad (`paso5b --lanzar`): proyecto de Google Cloud con facturación, `gcloud auth application-default login` y en el `.env` `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION` y `BUCKET_AJUSTE`.

## Pasos

Todos se ejecutan desde la carpeta `pepito`: `python s8\<archivo>.py`.

| Paso | Archivo | Qué enseña |
|---|---|---|
| 1 | `paso1_tres_proveedores.py` | El mismo esquema con OpenAI, Gemini y Claude cambiando un texto (LangChain) |
| 2a | `paso2a_gemini_albaran.py [imagen]` | Gemini multimodal: foto de un albarán a un objeto Pydantic, y la suma comprobada por código |
| 2b | `paso2b_gemini_busqueda.py ["pregunta"]` | Gemini con la búsqueda de Google y sus fuentes |
| 3a | `paso3a_claude_cache.py` | Claude con instrucciones y 10 ejemplos en caché (`cache_read_input_tokens`) |
| 3b | `paso3b_claude_herramientas.py` | Tool use nativo de Claude: el bucle agente, tools, agente de la S5 escrito a mano |
| 4 | `paso4_comparativa.py [--rapido]` | Los 30 de test contra 4 modelos: tipo, JSON válido, id de pedido, latencia y coste. Guarda `salidas/tabla_comparativa.md` |
| 5a | `paso5a_preparar_jsonl.py` | `salidas/train.jsonl` (70) y `test.jsonl` (30) en el formato de ajuste de Gemini, con comprobaciones |
| 5b | `paso5b_lanzar_ajuste.py [--lanzar]` | Ajuste supervisado de `gemini-3.5-flash-lite` en Vertex AI. Sin `--lanzar` solo explica |

Piezas compartidas: `comun_s8.py` (esquema `Consulta`, instrucciones, precios, clasificar con cada SDK y `con_respaldo`), `casos_s8.py` (100 mensajes etiquetados: 30 test, 10 ejemplos, 60 entrenamiento).

Si Gemini responde 503 (saturado) o 429 (cuota), los scripts reintentan y en los pasos 2a y 2b pasan a Flash-Lite. Si falta una clave, el paso de ese proveedor avisa y se salta.
