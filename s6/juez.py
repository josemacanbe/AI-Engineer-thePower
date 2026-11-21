"""
LAS DOS MÉTRICAS DEL PASO 3 (y del paso 4)
==========================================
  herramienta_ok()  métrica de CÓDIGO. Barata, exacta y siempre da lo mismo. Pero solo mide lo que se puede contar.
  breve_ok()        métrica de CÓDIGO. ¿Cabe la respuesta en un chat? (lo que pide la tienda: dos o tres frases)
  juzgar()          LLM COMO JUEZ. Otra IA compara la respuesta obtenida con la esperada. Mide el significado,
                    pero también se equivoca: hay que revisar unos cuantos veredictos a mano (calibrar).
"""
import sys
from pydantic import BaseModel, Field

# Las instrucciones del juez. Le damos la respuesta ESPERADA para que compare con ella,
# no con su propia opinión. Y le decimos qué importa (los datos) y qué no (el estilo).
PROMPT_JUEZ = (
    'Eres un evaluador estricto de un asistente de una tienda de recambios.\n'
    'Pregunta del cliente: {pregunta}\n'
    'Respuesta esperada: {esperada}\n'
    'Respuesta obtenida: {obtenida}\n\n'
    'La respuesta obtenida es correcta si da la misma información clave que la esperada '
    '(referencias, precios, plazos, estado o negativa). No importa el estilo ni la longitud. '
    'Primero razona en una frase y después decide.')


class Veredicto(BaseModel):
    """La salida estructurada del juez (el mismo truco que la clase Consulta de la S4).
    El orden importa: primero razona y DESPUÉS decide. Así decide mejor."""
    razonamiento: str = Field(description='Una frase explicando la decisión')
    correcta: bool   # sí o no: más fiable que pedir una nota del 1 al 10


def herramienta_ok(herramientas: list[str], esperada: str | None) -> bool:
    """Métrica de código: ¿usó la herramienta que tocaba?
    Si no hacía falta ninguna, comprobamos que NO haya usado ninguna (gastar herramientas de más también es un fallo)."""
    if esperada is None:
        return not herramientas
    return esperada in herramientas


MAX_CARACTERES = 300   # unas dos o tres frases: lo que cabe cómodo en la burbuja de un chat


def breve_ok(respuesta: str) -> bool:
    """Métrica de código: ¿la respuesta es corta? Una respuesta correcta pero de diez líneas
    con listas y negritas también es un problema en un chat. Esto es lo que la v2 intenta mejorar."""
    return len(respuesta) <= MAX_CARACTERES


_juez = None   # el modelo juez se crea una sola vez y se reutiliza


def juzgar(pregunta: str, esperada: str, obtenida: str) -> Veredicto:
    """LLM como juez. Devuelve un Veredicto con razonamiento y sí o no.
    Con --local no llama a ninguna IA: comprueba que las cifras y referencias de la esperada estén en la obtenida."""
    global _juez
    if '--local' in sys.argv:
        claves = [p.strip('.,:;()€') for p in esperada.split() if any(c.isdigit() for c in p)]
        ok = all(c in obtenida for c in claves) if claves else True
        return Veredicto(razonamiento='[juez local] compara cifras y referencias', correcta=ok)
    if _juez is None:
        from langchain.chat_models import init_chat_model
        # El juez es un modelo normal con salida estructurada: siempre devuelve un Veredicto.
        _juez = init_chat_model('openai:gpt-5.5', timeout=30, max_retries=1).with_structured_output(Veredicto)
    return _juez.invoke(PROMPT_JUEZ.format(pregunta=pregunta, esperada=esperada, obtenida=obtenida))
