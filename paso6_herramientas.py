from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langgraph.checkpoint.memory import InMemorySaver

load_dotenv()
datos = open("datos.md", encoding="utf-8").read()

# Simula la base de datos de pedidos de la tienda
PEDIDOS = {
    "PP-1001": {"email": "ana@correo.com", "estado": "Enviado", "llega": "jueves 6 de noviembre", "piezas": "PF-102 Ferodo"},
    "PP-1002": {"email": "luis@correo.com", "estado": "Preparando", "llega": "lunes 10 de noviembre", "piezas": "BT-500 Varta"},
}

@tool
def consultar_pedido(id_pedido: str, email: str) -> str:
    """Consulta el estado de un pedido de Recambios Pepito. Necesita el número
    de pedido (formato PP-1234) y el email con el que se hizo la compra."""
    print(f"   [herramienta] consultar_pedido('{id_pedido}', '{email}')")
    pedido = PEDIDOS.get(id_pedido.strip().upper())
    if pedido is None:
        return "No existe ningún pedido con ese número."
    if pedido["email"] != email.strip().lower():      # LA SEGURIDAD VA AQUÍ, EN EL CÓDIGO
        return "El email no coincide con el del pedido. No puedo dar información."
    return f"Estado: {pedido['estado']}. Llegada prevista: {pedido['llega']}. Contenido: {pedido['piezas']}."

agente = create_agent(
    model="openai:gpt-5.5",
    tools=[consultar_pedido],                          # las herramientas que puede usar
    system_prompt=(
        "Eres el asistente de atención al cliente de Recambios Pepito SL. "
        "Responde con la información de abajo y con lo que el cliente te haya dicho en esta conversación, en dos o tres frases. "
        "Para el estado de un pedido usa tu herramienta; si te falta el número o el email, pídeselos. "
        "Si no es de recambios de coche ni de pedidos, di que solo puedes ayudar con eso.\n\n" + datos
    ),
    checkpointer=InMemorySaver(),
)

def preguntar(texto, cliente):
    config = {"configurable": {"thread_id": cliente}}
    print(f"[{cliente}] >>> {texto}")
    r = agente.invoke({"messages": [{"role": "user", "content": texto}]}, config)
    print(r["messages"][-1].text, "\n")

preguntar("Hola, soy Ana. ¿Por dónde va mi pedido?", "ana")
preguntar("Es el PP-1001 y mi email es luis@correo.com", "ana")
preguntar("Perdona, me he equivocado, mi email es ana@correo.com", "ana")