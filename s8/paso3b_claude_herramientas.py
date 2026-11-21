# Paso 3b · Tool use nativo de Claude, sin framework
# Lo mismo que el agente del paso 6b de la S5, pero escrito a mano con el SDK de Anthropic.
# Así se ve lo que LangChain y LangGraph hacían por nosotros.
import json

from comun_s8 import hay_clave
import anthropic

if not hay_clave("claude"):
    raise SystemExit("Falta ANTHROPIC_API_KEY en el .env (platform.claude.com > API Keys)")

PEDIDOS = {"PP-1001": {"estado": "Enviado", "pieza": "PF-102"},
           "PP-1002": {"estado": "Preparando", "pieza": "BT-500"}}

# 1. LAS HERRAMIENTAS en JSON Schema (lo que @tool generaba solo en LangChain)
tools = [
    {"name": "consultar_pedido",
     "description": "Devuelve el estado de un pedido de Recambios Pepito y la referencia de su pieza.",
     "input_schema": {"type": "object",
                      "properties": {"id_pedido": {"type": "string", "description": "Formato PP-1234"}},
                      "required": ["id_pedido"], "additionalProperties": False},
     "strict": True},
    {"name": "buscar_alternativa",
     "description": "Busca una pieza alternativa a una referencia del catálogo.",
     "input_schema": {"type": "object",
                      "properties": {"referencia": {"type": "string"}},
                      "required": ["referencia"], "additionalProperties": False},
     "strict": True},
]

def ejecutar(nombre, entrada):
    print(f"   [tool] {nombre} {entrada}")
    if nombre == "consultar_pedido":
        p = PEDIDOS.get(entrada["id_pedido"].upper())
        return json.dumps(p, ensure_ascii=False) if p else "Pedido inexistente"
    if nombre == "buscar_alternativa":
        if entrada["referencia"].upper() == "PF-102":
            return "PF-101 Pastillas Brembo, Seat Ibiza 2012-2017, 39,90 €, stock 12"
        return "Sin alternativas"
    return "Herramienta desconocida"

client = anthropic.Anthropic()
historial = [{"role": "user", "content": "¿Cómo va mi pedido PP-1001? Busca una alternativa a su pieza"}]

# 2. EL BUCLE ES NUESTRO: el mismo agente -> tools -> agente del grafo de la S5
while True:
    r = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=2048,
        system="Eres el asistente de Recambios Pepito SL. Responde en dos o tres frases.",
        tools=tools,
        messages=historial,
    )
    historial.append({"role": "assistant", "content": r.content})   # se guarda la respuesta ENTERA
    if r.stop_reason != "tool_use":                                  # 3. ¿pide herramienta? si no, END
        break
    resultados = [{"type": "tool_result", "tool_use_id": b.id, "content": ejecutar(b.name, b.input)}
                  for b in r.content if b.type == "tool_use"]
    historial.append({"role": "user", "content": resultados})       # 4. todos los resultados en un mensaje

if r.stop_reason == "refusal":
    print("Claude no ha querido responder")
else:
    print("\n" + "".join(b.text for b in r.content if b.type == "text"))
