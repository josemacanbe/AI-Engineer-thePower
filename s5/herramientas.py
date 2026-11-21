from dataclasses import dataclass
from langchain.tools import tool, ToolRuntime
from langgraph.types import interrupt

@dataclass
class Sesion:
    email: str  # Lo fija el servidor autenticado, nunca el mensaje.

PEDIDOS = {
    'PP-1001': {'email': 'ana@correo.com', 'estado': 'Enviado', 'pieza': 'PF-102'},
    'PP-1002': {'email': 'luis@correo.com', 'estado': 'Preparando', 'pieza': 'BT-500'},
}

@tool
def consultar_pedido(id_pedido: str, runtime: ToolRuntime[Sesion]) -> str:
    """Consulta un pedido del cliente autenticado y devuelve su referencia de pieza."""
    pedido = PEDIDOS.get(id_pedido.upper())
    if not pedido or pedido['email'] != runtime.context.email:
        return 'Acceso denegado. Pedido inexistente o de otro cliente.'
    print('[tool] consultar_pedido', id_pedido)
    return f"{id_pedido} {pedido['estado']}, pieza {pedido['pieza']}"

@tool
def buscar_piezas(referencia: str) -> str:
    """Busca alternativas a una referencia de pieza del pedido."""
    print('[tool] buscar_piezas', referencia)
    if referencia.upper() == 'PF-102':
        return 'Alternativa PF-101 Brembo, Seat Ibiza 2012-2017, 39,90 €, stock 12.'
    return 'Sin alternativas verificadas para esa referencia.'

@tool
def tramitar_devolucion(id_pedido: str, runtime: ToolRuntime[Sesion]) -> str:
    """Solicita confirmación humana para iniciar una devolución simulada del pedido."""
    pedido = PEDIDOS.get(id_pedido.upper())
    if not pedido or pedido['email'] != runtime.context.email:
        return 'Acceso denegado.'
    # La autorización y las condiciones comerciales también se validan en servidor.
    decision = interrupt({'pregunta': '¿Confirmas iniciar la solicitud de devolución?',
                          'pedido': id_pedido, 'accion': 'solicitud simulada'})
    if decision is not True:
        return 'Solicitud cancelada. Sin cambios.'
    # Aquí no hay escritura real. En producción usar una clave de idempotencia.
    print('[tool] solicitud simulada', id_pedido)
    return 'Solicitud simulada registrada. Pendiente de validar plazo y estado de la pieza.'
