import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense
import matplotlib.pyplot as plt

# Ruta del archivo
file_path = "c:/Users/Cuent/Desktop/Polution Prediction/AirQualityUCI.csv"

# Leer el archivo con configuración adecuada
data = pd.read_csv(file_path, sep=';', decimal=',', encoding='latin1')

# Eliminar columnas vacías y la última fila si tiene NaN
data.dropna(axis=1, how='all', inplace=True)
data.dropna(inplace=True)

# Mostrar nombres exactos de columnas
print("Columnas disponibles:")
print(data.columns.tolist())

# Seleccionamos una columna que esté bien cargada, por ejemplo: 'CO(GT)'
columna_objetivo = 'CO(GT)'

# Convertir a numérico (si no lo es), y eliminar valores inválidos
data[columna_objetivo] = pd.to_numeric(data[columna_objetivo], errors='coerce')
data = data[[columna_objetivo]].dropna()

print(data.head())

# Escalado
scaler = MinMaxScaler()
scaled_data = scaler.fit_transform(data)

# Crear secuencias
def create_sequences(data, seq_length):
    x, y = [], []
    for i in range(seq_length, len(data)):
        x.append(data[i - seq_length:i])
        y.append(data[i])
    return np.array(x), np.array(y)

seq_length = 50
x, y = create_sequences(scaled_data, seq_length)
x = x.reshape((x.shape[0], x.shape[1], 1))

# Definir y entrenar el modelo
model = Sequential()
model.add(LSTM(100, return_sequences=True, input_shape=(x.shape[1], 1)))
model.add(LSTM(100))
model.add(Dense(1))
model.compile(optimizer="adam", loss="mean_squared_error")
model.fit(x, y, epochs=10, batch_size=32)

# Predicción
predicted = model.predict(x)
predicted = scaler.inverse_transform(predicted)
y_real = scaler.inverse_transform(y)

# Número de pasos a predecir: 1 año = 8760 horas
future_steps = 8760

# Última secuencia conocida del conjunto de datos
last_sequence = scaled_data[-seq_length:]
predictions = []

for _ in range(future_steps):
    # Darle forma adecuada para el modelo
    input_seq = last_sequence.reshape((1, seq_length, 1))
    pred = model.predict(input_seq, verbose=0)
    
    predictions.append(pred[0, 0])
    
    # Agregar la nueva predicción y quitar la más antigua
    last_sequence = np.append(last_sequence[1:], [[pred[0, 0]]], axis=0)

# Invertir la escala de las predicciones
predictions_rescaled = scaler.inverse_transform(np.array(predictions).reshape(-1, 1))

# Mostrar predicciones
plt.figure(figsize=(12,6))
plt.plot(predictions_rescaled, label="Predicción año siguiente")
plt.xlabel("Horas futuras")
plt.ylabel(columna_objetivo)
plt.title("Predicción 1 año adelante (8760 horas)")
plt.legend()
plt.grid(True)
plt.show()

# Clasificación de niveles
def clasificar_nivel(co):
    if co <= 5:
        return "normal"
    elif 5 < co <= 9:
        return "peligroso"
    else:
        return "catastrófico"

# Revisar si en la predicción futura se alcanzan niveles peligrosos o catastróficos
alerta = any(valor > 5 for valor in predictions_rescaled.flatten())

if alerta:
    print("⚠️ ALERTA: Se predicen niveles peligrosos o catastróficos de CO en el próximo año.")
else:
    print("✅ No se detectan niveles peligrosos de CO en el próximo año.")


df_alerta = pd.DataFrame({
    "CO_predicho": predictions_rescaled.flatten(),
    "nivel": [clasificar_nivel(v) for v in predictions_rescaled.flatten()]
})
df_alerta.to_csv("predicciones_con_alerta.csv", index=False)

# Clasificación de niveles
def clasificar_nivel(co):
    if co <= 5:
        return "normal"
    elif 5 < co <= 9:
        return "peligroso"
    else:
        return "catastrófico"

# Detectar si existe algún valor peligroso o peor
niveles = [clasificar_nivel(v) for v in predictions_rescaled.flatten()]
alerta = any(n in ["peligroso", "catastrófico"] for n in niveles)

# Crear mensaje
mensaje_alerta = {
    "alerta": alerta,
    "mensaje": "⚠️ Se predicen niveles peligrosos o catastróficos de CO en el próximo año." if alerta else "✅ No hay niveles peligrosos de CO pronosticados.",
    "niveles_detectados": list(set(niveles))
}

# Guardar JSON para frontend
import json
with open("alerta.json", "w") as f:
    json.dump(mensaje_alerta, f, indent=4)

print("📦 Archivo 'alerta.json' generado.")
