"""Doble determinista para ensayar el motor. Nunca sustituye una prueba de la API."""
from langchain_core.language_models.chat_models import BaseChatModel
from langchain.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda

class ModeloLocal(BaseChatModel):
    herramientas: list[str] = []

    @property
    def _llm_type(self):
        return 'doble-local-s5'

    def bind_tools(self, tools, **kwargs):
        return self.model_copy(update={'herramientas': [t.name for t in tools]})

    def with_structured_output(self, schema, **kwargs):
        def clasificar(texto):
            t = str(texto).lower()
            tipo = ('devolucion' if 'devolver' in t else 'pedido' if 'pedido' in t
                    else 'pieza' if any(x in t for x in ['arranca', 'pieza']) else 'otro')
            return schema(tipo=tipo)
        return RunnableLambda(clasificar)

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        humanos = [m for m in messages if isinstance(m, HumanMessage)]
        texto = humanos[-1].text.lower() if humanos else ''
        indice = max((i for i,m in enumerate(messages) if isinstance(m, HumanMessage)), default=-1)
        resultados = [m for m in messages[indice+1:] if isinstance(m, ToolMessage)]
        llamadas = []
        respuesta = ''
        if self.herramientas:
            pedido = 'PP-1002' if 'pp-1002' in texto else 'PP-1001'
            if not resultados:
                nombre = ('tramitar_devolucion' if 'tramitar_devolucion' in texto
                          and 'tramitar_devolucion' in self.herramientas else 'consultar_pedido')
                llamadas = [{'name': nombre, 'args': {'id_pedido': pedido}, 'id': f'local-{len(messages)}'}]
            elif resultados[-1].name == 'consultar_pedido' and 'alternativa' in texto and 'PF-102' in resultados[-1].text:
                llamadas = [{'name': 'buscar_piezas', 'args': {'referencia': 'PF-102'}, 'id': f'local-{len(messages)}'}]
            else:
                respuesta = resultados[-1].text
        elif 'nombre' in texto or 'llamo' in texto:
            respuesta = ('Te llamas Ana.' if any('soy ana' in m.text.lower() for m in humanos)
                         else 'No me has dicho tu nombre.')
        elif 'soy ana' in texto:
            respuesta = 'Hola, Ana.'
        else:
            respuesta = 'BT-500 Varta 60Ah, 89 €, stock 5. Comprueba la compatibilidad.'
        m = AIMessage(content=respuesta, tool_calls=llamadas)
        return ChatResult(generations=[ChatGeneration(message=m)])
