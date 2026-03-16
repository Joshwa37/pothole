"""
app.py — Flask backend for Pothole Detection Web App

Routes
------
GET  /                  Serve the main page
POST /upload            Accept video upload, process with model, return paths
GET  /video/<filename>  Stream video files from the uploads directory
"""

import os
import uuid
import cv2
import numpy as np
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask import Response
import model_loader

# ─── Configuration ────────────────────────────────────────────────────
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024  # 500 MB max upload

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"mp4", "avi", "mov", "mkv", "webm"}

# ─── Load model at startup ───────────────────────────────────────────
# Change the path below to your actual model weights file
MODEL_PATH = os.environ.get("MODEL_PATH", "runs/detect/train/weights/best.pt")
model_loader.load_model(MODEL_PATH)


# ─── Helpers ──────────────────────────────────────────────────────────
def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def generate_stream(video_path):
    cap = cv2.VideoCapture(video_path)

    while True:
        success, frame = cap.read()
        if not success:
            break

        detections = model_loader.predict(frame)
        annotated = draw_detections(frame.copy(), detections)

        ret, buffer = cv2.imencode('.jpg', annotated)
        frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

    cap.release()

def draw_detections(frame: np.ndarray, detections: list) -> np.ndarray:
    """Draw bounding boxes and labels on a frame."""
    for det in detections:
        x1, y1, x2, y2 = det["x1"], det["y1"], det["x2"], det["y2"]
        conf = det.get("confidence", 0)
        label = det.get("label", "pothole")

        # Draw filled rectangle header
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)

        # Label background
        text = f"{label} {conf:.0%}"
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
        cv2.rectangle(frame, (x1, y1 - th - 10), (x1 + tw + 6, y1), (0, 0, 255), -1)
        cv2.putText(frame, text, (x1 + 3, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)

    return frame


import subprocess


def process_video(input_path: str, output_path: str) -> dict:

    cap = cv2.VideoCapture(input_path)

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

   
    temp_path = output_path.replace(".mp4", "_temp.avi")

    fourcc = cv2.VideoWriter_fourcc(*"XVID")
    out = cv2.VideoWriter(temp_path, fourcc, fps, (width, height))

    total_detections = 0
    frames_with_detections = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        detections = model_loader.predict(frame)
        if detections:
            total_detections += len(detections)
            frames_with_detections += 1

        annotated = draw_detections(frame.copy(), detections)
        out.write(annotated)

    cap.release()
    out.release()

    # 🔥 Convert AVI → MP4 (H264)
    subprocess.run([
        "ffmpeg",
        "-y",
        "-i", temp_path,
        "-vcodec", "libx264",
        "-pix_fmt", "yuv420p",
        output_path
    ])

    os.remove(temp_path)

    return {
        "total_frames": total_frames,
        "frames_with_detections": frames_with_detections,
        "total_detections": total_detections,
    }


# ─── Routes ───────────────────────────────────────────────────────────
@app.route("/")
def index():
    """Serve the main page."""
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload_video():
    """Handle video upload, process it, and return results."""
    if "video" not in request.files:
        return jsonify({"error": "No video file provided"}), 400

    file = request.files["video"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": f"File type not allowed. Use: {', '.join(ALLOWED_EXTENSIONS)}"}), 400

    # Save with a unique name to avoid collisions
    ext = file.filename.rsplit(".", 1)[1].lower()
    unique_id = uuid.uuid4().hex[:8]
    original_name = f"{unique_id}_original.{ext}"
    processed_name = f"{unique_id}_processed.mp4"

    original_path = os.path.join(UPLOAD_FOLDER, original_name)
    processed_path = os.path.join(UPLOAD_FOLDER, processed_name)

    file.save(original_path)

    # Process through the model
    try:
        stats = process_video(original_path, processed_path)
    except Exception as e:
        return jsonify({"error": f"Processing failed: {str(e)}"}), 500

    return jsonify({
        "original_video": f"/video/{original_name}",
        "processed_video": f"/video/{processed_name}",
        "stats": stats,
    })


@app.route("/video/<filename>")
def serve_video(filename):
    """Stream a video file from the uploads directory."""
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/stream/<filename>')
def stream_video(filename):
    path = os.path.join(UPLOAD_FOLDER, filename)
    return Response(generate_stream(path),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


# ─── Entry point ──────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
