from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_openai import OpenAIEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

load_dotenv()
modelo = init_chat_model("openai:gpt-5.5")

# PASOS 1 a 4: se hacen UNA VEZ, al arrancar
texto = open("catalogo.md", encoding="utf-8").read()                              # 1. cargar
splitter = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=0)
trozos = splitter.create_documents([texto])                                        # 2. trocear
print(f"Catálogo troceado en {len(trozos)} trozos\n")
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")                      # 3. texto -> números
store = InMemoryVectorStore.from_documents(trozos, embeddings)                     # 4. guardar

# PASO 5: en cada pregunta, recuperar las 3 fichas más parecidas
# y quedarnos solo con las que superan la nota mínima
UMBRAL = 0.45

def buscar_fichas(pregunta):
    resultados = store.similarity_search_with_score(pregunta, k=3)
    return [ficha for ficha, puntuacion in resultados if puntuacion >= UMBRAL]

retriever = RunnableLambda(buscar_fichas)   # una función normal convertida en pieza de la cadena

def unir(fichas):
    if not fichas:
        return "(No hay ninguna ficha del catálogo relacionada con esta pregunta.)"
    return "\n\n".join(f.page_content for f in fichas)

prompt = ChatPromptTemplate.from_messages([
    ("system", "Eres el asistente de Recambios Pepito SL. Responde solo con estas fichas "
               "del catálogo, en dos o tres frases. Si no está, dilo.\n\n{fichas}"),
    ("human", "{pregunta}"),
])

# Igual que el paso 2, pero las fichas salen del buscador, no del archivo entero
rag = (
    {"fichas": retriever | unir, "pregunta": RunnablePassthrough()}
    | prompt | modelo | StrOutputParser()
)

preguntas = [
    "Por las mañanas el coche no arranca, ¿qué necesito?",
    "Cuando freno me vibra el volante",
    "Huele fatal cuando pongo el aire",
    "¿Tenéis neumáticos?",
]

for p in preguntas:
    print(">>>", p)
    for ficha, puntuacion in store.similarity_search_with_score(p, k=3):
        marca = "pasa" if puntuacion >= UMBRAL else "fuera"
        print(f"   [{puntuacion:.2f} {marca}]", ficha.page_content.splitlines()[0])
    print(rag.invoke(p), "\n")