from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

load_dotenv()
modelo = init_chat_model("openai:gpt-5.5")
datos = open("datos.md", encoding="utf-8").read()

# 1. SALIDA ESTRUCTURADA: el modelo devuelve DATOS, no texto
class Consulta(BaseModel):
    tipo: Literal["pieza", "pedido", "devolucion", "otro"] = Field(
        description="pieza: busca una pieza O describe una avería o un síntoma de su coche. "
                    "pedido: pregunta por el estado de un pedido suyo. "
                    "devolucion: quiere devolver algo que compró. "
                    "otro: no tiene nada que ver con coches ni con la tienda.")   # Literal: no puede inventarse otro tipo
    urgente: bool = Field(description="True si el coche está parado o el cliente tiene prisa")
    resumen: str = Field(description="Qué pide el cliente, en una frase")

clasificar = modelo.with_structured_output(Consulta)

# 2. UNA CADENA PARA CADA CASO
prompt_piezas = ChatPromptTemplate.from_messages([
    ("system", "Eres el asistente de Recambios Pepito SL. Recomienda piezas solo con este catálogo, "
               "en dos o tres frases.\n\n{datos}"),
    ("human", "{pregunta}"),
]).partial(datos=datos)                                              # partial: rellena {datos} una vez
cadena_piezas = prompt_piezas | modelo | StrOutputParser()

prompt_devoluciones = ChatPromptTemplate.from_messages([
    ("system", "Eres el asistente de Recambios Pepito SL. Explica cómo devolver según esta política, "
               "en dos frases y con tono amable.\n\n{datos}"),
    ("human", "{pregunta}"),
]).partial(datos=datos)
cadena_devoluciones = prompt_devoluciones | modelo | StrOutputParser()

# Estas dos ni siquiera llaman al modelo: la regla la pone el código
respuesta_pedido = RunnableLambda(lambda x: "Para ver tu pedido, inicia sesión en la web y pregúntame de nuevo.")
respuesta_otro = RunnableLambda(lambda x: "Solo puedo ayudarte con recambios y pedidos de Recambios Pepito SL.")

# 3. EL ENRUTADOR: según el dato estructurado, elige la cadena
def enrutar(x):
    c = x["consulta"]
    print(f"   [router] tipo={c.tipo} · urgente={c.urgente} · resumen='{c.resumen}'")
    if c.urgente:
        print("   [router] URGENTE: aquí avisaríamos a una persona de la tienda")
    return {"pieza": cadena_piezas, "devolucion": cadena_devoluciones,
            "pedido": respuesta_pedido, "otro": respuesta_otro}[c.tipo]

# 4. LA CADENA COMPUESTA: el dict calcula las dos cosas en paralelo
flujo = (
    {"consulta": clasificar, "pregunta": RunnablePassthrough()}
    | RunnableLambda(enrutar)
)

mensajes = [
    "Se me ha quedado el coche tirado, no arranca y tengo que ir a trabajar",
    "Compré unas pastillas que no son de mi coche, ¿las puedo devolver?",
    "¿Dónde está mi pedido?",
    "Recomiéndame una peli para esta noche",
]

for m in mensajes:
    print(">>>", m)
    print(flujo.invoke(m), "\n")