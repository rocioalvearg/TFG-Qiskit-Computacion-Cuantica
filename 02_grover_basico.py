from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit.visualization import plot_histogram
import matplotlib.pyplot as plt
import os

# Crear carpetas de resultados si no existen
os.makedirs("resultados/circuitos", exist_ok=True)
os.makedirs("resultados/histogramas", exist_ok=True)

# Circuito de Grover básico con 2 qubits
# Objetivo: marcar el estado |11>

qc = QuantumCircuit(2, 2)

# 1. Preparación en superposición uniforme
qc.h([0, 1])

# 2. Oráculo: marca el estado |11> cambiando su fase
qc.cz(0, 1)

# 3. Difusor de Grover
qc.h([0, 1])
qc.x([0, 1])
qc.cz(0, 1)
qc.x([0, 1])
qc.h([0, 1])

# 4. Medición
qc.measure([0, 1], [0, 1])

print("Circuito de Grover básico:")
print(qc)

print("\nProfundidad del circuito:")
print(qc.depth())

print("\nNúmero de puertas:")
print(qc.count_ops())

# Guardar circuito
fig_circuito = qc.draw(output="mpl")
fig_circuito.savefig(
    "resultados/circuitos/grover_basico_2qubits.png",
    dpi=300,
    bbox_inches="tight"
)

# Simulación ideal
simulator = AerSimulator()
result = simulator.run(qc, shots=1024).result()
counts = result.get_counts()

print("\nResultados de la simulación:")
print(counts)

# Guardar histograma
fig_histograma = plot_histogram(counts)
fig_histograma.savefig(
    "resultados/histogramas/histograma_grover_basico_2qubits.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()