from qiskit import QuantumCircuit
import os

# Crear carpeta de resultados si no existe
os.makedirs("resultados/circuitos", exist_ok=True)

# Circuito QFT de 3 qubits
qc = QuantumCircuit(3, 3)

# QFT sobre 3 qubits
qc.h(0)
qc.cp(3.141592653589793 / 2, 1, 0)
qc.cp(3.141592653589793 / 4, 2, 0)

qc.h(1)
qc.cp(3.141592653589793 / 2, 2, 1)

qc.h(2)

# Inversion final del orden de los qubits
qc.swap(0, 2)

# Medicion opcional para representacion experimental
qc.measure([0, 1, 2], [0, 1, 2])

print("Circuito QFT de 3 qubits:")
print(qc)

print("\nProfundidad del circuito:")
print(qc.depth())

print("\nNumero de puertas:")
print(qc.count_ops())

# Guardar circuito
fig_circuito = qc.draw(output="mpl")
fig_circuito.savefig(
    "resultados/circuitos/qft_3qubits.png",
    dpi=300,
    bbox_inches="tight"
)