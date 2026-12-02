"""Paso 4. Comparar ambos flujos con un conjunto de casos conocido."""

from comun import SIN_EVIDENCIA, rag_base
from paso3_crag import crear_grafo


# La referencia esperada se fija antes de ejecutar, junto con la decisión operativa.
CASOS = (
    ("Precio local", "¿Cuánto cuesta la BT-500?", {"precio": ("89,00 €", "CAT-BT500")}, False),
    ("Ficha obsoleta", "¿La batería BT-500 admite Start-Stop?",
     {"start_stop": ("No admite Start-Stop", "PROV-BT500")}, True),
    ("SKU vecino", "¿La BT-500 es batería EFB de 60 Ah con Start-Stop?",
     {"start_stop": ("No admite Start-Stop", "PROV-BT500")}, True),
    ("Consulta doble", "¿Precio de BT-500 y admite Start-Stop?",
     {"precio": ("89,00 €", "CAT-BT500"), "start_stop": ("No admite Start-Stop", "PROV-BT500")}, True),
    ("Garantía ausente", "¿Qué garantía tiene la PF-102?", {}, True),
    ("Evidencia parcial", "¿Precio y garantía de la FH-330?",
     {"precio": ("19,90 €", "CAT-FH330")}, True),
    ("Referencia ausente", "¿Cuánto cuesta la batería?", {}, False),
    ("Otro SKU válido", "¿La batería BT-550 admite Start-Stop?",
     {"start_stop": ("Sí admite Start-Stop", "CAT-BT550")}, False),
    ("Referencia desconocida", "¿Cuánto cuesta la ZZ-999?", {}, True),
)


def acierta(estado, esperado, consulta_proveedor, control_ruta=False):
    if estado["evidencia"] != esperado:
        return False
    if control_ruta and estado.get("consulto_proveedor", False) != consulta_proveedor:
        return False
    if estado.get("decision") == "aclarar" or not estado["sku"]:
        return estado["respuesta"].startswith("Indica un solo SKU")
    if set(estado["campos"]) - esperado.keys():
        return SIN_EVIDENCIA in estado["respuesta"]
    return SIN_EVIDENCIA not in estado["respuesta"]


if __name__ == "__main__":
    grafo = crear_grafo()
    base_ok = corregido_ok = consultas = 0
    print(f"{'Caso':24} {'Base':7} {'CRAG':7} {'Ruta local':12} Proveedor")
    print("-" * 70)
    for nombre, pregunta, esperado, respaldo in CASOS:
        base = rag_base.invoke(pregunta)
        corregido = grafo.invoke({"pregunta": pregunta})
        b = acierta(base, esperado, respaldo)
        c = acierta(corregido, esperado, respaldo, control_ruta=True)
        consulto = corregido.get("consulto_proveedor", False)
        base_ok += b
        corregido_ok += c
        consultas += consulto
        print(f"{nombre:24} {'OK' if b else 'FALLO':7} {'OK' if c else 'FALLO':7} "
              f"{corregido['decision']:12} {'sí' if consulto else 'no'}")
    print(f"\nBase {base_ok}/{len(CASOS)} | CRAG {corregido_ok}/{len(CASOS)} "
          f"| Consultas a proveedor {consultas}/{len(CASOS)}")
    raise SystemExit(0 if corregido_ok == len(CASOS) else 1)
