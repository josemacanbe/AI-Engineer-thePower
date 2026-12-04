"""Paso 2. Nota de voz del cliente a texto, y respuesta de Pepito a voz."""
import sys
import wave
from pathlib import Path

from comun import AQUI, LOCAL, MINUTO_OIDO, MODELO_OIDO, MODELO_VOZ, cliente

# En una app real, este aviso va visible junto al reproductor.
AVISO = "Voz generada con IA"


def transcribir(ruta) -> tuple[str, float]:
    if LOCAL:
        return "Hola, soy Ana. ¿Cómo va mi pedido PP-1001?", 0.0
    with open(ruta, "rb") as audio:
        r = cliente().audio.transcriptions.create(
            model=MODELO_OIDO, file=audio,
            prompt="Mensaje a Recambios Pepito. Los pedidos tienen formato PP-1001.")   # ayuda con los códigos
    coste = 0.0
    if str(ruta).endswith(".wav"):          # con otros formatos no medimos la duración
        with wave.open(str(ruta)) as w:
            coste = w.getnframes() / w.getframerate() / 60 * MINUTO_OIDO
    return r.text, coste


def hablar(texto: str, destino: Path) -> Path | None:
    """Devuelve el mp3, o None si no hay voz. El texto se entrega siempre."""
    if LOCAL:
        print("  (--local no genera audio, solo texto)")
        return None
    with cliente().audio.speech.with_streaming_response.create(
            model=MODELO_VOZ, voice="marin", input=texto,
            instructions="Español de España, tono cercano de dependiente de tienda.") as r:
        r.stream_to_file(destino)
    return destino


if __name__ == "__main__":
    rutas = [a for a in sys.argv[1:] if not a.startswith("--")]
    texto, coste = transcribir(rutas[0] if rutas else AQUI / "nota-voz.wav")
    print("Cliente (voz):", texto)
    print(f"Coste de transcribir: {coste:.5f} $ (la voz de salida se cobra aparte, por tokens de audio)")
    (AQUI / "salidas").mkdir(exist_ok=True)
    mp3 = hablar("Recibido. Ahora mismo miro tu pedido.", AQUI / "salidas" / "respuesta.mp3")
    if mp3:
        print(f"Pepito (voz): salidas/{mp3.name} · {AVISO}")
