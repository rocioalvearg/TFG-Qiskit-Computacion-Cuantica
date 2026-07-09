from pathlib import Path
import json

from qiskit_ibm_runtime import QiskitRuntimeService
from qiskit.visualization import plot_histogram
import matplotlib.pyplot as plt


CARPETA_BASE = Path("resultados/ibm")
CARPETA_HISTOGRAMAS = CARPETA_BASE / "histogramas"
CARPETA_TABLAS = CARPETA_BASE / "tablas"

CARPETA_HISTOGRAMAS.mkdir(parents=True, exist_ok=True)
CARPETA_TABLAS.mkdir(parents=True, exist_ok=True)


# Leer automáticamente el job_id guardado
with open(CARPETA_TABLAS / "job_ibm_pendiente_bell_grover.json", "r", encoding="utf-8") as f:
    datos_job = json.load(f)

JOB_ID = datos_job["job_id"]

print("Recuperando resultados del Job ID:", JOB_ID)

service = QiskitRuntimeService()
job = service.job(JOB_ID)

print("Estado del job:", job.status())

resultado = job.result()

nombres_circuitos = ["bell", "grover_2q"]
resultados_ibm = {}

for i, nombre in enumerate(nombres_circuitos):
    pub_result = resultado[i]
    counts = pub_result.data.meas.get_counts()

    resultados_ibm[nombre] = counts

    print(f"\nCircuito: {nombre}")
    print("Conteos IBM:", counts)

    fig = plot_histogram(counts, title=f"{nombre} - IBM Quantum")
    fig.savefig(
        CARPETA_HISTOGRAMAS / f"histograma_{nombre}_ibm.png",
        dpi=300,
        bbox_inches="tight"
    )
    plt.close(fig)


datos_resultados = {
    "job_id": JOB_ID,
    "backend": datos_job.get("backend"),
    "shots": datos_job.get("shots"),
    "estado_final": str(job.status()),
    "resultados_ibm": resultados_ibm,
    "tabla_transpilacion": datos_job.get("tabla_transpilacion")
}

with open(CARPETA_TABLAS / "resultados_ibm_bell_grover.json", "w", encoding="utf-8") as f:
    json.dump(datos_resultados, f, indent=4, ensure_ascii=False)

print("\nResultados guardados correctamente.")
print("Archivo JSON: resultados/ibm/tablas/resultados_ibm_bell_grover.json")
print("Histogramas guardados en: resultados/ibm/histogramas")