# Plantilla de cerebro para EventHub

Una carpeta de documentación para que la IA (Claude Code, Codex, Cursor...) entienda tu proyecto sin tener que explicárselo en cada chat. Es opcional y no cuenta para la nota del ejercicio.

## Cómo usarla

1. Copia esta carpeta dentro de tu repositorio con el nombre `cerebro/` (o en la raíz, como prefieras).
2. Rellena `CLAUDE.md` con lo tuyo. Es lo primero que lee la IA.
3. Al empezar un chat nuevo: «Lee cerebro/CLAUDE.md y cerebro/index.md antes de tocar nada».
4. Al acabar cada tarea, pide a la IA que apunte qué ha hecho en `log.md` y, si ha decidido algo importante, que cree una nota en `decisiones/`.

## Qué es cada cosa

| Archivo o carpeta | Para qué sirve |
|---|---|
| `CLAUDE.md` | Quién eres, qué es el proyecto, cómo se trabaja y qué reglas no se saltan |
| `AGENTS.md` | Lo mismo para Codex, Gemini y otros. Solo dice «lee CLAUDE.md» para no duplicar |
| `index.md` | El mapa: qué hay en cada carpeta y archivo, con una línea de descripción |
| `log.md` | El diario: qué se hizo, cuándo y por qué. Solo se añade, no se borra |
| `decisiones/` | Una nota por decisión importante (por qué ToolNode y no un nodo a mano, por ejemplo) |
| `versiones/` | Una nota por versión del ejercicio (V1 a V4) con qué cambia y cómo se ejecuta |
| `raw/` | Material de fuera que no se edita: el enunciado, capturas, PDFs |

Idea basada en la propuesta de wiki con LLM de Andrej Karpathy.
