"""Dibuja un grafo de LangGraph en una página HTML y la abre en el navegador."""
import html as h
import sys
import webbrowser
from pathlib import Path

PLANTILLA = """<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8"><title>{titulo}</title>
<style>
 body {{ margin:0; font-family:system-ui,'Segoe UI',sans-serif; background:#f6f6f4; color:#16181d; }}
 header {{ background:#16181d; color:#fff; padding:16px 32px; font-size:22px; font-weight:800; }}
 header span {{ color:#f26b1d; }}
 main {{ display:flex; justify-content:center; padding:40px; }}
 .lienzo {{ background:#fff; border:1px solid #e5e7eb; border-radius:18px; padding:40px 80px; }}
 p {{ text-align:center; color:#6b7280; margin-top:0; }}
 pre.mermaid {{ display:flex; justify-content:center; margin:0; }}
 pre.mermaid svg {{ height:60vh; width:auto; max-width:none !important; }}
 .nodeLabel, .nodeLabel p {{ color:#16181d !important; font-weight:700; }}
</style></head>
<body><header>Recambios <span>Pepito</span> SL · {titulo}</header>
<main><div class="lienzo"><p>Dibujado automáticamente por LangGraph con <code>get_graph().draw_mermaid()</code></p>
<pre class="mermaid">
{mermaid}
</pre></div></main>
<script src="vendor/mermaid.min.js"></script>
<script>
 mermaid.initialize({{ startOnLoad:true, theme:'base', themeVariables:{{
   primaryColor:'#fff1e8', primaryBorderColor:'#f26b1d', primaryTextColor:'#16181d',
   lineColor:'#16181d', fontSize:'22px' }} }});
</script></body></html>"""


def dibujar(grafo, nombre: str, titulo: str) -> Path:
    mermaid = grafo.get_graph().draw_mermaid()
    carpeta = Path(__file__).parent
    # El .md es el entregable de su ejercicio; el .html es para proyectar en clase.
    (carpeta / f'{nombre}.md').write_text('```mermaid\n' + mermaid + '\n```\n', encoding='utf-8')
    # Quitamos los estilos por defecto (morados) para que use los colores de Pepito.
    limpio = '\n'.join(l for l in mermaid.splitlines() if 'classDef' not in l)
    limpio = limpio.replace('<p>__start__</p>', 'START').replace('<p>__end__</p>', 'END')
    html = carpeta / f'{nombre}.html'
    html.write_text(PLANTILLA.format(titulo=titulo, mermaid=h.escape(limpio)), encoding='utf-8')
    if sys.stdout.isatty():  # en verificar.py no abre pestañas
        webbrowser.open(html.resolve().as_uri())
    return html
