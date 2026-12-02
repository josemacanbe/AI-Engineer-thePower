"""Paso 1. Ver qué sale del catálogo antes de añadir el evaluador."""

import argparse

from comun import PREGUNTA, imprimir_recuperadas, rag_base


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pregunta", nargs="?", default=PREGUNTA)
    args = parser.parse_args()
    estado = rag_base.invoke(args.pregunta)
    print(f"Cliente: {args.pregunta}\nRecuperación:")
    imprimir_recuperadas(estado)
    print(f"\nPepito: {estado['respuesta']}")
