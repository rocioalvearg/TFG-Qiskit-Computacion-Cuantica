from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit.visualization import plot_histogram
import matplotlib.pyplot as plt
import os
import math

# ------------------------------------------------------------
# Configuracion general
# ------------------------------------------------------------

N_QUBITS = 6
N_VARIABLE_COLUMNS = 3
BITS_PER_COLUMN = 2
SHOTS = 2048

os.makedirs("resultados/circuitos", exist_ok=True)
os.makedirs("resultados/histogramas", exist_ok=True)

# Se fija una reina en la columna 0, fila 1
fixed_column = 0
fixed_row = 1

# Solucion completa compatible con la reina fija
complete_solution = [1, 3, 0, 2]

# Como la columna 0 ya esta fijada, solo codificamos columnas 1, 2 y 3
variable_solution_rows = complete_solution[1:]


# ------------------------------------------------------------
# Funciones auxiliares
# ------------------------------------------------------------

def rows_to_qubit_string(rows):
    """
    Convierte las filas de las columnas variables en una cadena
    de bits en orden q0, q1, ..., q5.
    """
    bits = []

    for row in rows:
        bits.append(row & 1)
        bits.append((row >> 1) & 1)

    return "".join(str(bit) for bit in bits)


def qubit_string_to_qiskit_output(qubit_string):
    """
    Qiskit muestra los resultados en orden inverso.
    """
    return qubit_string[::-1]


def output_to_variable_rows(output_string):
    """
    Convierte una salida de Qiskit en filas para las columnas variables.
    """
    qubit_string = output_string[::-1]
    rows = []

    for col in range(N_VARIABLE_COLUMNS):
        bit_0 = int(qubit_string[2 * col])
        bit_1 = int(qubit_string[2 * col + 1])
        row = bit_0 + 2 * bit_1
        rows.append(row)

    return rows


def output_to_complete_rows(output_string):
    """
    Reconstruye la solucion completa incluyendo la reina fija.
    """
    variable_rows = output_to_variable_rows(output_string)
    return [fixed_row] + variable_rows


def is_valid_solution(rows):
    """
    Comprueba si una configuracion completa cumple las restricciones
    del problema de las 4 reinas.
    """
    if len(set(rows)) != len(rows):
        return False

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
    """
    for qubit, bit in enumerate(target_qubit_string):
        if bit == "0":
            qc.x(qubit)

    qc.h(N_QUBITS - 1)
    qc.mcx(list(range(N_QUBITS - 1)), N_QUBITS - 1)
    qc.h(N_QUBITS - 1)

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

target_qubit_string = rows_to_qubit_string(variable_solution_rows)
target_output_string = qubit_string_to_qiskit_output(target_qubit_string)

print("Reina fija:")
print("Columna:", fixed_column, "Fila:", fixed_row)

print("\nSolucion completa compatible:")
print(complete_solution)

print("\nFilas variables codificadas:")
print(variable_solution_rows)

print("\nEstado objetivo en formato de salida de Qiskit:")
print(target_output_string, "->", output_to_complete_rows(target_output_string))

N = 2 ** N_QUBITS
M = 1
iterations = round((math.pi / 4) * math.sqrt(N / M))

print("\nNumero total de estados posibles:", N)
print("Numero de soluciones marcadas:", M)
print("Iteraciones de Grover utilizadas:", iterations)

qc = QuantumCircuit(N_QUBITS, N_QUBITS)

# Superposicion inicial de las columnas variables
qc.h(range(N_QUBITS))

# Iteraciones de Grover
for _ in range(iterations):
    apply_phase_oracle_for_state(qc, target_qubit_string)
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
    "resultados/circuitos/n_reinas_4x4_reina_fija.png",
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
    rows = output_to_complete_rows(state)
    valid = is_valid_solution(rows)
    print(state, "->", count, "shots", "->", rows, "valida:", valid)

valid_counts = {
    state: count
    for state, count in counts.items()
    if is_valid_solution(output_to_complete_rows(state))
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
    "resultados/histogramas/histograma_n_reinas_4x4_reina_fija.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()