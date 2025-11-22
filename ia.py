import random
import serial
import time
import os
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime

# --- Configuración del puerto serial ---
# SERIAL_PORT = 'COM3'  # Cambiá esto por el puerto correcto (ej. /dev/ttyUSB0 en Linux)
# BAUD_RATE = 9600

# --- Umbrales de gases (ppm) ---
UMBRAL_GASES = {
    "CO": (9, 35),
    "NH3": (25, 50),
    "NO2": (1, 3),
    "CH4": (1000, 5000),
    "Etanol": (400, 1000),
}

# --- Inicializar CSV de log ---
LOG_FILE = "log_riesgos.csv"

if os.path.exists(LOG_FILE):
    os.remove(LOG_FILE)

# Crear el archivo vacío con encabezados
pd.DataFrame(columns=["timestamp", "gas", "valor", "nivel", "riesgo"]).to_csv(LOG_FILE, index=False)

# --- Clasificación del riesgo ---
def clasificar_riesgo(gas, valor):
    bajo, alto = UMBRAL_GASES.get(gas, (0, 0))
    if valor < bajo:
        return "Verde", "Sin riesgo"
    elif valor < alto:
        return "Amarillo", "Riesgo moderado"
    else:
        return "Rojo", "Riesgo crítico"

# --- Lectura del serial ---
# def leer_serial():
    # try:
    #     with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1) as ser:
    #         print(f"[OK] Escuchando en {SERIAL_PORT}...")
    #         while True:
    #             line = ser.readline().decode('utf-8').strip()
    #             if line:
    #                 try:
    #                     # Espera algo como: "CO:15;NH3:28;CH4:1200"
    #                     gases = line.split(";")
    #                     timestamp = datetime.now().isoformat()
    #                     for gas_data in gases:
    #                         gas, valor = gas_data.split(":")
    #                         valor = float(valor)
    #                         color, riesgo = clasificar_riesgo(gas, valor)
    #                         print(f"[{timestamp}] {gas}: {valor} ppm -> {riesgo} ({color})")

    #                         # Guardar al CSV
    #                         df = pd.DataFrame([{
    #                             "timestamp": timestamp,
    #                             "gas": gas,
    #                             "valor": valor,
    #                             "nivel": color,
    #                             "riesgo": riesgo
    #                         }])
    #                         df.to_csv(LOG_FILE, mode='a', header=False, index=False)

    #                 except ValueError:
    #                     print(f"[Error] Formato inválido: {line}")
    # except serial.SerialException as e:
    #     print(f"[ERROR] No se pudo abrir el puerto serial: {e}")
estado_gases = {}

def simular_lecturas():
    gases = ["CO", "NH3", "NO2", "CH4", "Etanol"]
    valores_simulados = {}

    for gas in gases:
        bajo, alto = UMBRAL_GASES[gas]

        # Inicializamos si no existía
        if gas not in estado_gases:
            # Valor inicial en un 70% del umbral bajo
            estado_gases[gas] = bajo * 0.7

        valor = estado_gases[gas]
        incremento_total = 0

        # Fase 1: 25% de chance de subir 20%
        if random.random() < 0.20:
            incremento_total += random.uniform(valor * 0.15, valor * 0.2)
            # Fase 2: 35% chance de otro 20%
            if random.random() < 0.30:
                incremento_total += random.uniform(valor * 0.15, valor * 0.2)
                # Fase 3: 50% chance de otro 20%
                if random.random() < 0.4:
                    incremento_total += random.uniform(valor * 0.15, valor * 0.2)


        else:
            # Si no hay pico, chance de bajar un poco (para simular oscilaciones normales)
            if random.random() < 0.2:
                decremento = random.uniform(valor * 0.1, valor * 0.15)
                incremento_total -= decremento

        # Aplicar el cambio
        nuevo_valor = valor + incremento_total
        # Evitar valores negativos o absurdamente bajos
        nuevo_valor = max(nuevo_valor, bajo * 0.5)
        # Guardar el estado actualizado
        estado_gases[gas] = round(nuevo_valor, 2)

        valores_simulados[gas] = estado_gases[gas]

    return valores_simulados

def generar_graficos():
    df = pd.read_csv(LOG_FILE)
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    gases = df["gas"].unique()

    for gas in gases:
        data = df[df["gas"] == gas].copy()
        data.sort_values("timestamp", inplace=True)

        plt.figure(figsize=(10, 5))
        plt.plot(data["timestamp"], data["valor"], label=gas, linewidth=1.5, color="blue")
        plt.scatter(data["timestamp"], data["valor"], c=data["nivel"].map({"Verde": "green", "Amarillo": "orange", "Rojo": "red"}), s=40)


        # Agregar zonas de riesgo (verde/amarillo/rojo)
        bajo, alto = UMBRAL_GASES[gas]
        plt.axhspan(0, bajo, color='green', alpha=0.2, label='Verde')
        plt.axhspan(bajo, alto, color='yellow', alpha=0.2, label='Amarillo')
        plt.axhspan(alto, data["valor"].max()*1.2, color='red', alpha=0.2, label='Rojo')

        plt.title(f"Evolución del gas {gas} en el tiempo")
        plt.xlabel("Tiempo")
        plt.ylabel("Concentración (ppm)")
        plt.legend()
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.grid(True)
        plt.savefig(f"grafico_{gas}.png")
        plt.show()


# --- Loop principal (simulación por 1 minuto) ---
def main():
    print("[SIMULACIÓN INICIADA]")
    tiempo_inicio = time.time()
    duracion =  60# segundos

    while True:
        if time.time() - tiempo_inicio > duracion:
            print("[FIN DE SIMULACIÓN] Generando gráficos...")
            break

        lecturas = simular_lecturas()
        timestamp = datetime.now().isoformat()

        for gas, valor in lecturas.items():
            color, riesgo = clasificar_riesgo(gas, valor)
            print(f"[{timestamp}] {gas}: {valor} ppm -> {riesgo} ({color})")

            df = pd.DataFrame([{
                "timestamp": timestamp,
                "gas": gas,
                "valor": valor,
                "nivel": color,
                "riesgo": riesgo
            }])
            df.to_csv(LOG_FILE, mode='a', header=False, index=False)

        time.sleep(1)

    generar_graficos()



# --- Ejecutar ---
# if __name__ == "__main__":
#     leer_serial()

if __name__ == "__main__":
    main()