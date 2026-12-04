# Recambios Pepito SL

Proyecto práctico de AI Engineer en thePower. Construimos un asistente para una tienda ficticia de recambios y lo ampliamos sesión a sesión.

| Sesión | Código | Material |
|---|---|---|
| S4 · LangChain | Ejemplos en la raíz y [web inicial](web/) | [Prácticas y PDF](materiales/s04-langchain/) |
| S5 · LangGraph | [Grafo, herramientas y web](s5/) | [Presentación y plantilla EventHub](materiales/s05-langgraph/) |
| S6 · Observabilidad | [Langfuse y LangSmith](s6/) | [Presentación](materiales/s06-observabilidad/) |
| S8 · Gemini y Claude | [Clasificación, multimodalidad y evaluación](s8/) | [Presentación e intro en vídeo](materiales/s08-gemini-claude/) |
| S11 · RAG avanzado | [Recuperación correctiva con LangGraph](s11/) | [Presentación y práctica EventHub](materiales/s11-rag-avanzado/) · [Vídeo Evolución de RAG](materiales/s11-rag-avanzado/evolucion-de-rag.mp4) |
| S12 · Deep research y multimodal | [Foto, voz, investigación y grafo completo](s12/) | [Presentación y práctica EventHub](materiales/s12-deep-research-multimodal/) · [Vídeo de introducción](materiales/s12-deep-research-multimodal/introduccion-deep-research-y-multimodal.mp4) · [Vídeo de conclusión](materiales/s12-deep-research-multimodal/conclusion-deep-research-y-multimodal.mp4) |

## Clonar y preparar el entorno

```powershell
git clone https://github.com/josemacanbe/AI-Engineer-thePower.git
cd AI-Engineer-thePower
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r s5/requirements.txt -r s6/requirements.txt -r s8/requirements.txt
Copy-Item .env.example .env
```

Usa Python 3.12. En macOS o Linux, activa el entorno con `source .venv/bin/activate` y copia la plantilla con `cp .env.example .env`. Añade al `.env` tus propias claves según la sesión.

## Webs de Recambios Pepito

Las dos demos se ejecutan en local. Puedes arrancarlas en terminales distintas y tener ambas abiertas.

### Pepito 2.0 · Web de las sesiones anteriores a la S11

```text
python s5/paso1_grafo_simple.py
python s5/verificar.py --local
python s5/web/app.py --local
```

Abre la web en http://127.0.0.1:8001. Ana y Luis son usuarios ficticios para practicar con los pedidos. La [primera web de la S4](web/) también está disponible.

### S11 · Laboratorio RAG

```powershell
python -m pip install -r requirements.txt -r s11/requirements.txt
python -m uvicorn app:app --app-dir s11/web --port 8011
```

Abre http://127.0.0.1:8011 para comparar sin RAG, RAG ingenuo y CRAG. El [laboratorio](s11/web/) arranca en modo local si no hay una clave de OpenAI configurada.

## Recibir las siguientes clases

Para actualizar tu copia, ejecuta `git pull --ff-only` desde la rama `main`. Los ejemplos y los materiales se incorporan por sesión.
