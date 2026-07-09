from pathlib import Path
from datetime import datetime
import json

from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit.visualization import plot_histogram
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler

import matplotlib.pyplot as plt


# ------------------------------------------------------------
# CONFIGURACIÓN
# ------------------------------------------------------------

SHOTS = 1024

# Primero déjalo en False para probar todo en local.
# Cuando ya esté todo preparado y tengas el token guardado, cambia a True.
EJECUTAR_EN_IBM = True

CARPETA_BASE = Path("resultados/ibm")
CARPETA_HISTOGRAMAS = CARPETA_BASE / "histogramas"
CARPETA_TABLAS = CARPETA_BASE / "tablas"

CARPETA_HISTOGRAMAS.mkdir(parents=True, exist_ok=True)
CARPETA_TABLAS.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------
# CIRCUITOS
# ------------------------------------------------------------

def crear_circuito_bell():
    qc = QuantumCircuit(2, name="bell")
    qc.h(0)
    qc.cx(0, 1)
    qc.measure_all()
    return qc


def crear_circuito_grover_2q():
    qc = QuantumCircuit(2, name="grover_2q")

    # Superposición inicial
    qc.h([0, 1])

    # Oráculo: marca el estado |11>
    qc.cz(0, 1)

    # Difusor de Grover para 2 qubits
    qc.h([0, 1])
    qc.x([0, 1])
    qc.cz(0, 1)
    qc.x([0, 1])
    qc.h([0, 1])

    qc.measure_all()
    return qc


def guardar_histograma(counts, nombre_archivo, titulo):
    fig = plot_histogram(counts, title=titulo)
    fig.savefig(CARPETA_HISTOGRAMAS / nombre_archivo, dpi=300, bbox_inches="tight")
    plt.close(fig)


def resumen_circuito(qc):
    return {
        "nombre": qc.name,
        "num_qubits": qc.num_qubits,
        "profundidad": qc.depth(),
        "puertas": dict(qc.count_ops())
    }


# ------------------------------------------------------------
# SIMULACIÓN LOCAL
# ------------------------------------------------------------
def ejecutar_en_simulador(circuitos):
    print("\n=== SIMULACIÓN IDEAL CON AERSIMULATOR ===")

    simulador = AerSimulator()
    resultados = {}

    for circuito in circuitos:
        circuito_sim = transpile(circuito, simulador)
        resultado = simulador.run(circuito_sim, shots=SHOTS).result()
        counts = resultado.get_counts()

        resultados[circuito.name] = {
            "counts": counts,
            "resumen_circuito": resumen_circuito(circuito)
        }

        print(f"\nCircuito: {circuito.name}")
        print("Conteos simulador:", counts)
        print("Profundidad:", circuito.depth())
        print("Puertas:", circuito.count_ops())

        guardar_histograma(
            counts,
            f"histograma_{circuito.name}_simulador.png",
            f"{circuito.name} - simulador ideal"
        )

    return resultados

def ejecutar_en_ibm(circuitos):
    print("\n=== EJECUCIÓN EN IBM QUANTUM ===")

    service = QiskitRuntimeService()

    # Se revisan los backends accesibles desde la instancia Open.
    # Aunque aparezcan en mantenimiento, se elegirá el de menor cola
    # para dejar el job enviado y pendiente de ejecución.
    candidatos = ["ibm_kingston", "ibm_marrakesh", "ibm_fez"]

    candidatos_con_cola = []
    backends_validos = []

    for nombre in candidatos:
        b = service.backend(nombre)
        status = b.status()
        mensaje = (status.status_msg or "").lower()

        print(f"\nBackend candidato: {nombre}")
        print("Operativo:", status.operational)
        print("Trabajos pendientes:", status.pending_jobs)
        print("Mensaje:", status.status_msg)

        candidatos_con_cola.append((status.pending_jobs, b))

        if status.operational and "maintenance" not in mensaje:
            backends_validos.append((status.pending_jobs, b))

    if backends_validos:
        backend = sorted(backends_validos, key=lambda x: x[0])[0][1]
        print("\nSe ha encontrado un backend sin mantenimiento.")
    else:
        backend = sorted(candidatos_con_cola, key=lambda x: x[0])[0][1]
        print("\nTodos los backends aparecen en mantenimiento.")
        print("Se selecciona igualmente el backend con menor cola para dejar el job pendiente.")

    print("\nBackend seleccionado:", backend.name)
    print("Número de qubits del backend:", backend.num_qubits)

    # Transpilación para el backend real.
    pm = generate_preset_pass_manager(
        backend=backend,
        optimization_level=1
    )

    circuitos_transpilados = pm.run(circuitos)

    print("\n=== COMPARACIÓN ANTES / DESPUÉS DE TRANSPILACIÓN ===")
    tabla_transpilacion = []

    for original, transp in zip(circuitos, circuitos_transpilados):
        fila = {
            "circuito": original.name,
            "profundidad_original": original.depth(),
            "puertas_original": dict(original.count_ops()),
            "profundidad_transpilada": transp.depth(),
            "puertas_transpiladas": dict(transp.count_ops())
        }

        tabla_transpilacion.append(fila)

        print(f"\nCircuito: {original.name}")
        print("Profundidad original:", original.depth())
        print("Puertas originales:", original.count_ops())
        print("Profundidad transpilada:", transp.depth())
        print("Puertas transpiladas:", transp.count_ops())

    sampler = Sampler(mode=backend)

    # Se envían los dos circuitos en un único job.
    # IMPORTANTE: aquí NO usamos job.result(), para no quedarnos bloqueados esperando.
    try:
        job = sampler.run(circuitos_transpilados, shots=SHOTS)
    except TypeError:
        sampler.options.default_shots = SHOTS
        job = sampler.run(circuitos_transpilados)

    print("\nJob enviado correctamente a IBM Quantum.")
    print("Job ID:", job.job_id())
    print("Estado inicial:", job.status())
    print("No se esperarán los resultados en esta ejecución.")
    print("Podrás recuperarlos más tarde usando el Job ID.")

    datos_envio = {
        "fecha_envio": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "shots": SHOTS,
        "backend": backend.name,
        "num_qubits_backend": backend.num_qubits,
        "job_id": job.job_id(),
        "estado_inicial": str(job.status()),
        "tabla_transpilacion": tabla_transpilacion
    }

    with open(CARPETA_TABLAS / "job_ibm_pendiente_bell_grover.json", "w", encoding="utf-8") as f:
        json.dump(datos_envio, f, indent=4, ensure_ascii=False)

    return datos_envio
# ------------------------------------------------------------
# PROGRAMA PRINCIPAL
# ------------------------------------------------------------

if __name__ == "__main__":
    bell = crear_circuito_bell()
    grover = crear_circuito_grover_2q()

    circuitos = [bell, grover]

    resultados_simulador = ejecutar_en_simulador(circuitos)

    with open(CARPETA_TABLAS / "resultados_simulador_bell_grover.json", "w", encoding="utf-8") as f:
        json.dump(resultados_simulador, f, indent=4, ensure_ascii=False)

    if EJECUTAR_EN_IBM:
        ejecutar_en_ibm(circuitos)
    else:
        print("\nEJECUTAR_EN_IBM = False")
        print("Solo se ha ejecutado la simulación local.")
        print("Cuando quieras enviar el job a IBM, cambia EJECUTAR_EN_IBM a True.")