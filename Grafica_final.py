import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
import os # Import os for file path manipulation

# --- 1. Load and preprocess data ---
archivo_csv = 'AirQualityUCI.csv'
# Assuming the file is named AirQualityUCI.csv and uses semicolon as separator
# ADD decimal=',' here!
df = pd.read_csv(archivo_csv, sep=';', decimal=',')

# Clean column names (remove leading/trailing spaces)
df.columns = df.columns.str.strip()

# Handle missing values in Date and Time columns first
# This is crucial to prevent "nan nan" strings when combining
df.dropna(subset=['Date', 'Time'], inplace=True)

# Ensure 'Date' and 'Time' columns are treated as strings
df['Date'] = df['Date'].astype(str)
df['Time'] = df['Time'].astype(str)

# Clean the 'Time' column: replace dots with colons if they exist
# Use regex=False for literal string replacement
df['Time'] = df['Time'].str.replace('.', ':', regex=False)

# Combine Date and Time with explicit format
# The date format appears to be 'DD/MM/YYYY' and time 'HH:MM:SS'
df['DateTime'] = pd.to_datetime(df['Date'] + ' ' + df['Time'], format='%d/%m/%Y %H:%M:%S')

# Columns to analyze
columnas = ['CO(GT)', 'NMHC(GT)', 'C6H6(GT)', 'NOx(GT)', 'NO2(GT)', 'PT08.S5(O3)', 'T', 'RH', 'AH']

# Handle missing values: The original dataset uses -200 for missing values.
# We need to replace these with NaN (Not a Number) first, then drop rows with NaN in relevant columns.
for col in columnas:
    # Ensure the column is numeric before replacing -200
    df[col] = pd.to_numeric(df[col], errors='coerce') # 'coerce' will turn non-convertible values into NaN
    df[col] = df[col].replace(-200, float('nan'))

# Drop rows where any of the analytical columns have NaN values
df.dropna(subset=columnas, inplace=True)


# --- 2. Define thresholds for each pollutant (approximated values) ---
# IMPORTANT: These values are approximations. You should replace them with
# official guidelines or expert-validated thresholds for accurate risk assessment.
UMBRALES_PELIGRO = {
    'CO(GT)': {'normal_max': 4, 'concerning_max': 9},  # ppm (e.g., WHO guidelines)
    'NMHC(GT)': {'normal_max': 100, 'concerning_max': 200}, # µg/m³ (example, often no direct guideline)
    'C6H6(GT)': {'normal_max': 2, 'concerning_max': 5},   # µg/m³ (e.g., WHO annual mean is 5 µg/m³)
    'NOx(GT)': {'normal_max': 20, 'concerning_max': 40},   # µg/m³ (NOx can be converted from NO2 guidelines)
    'NO2(GT)': {'normal_max': 20, 'concerning_max': 40},   # µg/m³ (WHO 1-hour mean: 200 µg/m³, annual: 40 µg/m³)
    'PT08.S5(O3)': {'normal_max': 60, 'concerning_max': 100}, # ppb (Ozone, e.g., WHO 8-hour mean: 100 µg/m³ ~ 50 ppb)
    'T': {'normal_max': 25, 'concerning_max': 30},     # °C (environmental comfort)
    'RH': {'normal_max': 60, 'concerning_max': 80},    # % (relative humidity comfort)
    'AH': {'normal_max': 15, 'concerning_max': 20}      # g/m³ (absolute humidity, varies)
}

