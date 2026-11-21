from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()
modelo = init_chat_model("openai:gpt-5.5")
datos = open("datos.md", encoding="utf-8").read()     # tu información, en texto

# 1. LA PLANTILLA: las reglas (system) + la pregunta del cliente (human)
prompt = ChatPromptTemplate.from_messages([
    ("system", "Eres el asistente de atención al cliente de {tienda}. "
               "Responde SOLO con la información de abajo, en dos o tres frases. "
               "Si algo no está en la información, dilo y ofrece el teléfono de la tienda. "
               "Si te preguntan algo que no sea de recambios de coche, di amablemente "
               "que solo puedes ayudar con eso.\n\n{datos}"),
    ("human", "{pregunta}"),
])

# 2. LA CADENA: plantilla -> modelo -> sacar solo el texto
cadena = prompt | modelo | StrOutputParser()

preguntas = [
    "¿Tenéis pastillas de freno para un Seat Ibiza de 2015 y cuánto cuestan?",
    "Si compro las Ferodo, ¿cuánto me cuesta el envío?",
    "¿Tenéis embrague para un Ferrari?",
    "¿Qué tiempo va a hacer en Dublín la semana que viene?",
]

for p in preguntas:
    print(">>>", p)
    print(cadena.invoke({"tienda": "Recambios Pepito SL", "datos": datos, "pregunta": p}))
    print()