# Paso 4 · Comparativa: la tabla que decide
# Los 30 mensajes de TEST contra cada modelo. Mismas instrucciones, mismo esquema.
# Medimos: acierto del tipo, JSON válido, acierto del id de pedido, latencia y coste por 1.000 mensajes.
#
#   python s8\paso4_comparativa.py            -> los 30 mensajes
#   python s8\paso4_comparativa.py --rapido   -> solo 10 (para clase, si va justo de tiempo)
#   añadir --con-38 para meter también Gemini 3.8 Flash (en el nivel gratuito solo da 20 llamadas al día)
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from comun_s8 import clasificar_gemini, clasificar_claude, hay_clave, con_respaldo
from casos_s8 import TEST, EJEMPLOS

casos = TEST[:10] if "--rapido" in sys.argv else TEST

ENFOQUES = [
    ("Gemini 3.5 Flash-Lite", "gemini", "gemini-3.5-flash-lite"),
    ("Claude Sonnet 5.5 + few-shot", "claude", "claude-sonnet-5-5"),
    ("Claude Haiku 5.5 + few-shot", "claude", "claude-haiku-5-5"),
]
if "--con-38" in sys.argv:
    ENFOQUES.insert(0, ("Gemini 3.8 Flash", "gemini", "gemini-3.8-flash"))
# Nivel gratuito de Gemini: 15 por minuto en Flash-Lite y 5 en 3.8 Flash. Vamos de uno en uno con pausa.
PAUSA = {"gemini-3.5-flash-lite": 4.2, "gemini-3.8-flash": 12.5}

def probar(proveedor, modelo, caso):
    mensaje = caso[0]
    try:
        if proveedor == "gemini":                # reintenta si Google está saturado (503) o limita (429)
            return caso, con_respaldo(lambda m: clasificar_gemini(m, mensaje), [modelo], intentos=3)[1]
        return caso, clasificar_claude(modelo, mensaje, EJEMPLOS)
    except Exception as e:                       # un fallo cuenta como JSON no válido, no rompe la tabla
        return caso, {"consulta": None, "segundos": 0, "coste": 0, "error": str(e)[:80]}

filas, fallos = [], []
for nombre, proveedor, modelo in ENFOQUES:
    if not hay_clave(proveedor):
        print(f"· {nombre}: sin clave, me lo salto")
        continue
    print(f"· {nombre}: {len(casos)} mensajes...", flush=True)
    if proveedor == "claude":                    # 1. la primera llamada escribe la caché; el resto la lee
        resultados = [probar(proveedor, modelo, casos[0])]
        with ThreadPoolExecutor(2) as ex:
            resultados += list(ex.map(lambda c: probar(proveedor, modelo, c), casos[1:]))
    else:
        resultados = []
        for c in casos:
            inicio = time.perf_counter()
            resultados.append(probar(proveedor, modelo, c))
            time.sleep(max(0, PAUSA.get(modelo, 0) - (time.perf_counter() - inicio)))

    tipo_ok = json_ok = id_ok = 0
    for (mensaje, tipo, idp, urg), r in resultados:
        c = r["consulta"]
        if c is None:
            fallos.append((nombre, mensaje, r.get("error", "sin JSON")))
            continue
        json_ok += 1
        tipo_ok += c.tipo == tipo
        id_ok += (c.id_pedido or None) == idp
        if c.tipo != tipo:
            fallos.append((nombre, mensaje, f"dijo {c.tipo}, era {tipo}"))
    n = len(resultados)
    latencia = sum(r["segundos"] for _, r in resultados) / n
    coste_mil = sum(r["coste"] for _, r in resultados) / n * 1000
    filas.append((nombre, f"{tipo_ok / n:.0%}", f"{json_ok / n:.0%}", f"{id_ok / n:.0%}",
                  f"{latencia:.1f} s", f"${coste_mil:.2f}"))

# 2. LA TABLA, en pantalla y en un archivo para pegarla en el README
cab = ("Enfoque", "Tipo", "JSON válido", "Id pedido", "Latencia", "$ / 1.000")
tabla = ["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)] + ["| " + " | ".join(f) + " |" for f in filas]
print("\n" + "\n".join(tabla))
print(f"\n{len(casos)} mensajes de test. Fallos de tipo:")
for nombre, mensaje, motivo in fallos:
    print(f"  {nombre}: «{mensaje[:60]}» -> {motivo}")

salida = Path(__file__).parent / "salidas"
salida.mkdir(exist_ok=True)
(salida / "tabla_comparativa.md").write_text("\n".join(tabla) + "\n", encoding="utf-8")
print(f"\nGuardada en {salida / 'tabla_comparativa.md'}")