# --- 3. Adapt the plotting function to return summary data ---
def generar_graficos_calidad_aire(dataframe, columnas_a_graficar, umbrales):
    summary_data = [] # List to store summary for each column

    for col in columnas_a_graficar:
        # Check if the column exists and has numeric data after processing
        if col in dataframe.columns and pd.api.types.is_numeric_dtype(dataframe[col]):
            data = dataframe[['DateTime', col]].copy()
            data.sort_values('DateTime', inplace=True)

            if data[col].empty:
                print(f"La columna '{col}' está vacía después del procesamiento.")
                summary_data.append({
                    'column': col,
                    'last_datetime': None,
                    'last_value': None,
                    'color': 'gray', # Default for no data
                    'risk_level': 'No Data',
                    'plot_file': None
                })
                continue # Skip plotting if no data

            # Get the last data point
            last_datetime = data['DateTime'].iloc[-1]
            last_value = data[col].iloc[-1]
            
            current_color = 'gray' # Default
            current_risk_level = 'Undefined'

            # Determine color and risk level based on thresholds
            if col in umbrales:
                normal_max = umbrales[col]['normal_max']
                concerning_max = umbrales[col]['concerning_max']

                if last_value <= normal_max:
                    current_color = 'green'
                    current_risk_level = 'Normal'
                elif last_value <= concerning_max:
                    current_color = 'yellow'
                    current_risk_level = 'Preocupante'
                else:
                    current_color = 'red'
                    current_risk_level = 'Peligroso'
            
            # Generate and save plot
            plt.figure(figsize=(12, 6))
            plt.plot(data['DateTime'], data[col], label=col, linewidth=1.5, color='blue')

            if col in umbrales:
                normal_max = umbrales[col]['normal_max']
                concerning_max = umbrales[col]['concerning_max']

                max_val = data[col].max()
                red_zone_upper_limit = max(concerning_max * 1.1, max_val * 1.1)
                red_zone_lower_limit = concerning_max

                plt.axhspan(0, normal_max, color='green', alpha=0.2, label='Normal')
                plt.axhspan(normal_max, concerning_max, color='yellow', alpha=0.2, label='Preocupante')
                if max_val > concerning_max or red_zone_upper_limit > red_zone_lower_limit:
                    plt.axhspan(red_zone_lower_limit, red_zone_upper_limit, color='red', alpha=0.2, label='Peligroso')

            plt.title(f"Evolución de {col} a lo largo del tiempo")
            plt.xlabel("Fecha y Hora")
            plt.ylabel(f"Concentración de {col}")
            plt.legend()
            plt.xticks(rotation=45)
            plt.tight_layout()
            plt.grid(True)
            
            plot_filename = f"grafico_{col}.png"
            plt.savefig(plot_filename)
            plt.close() # Close the plot to free memory
            #plt.show() # Remove plt.show() if running in a script that generates many plots

            # Add to summary
            summary_data.append({
                'column': col,
                'last_datetime': last_datetime.strftime('%Y-%m-%d %H:%M:%S'), # Format for display
                'last_value': round(last_value, 3), # Round for cleaner display
                'color': current_color,
                'risk_level': current_risk_level,
                'plot_file': plot_filename
            })
        else:
            print(f"La columna '{col}' no se encontró o no contiene datos numéricos en el DataFrame.")
            summary_data.append({
                'column': col,
                'last_datetime': None,
                'last_value': None,
                'color': 'gray', # Default for column not found/numeric
                'risk_level': 'No Data / Invalid Column',
                'plot_file': None
            })
            
    return summary_data

# --- Execute the plotting and get summary ---
if __name__ == "__main__":
    print("Iniciando procesamiento de datos y generación de gráficos...")
    pollution_summary = generar_graficos_calidad_aire(df, columnas, UMBRALES_PELIGRO)
    print("\n--- Resumen para index.hdlm ---")
    print("<div style='font-family: sans-serif; max-width: 800px; margin: auto;'>")
    print("  <h1>Estado Actual de la Calidad del Aire</h1>")
    print(f"  <p>Última actualización de datos: {pollution_summary[0]['last_datetime'] if pollution_summary and pollution_summary[0]['last_datetime'] else 'N/A'}</p>")
    print("  <div style='display: flex; flex-wrap: wrap; gap: 20px; justify-content: center;'>")
    
    for item in pollution_summary:
        if item['last_value'] is not None:
            # Determine background color for the card
            bg_color = {
                'green': '#e6ffe6',
                'yellow': '#fffacd',
                'red': '#ffe6e6',
                'gray': '#f0f0f0'
            }.get(item['color'], '#ffffff')

            text_color = {
                'green': '#006400',
                'yellow': '#8B8000',
                'red': '#8B0000',
                'gray': '#333333'
            }.get(item['color'], '#000000')

            print(f"""  
    <div style="
        border: 1px solid #ccc;
        border-radius: 8px;
        padding: 15px;
        width: 220px;
        box-shadow: 2px 2px 8px rgba(0,0,0,0.1);
        text-align: center;
        background-color: {bg_color};
        color: {text_color};
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    ">
      <h3 style="margin-top: 0; font-size: 1.1em; color: #333;">{item['column']}</h3>
      <p style="font-size: 1.4em; font-weight: bold; margin: 5px 0;">{item['last_value']}</p>
      <p style="font-size: 0.9em; margin: 5px 0;">Nivel: <strong style="color: {item['color']};">{item['risk_level']}</strong></p>
      {"<img src='./" + item['plot_file'] + "' alt='" + item['column'] + " chart' style='max-width: 100%; height: auto; margin-top: 10px; border-radius: 4px;'>" if item['plot_file'] else ''}
      <a href="./{item['plot_file']}" target="_blank" style="
          display: block;
          margin-top: 10px;
          text-decoration: none;
          color: #007bff;
          font-size: 0.85em;
      ">Ver Gráfico</a>
    </div>""")
        else:
            print(f"""
    <div style="
        border: 1px solid #ccc;
        border-radius: 8px;
        padding: 15px;
        width: 220px;
        box-shadow: 2px 2px 8px rgba(0,0,0,0.1);
        text-align: center;
        background-color: #f0f0f0;
        color: #666;
    ">
      <h3 style="margin-top: 0; font-size: 1.1em; color: #333;">{item['column']}</h3>
      <p style="font-size: 0.9em; margin: 5px 0;">{item['risk_level']}</p>
      <p style="font-size: 0.8em; margin: 5px 0;">No hay datos para mostrar</p>
    </div>""")

    print("  </div>")
    print("</div>")
    print("\n--- FIN Resumen ---")