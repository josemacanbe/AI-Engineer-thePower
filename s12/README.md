# Deep research y multimodal con Recambios Pepito SL

Pepito recibe una foto, una nota de voz y un encargo que exige investigar en la web.

```powershell
python -m pip install -r s12/requirements.txt
python s12/paso1_imagen.py
python s12/paso2_voz.py
python s12/paso3_investigar.py
python s12/paso4_pepito_completo.py
```

Ejecuta desde la raíz del proyecto, con `OPENAI_API_KEY` en el `.env`. La presentación, la práctica EventHub y los vídeos de introducción y conclusión están en [materiales](../materiales/s12-deep-research-multimodal/).

| Paso | Qué mirar |
|---|---|
| 1 · Imagen | La foto se convierte en un objeto Pydantic con campos que pueden ser null. El código elige la pieza. |
| 2 · Voz | Transcripción con pista para los códigos de pedido y respuesta en audio. Guarda el mp3 en `s12/salidas/`. |
| 3 · Investigar | `Send` lanza las búsquedas en paralelo. Límites de subpreguntas y de tiempo. Las URL las escribe el código. |
| 4 · Completo | Un grafo con imagen, voz, herramientas, subgrafo `investigar` y memoria por `thread_id`. |

Opciones. `paso1` y `paso2` aceptan la ruta de tu foto o audio, y `paso3` tu pregunta entre comillas. `paso3` también admite `--segundos=8` para forzar el límite de tiempo. `--local` usa respuestas grabadas, sin API ni coste. `paso4` admite `--grafo` (Mermaid con el subgrafo abierto) y `--sin-investigar`.

**Coste orientativo** del ensayo del 2026-12-02 con gpt-5.5. Paso 1, 0,005 $. Paso 3, 0,32 $. Paso 4, 0,37 $. No incluye la voz de salida.

**Caducidad.** OpenAI apaga `gpt-4o-mini-tts` el 6 de enero de 2027. Después habrá que cambiar `hablar()` en `paso2_voz.py`. [Documentación](https://developers.openai.com/api/docs/guides/text-to-speech).

**Límites de la demo.** La foto y la nota de voz son ficticias. `consultar_pedido` no comprueba el propietario, como sí hacía `s5/`. El informe puede resumir mal una fuente, así que ábrela antes de fiarte.
