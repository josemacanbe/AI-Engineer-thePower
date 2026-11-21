from dibujo import dibujar
from paso1_grafo_simple import construir

if __name__ == '__main__':
    # LangGraph sabe dibujar el plano que hemos montado en el paso 1.
    html = dibujar(construir(), 'grafo-simple', 'Paso 2 · el grafo del paso 1')
    print('Dibujo guardado en grafo-simple.md y abierto en el navegador:', html.name)
