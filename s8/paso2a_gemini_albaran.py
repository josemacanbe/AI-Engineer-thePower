# Paso 2a · Gemini multimodal: de la foto de un albarán a datos
# Un cliente nos manda la foto del albarán de otra tienda y queremos sus datos en JSON.
# Gemini lee imagen, PDF, audio o vídeo en la misma llamada, y devuelve un objeto Pydantic.
import sys
from pathlib import Path

from comun_s8 import con_respaldo
from pydantic import BaseModel
from google import genai
from google.genai import types

# 1. EL ESQUEMA de lo que queremos sacar de la imagen
class Linea(BaseModel):
    referencia: str
    pieza: str
    cantidad: int
    precio: float

class Albaran(BaseModel):
    tienda: str
    fecha: str
    lineas: list[Linea]
    total: float

archivo = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "albaran.png"
client = genai.Client()

# 2. LA IMAGEN va como una parte más del contenido, junto al texto
imagen = types.Part.from_bytes(data=archivo.read_bytes(), mime_type="image/png")
def leer(modelo):
    return client.models.generate_content(
        model=modelo,
        contents=[imagen, "Extrae los datos de este albarán. Los precios, en euros y con punto decimal."],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=Albaran,                           # 3. Pydantic directo
            thinking_config=types.ThinkingConfig(thinking_level="low"),
        ),
    )

# Flash-Lite primero (en el nivel gratuito da 500 llamadas al día; 3.8 Flash solo 20). Si falla, el otro
modelo, r = con_respaldo(leer, ["gemini-3.5-flash-lite", "gemini-3.8-flash"])
print(f"Leído con {modelo}\n")

albaran = r.parsed                                             # ya es un Albaran, no un texto
print(f"Tienda: {albaran.tienda} · Fecha: {albaran.fecha}")
for l in albaran.lineas:
    print(f"  {l.cantidad} x {l.referencia} {l.pieza}  {l.precio:.2f} €")
print(f"Total: {albaran.total:.2f} €")

# 4. COMPROBAR lo que dice el modelo con una cuenta que no depende de él
suma = round(sum(l.cantidad * l.precio for l in albaran.lineas), 2)
print("Cuadra con la suma de líneas" if abs(suma - albaran.total) < 0.01 else f"OJO: las líneas suman {suma}")
