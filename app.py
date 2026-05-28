import os
import time
import uuid
from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO
import cv2

# Import tracking logic directly from your sibling pipeline module
from pipeline import process_frame  

app = Flask(__name__)
app.config['SECRET_KEY'] = 'transit_vision_secret_token_2026'

# Initialize SocketIO with cross-origin access allowed for clean socket handshakes
socketio = SocketIO(app, cors_allowed_origins="*")

# Global session pointer to safely swap active video tracking loops out of thread locks
current_stream_id = None

@app.route('/')
def index():
    """Serves the central real-time monitoring control console interface."""
    return render_template('dashboard.html')

@app.route('/upload-video', methods=['POST'])
def upload_video():
    global current_stream_id
    
    # Verify file array element existence
    if 'video_file' not in request.files:
        return jsonify({'message': 'No video track payload detected in request header.'}), 400
        
    file = request.files['video_file']
    if file.filename == '':
        return jsonify({'message': 'No valid filename selected.'}), 400

    # 1. Generate an isolated stream identification hash token
    new_stream_id = str(uuid.uuid4())
    current_stream_id = new_stream_id  # Signals any older loops to break instantly

    # 2. Persist uploaded file to local workspace disk structures
    upload_dir = os.path.join(app.root_path, 'static', 'uploads')
    os.makedirs(upload_dir, exist_ok=True)
    video_path = os.path.join(upload_dir, file.filename)
    file.save(video_path)

    # 3. Offload the heavy computer vision loop execution to an asynchronous background worker
    socketio.start_background_task(
        target=run_analytics_pipeline, 
        video_path=video_path, 
        stream_id=new_stream_id
    )

    return jsonify({'message': f'Pipeline successfully processing: {file.filename}'})

def run_analytics_pipeline(video_path, stream_id):
    global current_stream_id
    
    # Initialize OpenCV computer vision file stream capture pointer
    cap = cv2.VideoCapture(video_path)
    
    print(f"[SYSTEM ENGINE] Starting isolated worker process for Stream ID: {stream_id}")

    while cap.isOpened():
        # CRITICAL CHECKS: If a user mounts a NEW file, this global condition triggers an immediate graceful exit
        if current_stream_id != stream_id:
            print(f"[SYSTEM ENGINE] Interrupted stale pipeline instance: {stream_id}. Safely releasing resources.")
            break

        ret, frame = cap.read()
        if not ret:
            print(f"[SYSTEM ENGINE] Stream endpoint reached naturally for: {stream_id}")
            break  # Video ended cleanly

        try:
            # Execute your algorithmic custom frames extraction layer logic from pipeline.py
            # Expected outputs: integer/float tracking metrics and alert conditions
            density_count, status_message, trigger_alert = process_frame(frame)
        except Exception as pipeline_error:
            # Fallback metrics state in case pipeline frame math meets exception conditions
            density_count = 0
            status_message = f"PIPELINE EXCEPTION: {str(pipeline_error)}"
            trigger_alert = True

        # Broadcast the data packet down to ALL connected clients instantly over WebSockets
        socketio.emit('metrics_update', {
            'density_score': density_count,
            'status': status_message,
            'alert': trigger_alert,
            'timestamp': time.strftime("%H:%M:%S")
        })

        # Control throttling latency loop (0.04s ≈ 25 FPS frame playback synchronization)
        socketio.sleep(0.04)

    # Release OS media system level handles and clean up file stream allocation
    cap.release()
    print(f"[SYSTEM ENGINE] Resource context destruction finished for stream instance: {stream_id}")

if __name__ == '__main__':
    # Flask-SocketIO wrapper server startup invocation engine running on standard local port 5000
    socketio.run(app, debug=True)