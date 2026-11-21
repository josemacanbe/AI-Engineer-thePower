from dotenv import load_dotenv
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

load_dotenv()
datos = open("datos.md", encoding="utf-8").read()

agente = create_agent(
    model="openai:gpt-5.5",
    system_prompt=(
        "Eres el asistente de atención al cliente de Recambios Pepito SL. "
        "Responde con la información de abajo y con lo que el cliente te haya dicho en esta conversación, en dos o tres frases. "
        "Si algo no está, dilo y ofrece el teléfono. "
        "Si no es de recambios de coche, di que solo puedes ayudar con eso.\n\n" + datos
    ),
    checkpointer=InMemorySaver(),   # LA MEMORIA: guarda cada conversación
)

def preguntar(texto, cliente):
    config = {"configurable": {"thread_id": cliente}}   # cada cliente, su conversación
    r = agente.invoke({"messages": [{"role": "user", "content": texto}]}, config)
    print(f"[{cliente}] >>> {texto}")
    print(r["messages"][-1].text, "\n")

preguntar("Hola, soy Ana. ¿Tenéis pastillas de freno para un Seat Ibiza de 2015?", "ana")
preguntar("¿Y cuál es la más barata de esas?", "ana")
preguntar("¿Cómo me llamo?", "ana")
preguntar("¿Cómo me llamo?", "luis")
preguntar("¿Tienes pastillas de freno para Seat Ibiza? Y, ¿qué tiempo hará mañana en Barcelona?", "luis")