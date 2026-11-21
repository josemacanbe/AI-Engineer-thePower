from pathlib import Path
import subprocess, sys, json, re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

root = Path(__file__).resolve().parent
local = '--local' in sys.argv
out = root/'salidas'/'local' if local else root/'salidas'
out.mkdir(parents=True, exist_ok=True)
scripts = sorted(root.glob('paso*.py'))
def run(p):
    try:
        r = subprocess.run([sys.executable, '-X', 'utf8', str(p)] + (['--local'] if local else []), cwd=root.parent,
                           capture_output=True, encoding='utf-8', timeout=180)
        output, code = r.stdout + r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        output = (e.stdout or b'').decode('utf-8', errors='replace') if isinstance(e.stdout, bytes) else (e.stdout or '')
        output += '\nTIEMPO MÁXIMO DE PRUEBA ALCANZADO (180 s)\n'
        code = 124
    output = re.sub(r'sk-[A-Za-z0-9_\-]{12,}', '[CLAVE OCULTA]', output)
    (out/f'{p.stem}.txt').write_text(output, encoding='utf-8')
    return {'archivo': p.name, 'exit_code': code, 'lineas': len(output.splitlines())}

with ThreadPoolExecutor(max_workers=3) as pool:
    rows = []
    for f in as_completed([pool.submit(run, p) for p in scripts]):
        row = f.result()
        rows.append(row)
        print(json.dumps(row), flush=True)
(out/'verificacion.json').write_text(json.dumps({
    'fecha': datetime.now().isoformat(), 'python': sys.executable,
    'resultados': sorted(rows, key=lambda r:r['archivo'])}, indent=2), encoding='utf-8')
