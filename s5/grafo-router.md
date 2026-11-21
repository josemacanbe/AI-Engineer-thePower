```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	clasificar(clasificar)
	pieza(pieza)
	pedido(pedido)
	devolucion(devolucion)
	otro(otro)
	__end__([<p>__end__</p>]):::last
	__start__ --> clasificar;
	clasificar -.-> devolucion;
	clasificar -.-> otro;
	clasificar -.-> pedido;
	clasificar -.-> pieza;
	devolucion --> __end__;
	otro --> __end__;
	pedido --> __end__;
	pieza --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```
