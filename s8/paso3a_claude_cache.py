# Paso 3a · Claude con prompt caching
# Las instrucciones y los 10 ejemplos son siempre iguales. Los marcamos para caché:
# la primera llamada los escribe, las siguientes los leen más rápido y casi gratis.
from comun_s8 import hay_clave, clasificar_claude
from casos_s8 import EJEMPLOS, TEST
import anthropic

if not hay_clave("claude"):
    raise SystemExit("Falta ANTHROPIC_API_KEY en el .env (platform.claude.com > API Keys)")

client = anthropic.Anthropic()
MODELO = "claude-haiku-5-5"

for i, (mensaje, *_esperado) in enumerate(TEST[:4], 1):
    r = clasificar_claude(MODELO, mensaje, EJEMPLOS, cliente=client)
    print(f"Llamada {i} · {r['segundos']:.1f} s · leídos de caché: {r['cache_leida']} tokens · ${r['coste']:.6f}")
    print("    Cliente:", mensaje)
    print("   ", r["consulta"], "\n")

print("La primera escribe la caché (cuesta un poco más). Desde la segunda se lee de caché:")
print("esos 1.541 tokens se cobran al 10 %. El mensaje y la respuesta se siguen pagando enteros.")
print("La caché dura 5 minutos desde el último uso (o 1 hora con ttl='1h').")
