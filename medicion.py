# script_medicion.py
import subprocess
import time

import matplotlib.pyplot as plt


def medir_tiempo_y_cpu(comando, intervalo_seg=0.1):
    """Ejecuta un comando y toma muestras de %CPU del proceso mientras corre."""
    proceso = subprocess.Popen(
        comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    tiempos = []
    cpu_muestras = []
    inicio = time.perf_counter()

    while proceso.poll() is None:
        ps_result = subprocess.run(
            ["ps", "-p", str(proceso.pid), "-o", "%cpu="],
            capture_output=True,
            text=True,
        )

        if ps_result.returncode == 0:
            valor = ps_result.stdout.strip()
            if valor:
                try:
                    cpu_muestras.append(float(valor))
                    tiempos.append(time.perf_counter() - inicio)
                except ValueError:
                    pass

        time.sleep(intervalo_seg)

    stdout, stderr = proceso.communicate()
    return proceso.returncode, stdout, stderr, tiempos, cpu_muestras


print("Compilando programas...")
compila_sec = subprocess.run(["clang", "integral_sec.c", "-o", "integral_sec"])
compila_par = subprocess.run(
    [
        "clang",
        "-Xclang",
        "-fopenmp",
        "-L/opt/homebrew/opt/libomp/lib",
        "-I/opt/homebrew/opt/libomp/include",
        "-lomp",
        "integral_par.c",
        "-o",
        "integral_par",
    ]
)

if compila_sec.returncode != 0 or compila_par.returncode != 0:
    raise RuntimeError("Error de compilacion. Revisa clang/libomp.")

print("Ejecutando versión secuencial...")
resultado_sec = subprocess.run(["./integral_sec"], capture_output=True, text=True)
if resultado_sec.returncode != 0:
    raise RuntimeError(f"Error en version secuencial: {resultado_sec.stderr.strip()}")

tiempo_sec = float(resultado_sec.stdout.strip())
print(f"Tiempo secuencial: {tiempo_sec:.4f} segundos")

hilos_list = list(range(10, 110, 10))  # Rango de 10 a 100 con saltos de 10
tiempos_par = []
speedups = []
cpu_promedios = []
cpu_maximos = []
trazas_cpu = {}

print("Ejecutando versión paralela...")
for hilos in hilos_list:
    retcode, stdout, stderr, t_cpu, muestras_cpu = medir_tiempo_y_cpu(
        ["./integral_par", str(hilos)]
    )
    if retcode != 0:
        raise RuntimeError(
            f"Error en version paralela ({hilos} hilos): {stderr.strip()}"
        )

    tiempo_par = float(stdout.strip())
    speedup = tiempo_sec / tiempo_par
    cpu_promedio = sum(muestras_cpu) / len(muestras_cpu) if muestras_cpu else 0.0
    cpu_max = max(muestras_cpu) if muestras_cpu else 0.0

    tiempos_par.append(tiempo_par)
    speedups.append(speedup)
    cpu_promedios.append(cpu_promedio)
    cpu_maximos.append(cpu_max)
    trazas_cpu[hilos] = (t_cpu, muestras_cpu)

    if stderr.strip():
        print(f"Aviso stderr ({hilos} hilos): {stderr.strip()}")

    print(
        f"Hilos: {hilos} | Tiempo: {tiempo_par:.4f} seg | "
        f"Speedup: {speedup:.2f}x | CPU prom: {cpu_promedio:.1f}% | CPU max: {cpu_max:.1f}%"
    )

# Generación de la gráfica de rendimiento
plt.figure(figsize=(10, 5))
plt.plot(hilos_list, tiempos_par, marker="o", color="b", label="Tiempo OpenMP")
plt.axhline(y=tiempo_sec, color="r", linestyle="--", label="Tiempo secuencial base")
plt.title("Rendimiento por cantidad de hilos")
plt.xlabel("Número de hilos")
plt.ylabel("Tiempo (segundos)")
plt.legend()
plt.grid(True)
plt.savefig("rendimiento_hilos.png")
print("Gráfica guardada como 'rendimiento_hilos.png'")

# Gráfica adicional: solo tiempos paralelos con escala Y ajustada (zoom)
plt.figure(figsize=(10, 5))
plt.plot(hilos_list, tiempos_par, marker="o", color="g", label="Tiempo OpenMP (zoom)")
plt.title("Tiempos paralelos por cantidad de hilos (zoom)")
plt.xlabel("Número de hilos")
plt.ylabel("Tiempo (segundos)")

y_min = min(tiempos_par)
y_max = max(tiempos_par)
y_margin = (y_max - y_min) * 0.1 if y_max > y_min else y_max * 0.05
plt.ylim(y_min - y_margin, y_max + y_margin)

# Callout del mejor tiempo (mínimo)
idx_min = min(range(len(tiempos_par)), key=tiempos_par.__getitem__)
best_hilos = hilos_list[idx_min]
best_tiempo = tiempos_par[idx_min]
plt.scatter(
    [best_hilos],
    [best_tiempo],
    color="crimson",
    s=90,
    zorder=5,
    label="Mejor tiempo",
)
plt.annotate(
    f"Min: {best_tiempo:.4f}s @ {best_hilos} hilos",
    xy=(best_hilos, best_tiempo),
    xytext=(12, 14),
    textcoords="offset points",
    arrowprops={"arrowstyle": "->", "color": "crimson", "lw": 1.5},
    bbox={"boxstyle": "round,pad=0.25", "fc": "white", "ec": "crimson", "alpha": 0.9},
)

plt.legend()
plt.grid(True)
plt.savefig("rendimiento_hilos_zoom.png")
print("Gráfica adicional guardada como 'rendimiento_hilos_zoom.png'")

# Gráfica: uso de CPU promedio y máximo por cantidad de hilos
plt.figure(figsize=(10, 5))
plt.plot(
    hilos_list, cpu_promedios, marker="o", color="tab:orange", label="CPU promedio"
)
plt.plot(hilos_list, cpu_maximos, marker="s", color="tab:red", label="CPU maximo")
plt.title("Uso de CPU del proceso por cantidad de hilos")
plt.xlabel("Número de hilos")
plt.ylabel("Uso de CPU del proceso (%)")
plt.legend()
plt.grid(True)
plt.savefig("uso_cpu_hilos.png")
print("Gráfica de CPU guardada como 'uso_cpu_hilos.png'")

# Gráfica: traza temporal de CPU para la mejor corrida (menor tiempo)
tiempos_best_cpu, muestras_best_cpu = trazas_cpu.get(best_hilos, ([], []))
if tiempos_best_cpu and muestras_best_cpu:
    plt.figure(figsize=(10, 5))
    plt.plot(tiempos_best_cpu, muestras_best_cpu, color="tab:blue")
    plt.title(f"Traza de CPU durante la mejor corrida ({best_hilos} hilos)")
    plt.xlabel("Tiempo transcurrido (s)")
    plt.ylabel("Uso de CPU del proceso (%)")
    plt.grid(True)
    plt.savefig("uso_cpu_traza_mejor_corrida.png")
    print("Traza CPU guardada como 'uso_cpu_traza_mejor_corrida.png'")
