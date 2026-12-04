"""Paso 1. De la foto de una batería a una ficha validada, y de ahí al catálogo."""
import base64
import sys
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

from comun import AQUI, LOCAL, estructurar


# 1. EL ESQUEMA. Lo que no se lea en la foto queda en None, no se adivina.
class Etiqueta(BaseModel):
    marca: Optional[str] = Field(description="Marca impresa. null si no se lee")
    amperios_hora: Optional[int] = Field(description="Capacidad en Ah. null si no se lee")
    tecnologia: Optional[str] = Field(description="EFB, AGM u otra si está impresa. null si no se lee")
    start_stop: Optional[bool] = Field(description="true solo si la etiqueta dice Start-Stop. null si no dice nada")
    fecha: Optional[str] = Field(description="Fecha de montaje o fabricación, tal como aparece. null si no se lee")


# 2. EL CATÁLOGO. Mismos datos de BT-500 y BT-550 que en RAG avanzado.
BATERIAS = {
    "BT-500": {"ah": 60, "start_stop": False, "precio": "89,00 €"},
    "BT-550": {"ah": 60, "start_stop": True, "precio": "119,00 €"},
}


def leer_etiqueta(ruta) -> tuple[Etiqueta, float]:
    if LOCAL:
        return Etiqueta(marca="VOLTIA", amperios_hora=60, tecnologia="EFB", start_stop=True, fecha="03/2019"), 0.0
    foto = base64.b64encode(Path(ruta).read_bytes()).decode()
    tipo = "image/png" if str(ruta).lower().endswith(".png") else "image/jpeg"
    return estructurar(Etiqueta, [{"role": "user", "content": [
        {"type": "text", "text": "Lee la etiqueta de esta batería de coche. Copia solo lo que se ve impreso."},
        {"type": "image", "base64": foto, "mime_type": tipo},   # la imagen es una parte más del mensaje
    ]}])


def equivalente(e: Etiqueta) -> str:
    """3. EL CÓDIGO decide la pieza. El modelo solo ha leído la foto."""
    if e.amperios_hora is None or e.start_stop is None:
        return "Falta la capacidad o el Start-Stop en la foto. Pide otra más nítida."
    for ref, b in BATERIAS.items():
        if b["ah"] == e.amperios_hora and b["start_stop"] == e.start_stop:
            return f"{ref}, {b['precio']}"
    return "Ninguna batería del catálogo coincide. Pasar a una persona."


if __name__ == "__main__":
    rutas = [a for a in sys.argv[1:] if not a.startswith("--")]
    etiqueta, coste = leer_etiqueta(rutas[0] if rutas else AQUI / "bateria.png")
    print(etiqueta.model_dump_json(indent=2))
    print("\nPieza del catálogo:", equivalente(etiqueta))
    print(f"Coste: {coste:.4f} $")
