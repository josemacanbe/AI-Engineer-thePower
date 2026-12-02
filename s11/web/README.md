# Laboratorio RAG de Recambios Pepito (S11)

Web para enseñar en clase por qué hace falta RAG y por qué hay que revisar lo que recupera.

## Arrancar

Desde la raíz del repositorio, con Python 3.12 y el entorno activado.

```powershell
python -m pip install -r requirements.txt -r s11/requirements.txt
python -m uvicorn app:app --app-dir s11/web --port 8011
```

Abre http://127.0.0.1:8011. La [web de Pepito 2.0](../../s5/web/) se puede ejecutar a la vez en el puerto 8001.

- Con `OPENAI_API_KEY` en el `.env` de la raíz, el modo **Con IA** usa embeddings (`text-embedding-3-small`) y el modelo de `PEPITO_MODELO` (por defecto `openai:gpt-5.5`).
- Sin clave, o pulsando **Local**, busca por palabras y responde con plantillas. Sirve igual para enseñar el grafo y la revisión de fichas.

## Qué tiene

- **Laboratorio.** La misma pregunta respondida de tres formas, una al lado de otra:
  - Sin RAG, solo el modelo.
  - RAG ingenuo, con las tres fichas más parecidas y sin revisar.
  - CRAG, el grafo de LangGraph completo.

  Debajo se ve el grafo animado paso a paso, la tabla de fichas recuperadas con las comprobaciones de SKU, vigencia y dato, y la evidencia final con citas. Al pulsar un nodo del grafo se ve su código.
- **Catálogo.** Las 33 fichas y las 4 del proveedor. Las obsoletas salen rayadas y las del proveedor en azul.
- **¿Cuándo usar RAG?** Casos en los que sí y casos en los que no. Cada uno tiene un botón que lo lanza en el laboratorio.

## Preguntas de ejemplo y qué enseñan

| Pregunta | Qué se ve |
|---|---|
| ¿La batería BT-500 admite Start-Stop? | El RAG ingenuo dice que sí, por la ficha de 2019. CRAG pregunta al proveedor y dice que no |
| ¿Cuánto cuesta la PF-102? | Hay un precio viejo de 2022 en el top 3. CRAG lo descarta |
| ¿Precio de los AM-810? | Dos fichas vigentes se contradicen (54 y 59 €). Lo resuelve el proveedor |
| ¿La LH-930 está homologada? | El catálogo no lo dice. El proveedor dice que no está homologada |
| ¿Precio y garantía de la FH-330? | Abstención parcial: da el precio y deja la garantía pendiente |
| ¿La DF-110 sirve para mi León? | La ficha no incluye el León en sus compatibles |
| Me vibra el volante al frenar, tengo un Ibiza | Búsqueda por síntoma sin SKU, filtrando por coche |
| ¿Qué es el Start-Stop? | El router decide que no hace falta RAG |
| ¿Cómo va mi pedido PP-1001? | Dato exacto: herramienta, no RAG |
| ¿Cuánto cuesta un vuelo a Roma? | Nada se parece. No fuerza fichas |
