from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit.visualization import plot_histogram
import matplotlib.pyplot as plt
import os
import math

# ------------------------------------------------------------
# Configuracion general
# ------------------------------------------------------------

N_QUBITS = 8
N_COLUMNS = 4
BITS_PER_COLUMN = 2
SHOTS = 2048

os.makedirs("resultados/circuitos", exist_ok=True)
os.makedirs("resultados/histogramas", exist_ok=True)

# Soluciones clasicas del problema de las 4 reinas.
# Cada lista indica la fila donde se coloca la reina en cada columna.
# Ejemplo: [1, 3, 0, 2] significa:
# columna 0 -> fila 1
# columna 1 -> fila 3
# columna 2 -> fila 0
# columna 3 -> fila 2

solutions_rows = [
    [1, 3, 0, 2],
    [2, 0, 3, 1]
]


# ------------------------------------------------------------
# Funciones auxiliares de codificacion
# ------------------------------------------------------------

def rows_to_qubit_string(rows):
    """
    Convierte una solucion [fila_col0, fila_col1, fila_col2, fila_col3]
    en una cadena de 8 bits en orden q0, q1, ..., q7.

    Cada columna se codifica con 2 qubits.
    """
    bits = []

    for row in rows:
        # Codificacion binaria little-endian de cada fila
        bits.append(row & 1)
        bits.append((row >> 1) & 1)

    return "".join(str(bit) for bit in bits)


def qubit_string_to_qiskit_output(qubit_string):
    """
    Qiskit muestra los resultados en orden inverso:
    c7 c6 ... c0. Por eso invertimos la cadena.
    """
    return qubit_string[::-1]


def output_to_rows(output_string):
    """
    Convierte una cadena de salida de Qiskit en la representacion
    de filas por columna.
    """
    qubit_string = output_string[::-1]
    rows = []

    for col in range(N_COLUMNS):
        bit_0 = int(qubit_string[2 * col])
        bit_1 = int(qubit_string[2 * col + 1])
        row = bit_0 + 2 * bit_1
        rows.append(row)

    return rows


def is_valid_solution(rows):
    """
    Comprueba si una configuracion cumple las restricciones
    del problema de las 4 reinas.
    """
    # No puede haber dos reinas en la misma fila
    if len(set(rows)) != len(rows):
        return False

    # No puede haber dos reinas en la misma diagonal
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            if abs(rows[i] - rows[j]) == abs(i - j):
                return False

    return True


# ------------------------------------------------------------
# Oraculo de fase
# ------------------------------------------------------------

def apply_phase_oracle_for_state(qc, target_qubit_string):
    """
    Marca un estado concreto cambiando su fase.
    El estado se indica en orden q0, q1, ..., q7.
    """
    # Convertir el estado objetivo en |111...1>
    for qubit, bit in enumerate(target_qubit_string):
        if bit == "0":
            qc.x(qubit)

    # Multi-controlled Z implementado con H + MCX + H
    qc.h(N_QUBITS - 1)
    qc.mcx(list(range(N_QUBITS - 1)), N_QUBITS - 1)
    qc.h(N_QUBITS - 1)

    # Deshacer la conversion anterior
    for qubit, bit in enumerate(target_qubit_string):
        if bit == "0":
            qc.x(qubit)


# ------------------------------------------------------------
# Difusor de Grover
# ------------------------------------------------------------

def apply_diffuser(qc):
    """
    Aplica el difusor de Grover sobre todos los qubits.
    """
    qc.h(range(N_QUBITS))
    qc.x(range(N_QUBITS))

    qc.h(N_QUBITS - 1)
    qc.mcx(list(range(N_QUBITS - 1)), N_QUBITS - 1)
    qc.h(N_QUBITS - 1)

    qc.x(range(N_QUBITS))
    qc.h(range(N_QUBITS))


# ------------------------------------------------------------
# Construccion del circuito
# ------------------------------------------------------------

target_qubit_strings = [rows_to_qubit_string(solution) for solution in solutions_rows]
target_output_strings = [
    qubit_string_to_qiskit_output(target) for target in target_qubit_strings
]

print("Soluciones clasicas del problema:")
for solution in solutions_rows:
    print(solution)

print("\nEstados objetivo en formato de salida de Qiskit:")
for state in target_output_strings:
    print(state, "->", output_to_rows(state))

N = 2 ** N_QUBITS
M = len(target_qubit_strings)
iterations = round((math.pi / 4) * math.sqrt(N / M))

print("\nNumero total de estados posibles:", N)
print("Numero de soluciones marcadas:", M)
print("Iteraciones de Grover utilizadas:", iterations)

qc = QuantumCircuit(N_QUBITS, N_QUBITS)

# Superposicion inicial
qc.h(range(N_QUBITS))

# Iteraciones de Grover
for _ in range(iterations):
    for target in target_qubit_strings:
        apply_phase_oracle_for_state(qc, target)

    apply_diffuser(qc)

# Medicion
qc.measure(range(N_QUBITS), range(N_QUBITS))

print("\nProfundidad del circuito:")
print(qc.depth())

print("\nNumero de puertas:")
print(qc.count_ops())


# ------------------------------------------------------------
# Guardar circuito
# ------------------------------------------------------------

fig_circuito = qc.draw(output="mpl", fold=80, idle_wires=False)
fig_circuito.savefig(
    "resultados/circuitos/n_reinas_4x4_simulador.png",
    dpi=300,
    bbox_inches="tight"
)


# ------------------------------------------------------------
# Simulacion
# ------------------------------------------------------------

simulator = AerSimulator()
result = simulator.run(qc, shots=SHOTS).result()
counts = result.get_counts()

print("\nResultados principales:")
sorted_counts = sorted(counts.items(), key=lambda item: item[1], reverse=True)

for state, count in sorted_counts[:10]:
    rows = output_to_rows(state)
    valid = is_valid_solution(rows)
    print(state, "->", count, "shots", "->", rows, "valida:", valid)

valid_counts = {
    state: count
    for state, count in counts.items()
    if is_valid_solution(output_to_rows(state))
}

total_valid = sum(valid_counts.values())

print("\nConteos asociados a soluciones validas:")
print(valid_counts)

print("\nPorcentaje de soluciones validas:")
print(round(100 * total_valid / SHOTS, 2), "%")


# ------------------------------------------------------------
# Guardar histograma
# ------------------------------------------------------------

fig_histograma = plot_histogram(counts, number_to_keep=10)
fig_histograma.savefig(
    "resultados/histogramas/histograma_n_reinas_4x4_simulador.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()