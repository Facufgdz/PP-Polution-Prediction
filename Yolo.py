from flask import Flask, Response
from ultralytics import YOLO
import cv2

app = Flask(__name__)

# Carga el modelo YOLO
model = YOLO("./best.pt")

# Abre la cámara
cap = cv2.VideoCapture(0)

# Función generadora de frames
def generate_frames():
    while True:
        success, frame = cap.read()
        if not success:
            break

        # Procesa el frame con YOLO
        results = model(frame)
        annotated_frame = results[0].plot()

        # Codifica el frame como JPEG
        ret, buffer = cv2.imencode('.jpg', annotated_frame)
        if not ret:
            continue

        frame_bytes = buffer.tobytes()

        # Devuelve el frame en formato MJPEG
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

# Ruta del stream de video
@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

# Ruta base opcional
@app.route('/')
def index():
    return "Servidor activo. Abre /video_feed para ver la cámara procesada."

# Ejecuta el servidor Flask
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
