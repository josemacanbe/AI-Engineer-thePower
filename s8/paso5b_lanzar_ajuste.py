# Paso 5b · Lanzar el ajuste supervisado en Vertex AI (Google Cloud)
# Esto NO va con la clave de AI Studio: necesita un proyecto de Google Cloud con facturación,
# un bucket y haber hecho `gcloud auth application-default login`.
#
# Variables en el .env:
#   GOOGLE_CLOUD_PROJECT=mi-proyecto
#   GOOGLE_CLOUD_LOCATION=europe-west4
#   BUCKET_AJUSTE=gs://mi-bucket-pepito
#
#   python s8\paso5b_lanzar_ajuste.py            -> explica lo que haría, sin gastar nada
#   python s8\paso5b_lanzar_ajuste.py --lanzar   -> sube el JSONL y lanza el trabajo (cuesta dinero)
#   python s8\paso5b_lanzar_ajuste.py --estado projects/.../tuningJobs/123
import os
import sys
import time

from comun_s8 import load_dotenv  # noqa: F401

MODELO_BASE = "gemini-3.5-flash-lite"   # el más pequeño de los que admiten ajuste (lista de Vertex, nov-2026)
proyecto = os.getenv("GOOGLE_CLOUD_PROJECT")
region = os.getenv("GOOGLE_CLOUD_LOCATION", "europe-west4")
bucket = os.getenv("BUCKET_AJUSTE")

if "--lanzar" not in sys.argv and "--estado" not in sys.argv:
    print("Modo explicación (no se gasta nada):")
    print(f"  1. Subir salidas/train.jsonl a {bucket or 'gs://<tu-bucket>'}/pepito/train.jsonl")
    print(f"  2. Ajuste supervisado de {MODELO_BASE} en {proyecto or '<tu-proyecto>'} ({region})")
    print("  3. Esperar a que termine (de minutos a horas según la cola)")
    print("  4. Llamar al endpoint del modelo ajustado con thinking_level MINIMAL")
    print("  5. Pasarle los 30 de test y añadir su fila a la tabla del paso 4")
    print("\nPara hacerlo de verdad: rellena el .env y añade --lanzar")
    raise SystemExit

if not (proyecto and bucket):
    raise SystemExit("Faltan GOOGLE_CLOUD_PROJECT y BUCKET_AJUSTE en el .env")

from google import genai
from google.genai import types

# 1. EL CLIENTE en modo Vertex (empresa), no con la clave de AI Studio
client = genai.Client(vertexai=True, project=proyecto, location=region)

if "--estado" in sys.argv:
    job = client.tunings.get(name=sys.argv[sys.argv.index("--estado") + 1])
    print(job.state, job.tuned_model.endpoint if job.tuned_model else "")
    raise SystemExit

# 2. SUBIR el JSONL al bucket (gsutil o la consola web también valen)
from google.cloud import storage
nombre_bucket = bucket.removeprefix("gs://")
storage.Client(project=proyecto).bucket(nombre_bucket).blob("pepito/train.jsonl") \
    .upload_from_filename("s8/salidas/train.jsonl")
print("Subido a", f"{bucket}/pepito/train.jsonl")

# 3. LANZAR el trabajo de ajuste
job = client.tunings.tune(
    base_model=MODELO_BASE,
    training_dataset=types.TuningDataset(gcs_uri=f"{bucket}/pepito/train.jsonl"),
    config=types.CreateTuningJobConfig(tuned_model_display_name="pepito-clasificador", epoch_count=3),
)
print("Trabajo lanzado:", job.name)

# 4. ESPERAR (se puede cerrar y consultar luego con --estado)
while not job.has_ended:
    time.sleep(60)
    job = client.tunings.get(name=job.name)
    print("  ", job.state)

print("Endpoint del modelo ajustado:", job.tuned_model.endpoint)
print("Úsalo como model= en generate_content, con thinking_level='minimal'.")
