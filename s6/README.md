# S6 · Observabilidad con Langfuse y LangSmith (Recambios Pepito)

El agente de la S5 (paso 6b) con el prompt como parámetro. El grafo no se toca: solo se añaden callbacks, variables de entorno y contexto de cada traza.

## Preparación (una vez, antes de clase)

1. Instalar en el `.venv` de pepito: `pip install -r s6\requirements.txt`
2. **Langfuse**: crear cuenta en https://cloud.langfuse.com (región EU), un proyecto `pepito` y sus claves (Settings > API Keys). Añadir al `.env`:
   ```
   LANGFUSE_PUBLIC_KEY=pk-lf-...
   LANGFUSE_SECRET_KEY=sk-lf-...
   LANGFUSE_BASE_URL=https://cloud.langfuse.com
   ```
3. **LangSmith**: cuenta en https://smith.langchain.com, Settings > API Keys. Añadir al `.env`:
   ```
   LANGSMITH_API_KEY=lsv2_...
   LANGSMITH_PROJECT=pepito-s6
   ```
   Si la cuenta es de la región EU, añadir también `LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com`.
4. Ejecutar una vez `python s6\paso2a_subir_prompts.py` (sube los dos prompts).

Sin claves, todos los scripts funcionan igual pero avisan de que no envían nada.

## Pasos de la clase

| Paso | Archivo | Qué enseña |
|---|---|---|
| Gancho | `python s5\web\app.py --langfuse` | La web de Pepito 2.0 mandando cada turno a Langfuse |
| 1 | `paso1_trazas_langfuse.py` | Callback, sesión, usuario, etiquetas y máscara de emails |
| 2a | `paso2a_subir_prompts.py` | Dos versiones del prompt en Langfuse (production y staging) |
| 2b | `paso2b_prompt_desde_langfuse.py [--staging]` | El código pide una etiqueta, no un texto |
| 3 | `paso3_evaluar_langfuse.py` | Dataset de 12 casos, métrica determinista y LLM como juez, v1 frente a v2 |
| 4 | `paso4_langsmith.py` | Las mismas trazas y evaluación en LangSmith, sin tocar el grafo |

Piezas compartidas: `comun_s6.py` (agente y prompts), `casos.py` (dataset), `juez.py` (métricas).

`--local` usa el doble determinista de la S5 (sin OpenAI) para ensayar el flujo. Sus resultados de evaluación no significan nada.
