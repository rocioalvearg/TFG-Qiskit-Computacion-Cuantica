from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit.visualization import plot_histogram
import matplotlib.pyplot as plt
import os

# Crear carpetas de resultados si no existen
os.makedirs("resultados/circuitos", exist_ok=True)
os.makedirs("resultados/histogramas", exist_ok=True)

# Circuito de Bell
qc = QuantumCircuit(2, 2)

qc.h(0)
qc.cx(0, 1)
qc.measure([0, 1], [0, 1])

print("Circuito cuántico:")
print(qc)

# Guardar dibujo del circuito
fig_circuito = qc.draw(output="mpl")
fig_circuito.savefig("resultados/circuitos/circuito_bell.png", dpi=300, bbox_inches="tight")

# Simulación
simulator = AerSimulator()
result = simulator.run(qc, shots=1024).result()
counts = result.get_counts()

print("Resultados de la simulación:")
print(counts)

# Guardar histograma
fig_histograma = plot_histogram(counts)
fig_histograma.savefig("resultados/histogramas/histograma_bell_simulador.png", dpi=300, bbox_inches="tight")

plt.show()