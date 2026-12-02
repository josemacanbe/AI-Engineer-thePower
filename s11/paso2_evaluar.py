"""Paso 2. Estimar si el contexto cubre la consulta antes de responder."""

import argparse

from comun import Estado, evaluar, imprimir_recuperadas, interpretar, recuperar


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pregunta", nargs="?")
    args = parser.parse_args()
    preguntas = [args.pregunta] if args.pregunta else [
        "¿Cuánto cuesta la BT-500?",
        "¿La batería BT-500 admite Start-Stop?",
        "¿Precio de BT-500 y admite Start-Stop?",
    ]
    for pregunta in preguntas:
        estado: Estado = {"pregunta": pregunta, **interpretar(pregunta)}
        estado.update(recuperar(estado))
        print(f"\nCliente: {pregunta}")
        imprimir_recuperadas(estado)
        print(evaluar(estado))
