# Lista los modelos de Gemini que tu clave puede usar, para poner el nombre exacto en paso1b.py
from dotenv import load_dotenv
from google import genai

load_dotenv()
cliente = genai.Client()          # guardado en una variable para que no se cierre antes de tiempo
for m in cliente.models.list():
    if "flash" in m.name and "generateContent" in (m.supported_actions or []):
        print(m.name.replace("models/", ""))
