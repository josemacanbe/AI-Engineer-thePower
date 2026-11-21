# Paso 5a · Preparar los datos para el fine-tuning de Gemini
# Cada ejemplo de ENTRENO se convierte en una línea JSON: lo que dice el cliente (user)
# y lo que debería responder el modelo (model). El TEST va en otro archivo y nunca se entrena.
import json
from pathlib import Path

from comun_s8 import INSTRUCCIONES
from casos_s8 import ENTRENO, EJEMPLOS, TEST

salida = Path(__file__).parent / "salidas"
salida.mkdir(exist_ok=True)

def linea(mensaje, tipo, idp, urg):
    respuesta = json.dumps({"tipo": tipo, "id_pedido": idp, "urgente": urg}, ensure_ascii=False)
    return {
        "systemInstruction": {"role": "system", "parts": [{"text": INSTRUCCIONES}]},
        "contents": [
            {"role": "user", "parts": [{"text": mensaje}]},
            {"role": "model", "parts": [{"text": respuesta}]},
        ],
    }

# 1. ENTRENAMIENTO: los 60 de ENTRENO + los 10 ejemplos de Claude (para que los dos aprendan de lo mismo)
entreno = ENTRENO + EJEMPLOS
with open(salida / "train.jsonl", "w", encoding="utf-8") as f:
    for caso in entreno:
        f.write(json.dumps(linea(*caso), ensure_ascii=False) + "\n")

# 2. TEST aparte: solo para medir el modelo ajustado con los mismos 30 de la tabla
with open(salida / "test.jsonl", "w", encoding="utf-8") as f:
    for caso in TEST:
        f.write(json.dumps(linea(*caso), ensure_ascii=False) + "\n")

# 3. COMPROBACIONES antes de pagar un entrenamiento
mensajes_test = {c[0] for c in TEST}
assert not any(c[0] in mensajes_test for c in entreno), "¡Hay mensajes del test en el entrenamiento!"
reparto = {}
for _, tipo, *_ in entreno:
    reparto[tipo] = reparto.get(tipo, 0) + 1
lineas = (salida / "train.jsonl").read_text(encoding="utf-8").splitlines()
for l in lineas:
    json.loads(l)                                   # cada línea tiene que ser JSON válido por sí sola

caracteres = sum(len(l) for l in lineas)
print(f"train.jsonl: {len(lineas)} ejemplos · test.jsonl: {len(TEST)} ejemplos")
print("Reparto por tipo:", reparto)
print(f"Tamaño aproximado: {caracteres // 4:,} tokens por época".replace(",", "."))
print("\nPrimera línea:\n", lineas[0][:300], "...")
print("\nSiguiente paso: subirlo a un bucket y lanzar el ajuste (paso5b).")
