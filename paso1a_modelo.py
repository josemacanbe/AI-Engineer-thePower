from dotenv import load_dotenv                      # para leer el archivo .env
from langchain.chat_models import init_chat_model   # la pieza que conecta con cualquier proveedor

load_dotenv()                                       # carga tu clave en memoria

modelo = init_chat_model("google_genai:gemini-3.5-flash")          # "proveedor:modelo". Cambiar de IA = cambiar este texto
respuesta = modelo.invoke("¿En qué año se descubrió América?")
print(respuesta.text)                               # el texto de la respuesta