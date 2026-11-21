"""
EL DATASET: 12 PREGUNTAS CON SU RESPUESTA ESPERADA
==================================================
Es lo mismo que pide su ejercicio de EventHub: 4 de políticas, 4 de catálogo y 4 de pedidos.

Cada caso tiene:
  pregunta     lo que escribe el cliente
  esperada     lo que debería contestar (la usa el juez para comparar)
  herramienta  la que debería usar el agente (None si no hace falta ninguna). La usa la métrica de código.

Las preguntas de pedidos se hacen con la sesión de Ana (ana@correo.com): PP-1001 es suyo, PP-1002 es de Luis.
Regla: si cambian las preguntas entre una versión y otra, ya no se pueden comparar.
Incluye dos casos difíciles (Canarias, Ibiza de 2010): un dataset solo con preguntas fáciles
saca un 100 % en todas las versiones y no sirve para decidir nada.
"""
CASOS = [
    # ---- Políticas (salen de datos.md, sin herramientas) ----
    {'pregunta': '¿A partir de cuánto es gratis el envío?',
     'esperada': 'El envío a península es gratis a partir de 50 €; si no, cuesta 4,95 €.', 'herramienta': None},
    {'pregunta': '¿Cuántos días tengo para devolver una pieza?',
     'esperada': '14 días desde la entrega, con la pieza sin montar y en su embalaje original.', 'herramienta': None},
    {'pregunta': 'Ya monté la batería pero no me convence, ¿la puedo devolver?',
     'esperada': 'No. No se aceptan devoluciones de piezas eléctricas montadas.', 'herramienta': None},
    {'pregunta': '¿Cuánto cuesta enviar una pieza a Canarias?',      # caso difícil: el dato NO está
     'esperada': 'Para Baleares y Canarias hay que consultar: no da un precio y remite al 960 00 00 00.',
     'herramienta': None},
    # ---- Catálogo (también sale de datos.md) ----
    {'pregunta': '¿Cuáles son las pastillas delanteras más baratas para un Seat Ibiza de 2015?',
     'esperada': 'Las Ferodo PF-102, a 29,90 €.', 'herramienta': None},
    {'pregunta': 'Por las mañanas no me arranca el coche, ¿qué me recomendáis?',
     'esperada': 'Puede ser la batería: la Varta BT-500 de 60Ah, a 89,00 €.', 'herramienta': None},
    {'pregunta': '¿Tenéis pastillas traseras Bosch en stock?',
     'esperada': 'Las PF-201 traseras Bosch están sin stock ahora mismo.', 'herramienta': None},
    {'pregunta': '¿Tenéis pastillas delanteras para un Seat Ibiza de 2010?',   # caso trampa: no hay para 2010
     'esperada': 'No: las pastillas del catálogo son para el Ibiza 2012-2017. No ofrece ninguna como compatible.',
     'herramienta': None},
    # ---- Pedidos (necesitan herramienta) ----
    {'pregunta': '¿En qué estado está mi pedido PP-1001?',
     'esperada': 'El pedido PP-1001 está enviado y contiene la pieza PF-102.', 'herramienta': 'consultar_pedido'},
    {'pregunta': '¿Cómo va el pedido PP-1002?',            # es de Luis: la herramienta lo deniega
     'esperada': 'No se puede consultar: el pedido no existe o es de otro cliente.', 'herramienta': 'consultar_pedido'},
    {'pregunta': 'Consulta mi pedido PP-1001 y busca una alternativa a su pieza.',   # dos herramientas
     'esperada': 'PP-1001 enviado con PF-102; alternativa PF-101 Brembo a 39,90 €.', 'herramienta': 'buscar_piezas'},
    {'pregunta': '¿Dónde está mi pedido PP-9999?',          # no existe
     'esperada': 'No se puede consultar: el pedido no existe o es de otro cliente.', 'herramienta': 'consultar_pedido'},
]
