# 🕳️ Pothole Detector — AI Video Analysis

A Flask web application that lets you upload road footage and automatically detects potholes frame-by-frame using your trained ML model.

![Python](https://img.shields.io/badge/Python-3.8+-blue)
![Flask](https://img.shields.io/badge/Flask-Backend-green)
![OpenCV](https://img.shields.io/badge/OpenCV-Video_Processing-orange)

---

## ✨ Features

- **Drag & drop** video upload (MP4, AVI, MOV, MKV, WebM)
- **Frame-by-frame** processing with bounding-box annotations
- **Side-by-side** playback of original and processed video
- **Detection stats** — total frames, frames with potholes, total detections
- Dark-themed, responsive UI

---

## 📂 Project Structure

```
pothole/
├── app.py              ← Flask routes & video processing pipeline
├── model_loader.py     ← 🔌 YOUR MODEL GOES HERE
├── requirements.txt    ← Python dependencies
├── README.md
├── static/
│   ├── css/style.css
│   └── js/main.js
├── templates/
│   └── index.html
└── uploads/            ← auto-created at runtime
```

---

## 🚀 Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Plug in your model → [`model_loader.py`](model_loader.py)

Open `model_loader.py` and replace the two placeholder functions:

#### `load_model(path)`

Load your trained model from disk. Example for **YOLOv8**:

```python
from ultralytics import YOLO

def load_model(model_path="best.pt"):
    global _model
    _model = YOLO(model_path)
```

#### `predict(frame)`

Run inference on a single BGR frame (numpy array) and return a list of detections:

```python
def predict(frame):
    results = _model(frame)
    detections = []
    for box in results[0].boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        detections.append({
            "x1": x1, "y1": y1,
            "x2": x2, "y2": y2,
            "confidence": float(box.conf[0]),
            "label": "pothole"
        })
    return detections
```

Each detection must be a dict with these keys:

| Key          | Type    | Description                |
|--------------|---------|----------------------------|
| `x1`         | `int`   | Top-left x coordinate      |
| `y1`         | `int`   | Top-left y coordinate      |
| `x2`         | `int`   | Bottom-right x coordinate  |
| `y2`         | `int`   | Bottom-right y coordinate  |
| `confidence` | `float` | Detection confidence 0–1   |
| `label`      | `str`   | Class name, e.g. "pothole" |

### 3. (Optional) Set model path

By default the app looks for `best.pt` in the project root. You can change this with an environment variable:

```bash
set MODEL_PATH=path\to\your\weights.pt    # Windows
export MODEL_PATH=path/to/your/weights.pt  # Linux/Mac
```

### 4. Run the app

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser, upload a video, and view the results!

---

## 🔌 Where to Integrate Your Model

| File               | Function       | What to do                                                                 |
|--------------------|----------------|---------------------------------------------------------------------------|
| `model_loader.py`  | `load_model()` | Replace placeholder with code to load your trained weights                |
| `model_loader.py`  | `predict()`    | Replace placeholder with inference code returning bounding-box detections |

**Everything else is handled by the app** — you only need to edit `model_loader.py`.

---

## ⚙️ Configuration

| Setting              | Location           | Default     | Description                |
|----------------------|---------------------|-------------|---------------------------|
| `MODEL_PATH`         | Environment var     | `best.pt`   | Path to model weights     |
| `MAX_CONTENT_LENGTH` | `app.py` line 18    | 500 MB      | Maximum upload file size  |
| `ALLOWED_EXTENSIONS` | `app.py` line 23    | mp4,avi,mov,mkv,webm | Accepted video formats |
| Server port          | `app.py` last line  | 5000        | Flask dev server port     |

---

## 📋 Requirements

- Python 3.8+
- Flask
- OpenCV (`opencv-python`)
- NumPy
- Your ML framework (PyTorch, TensorFlow, Ultralytics, etc.)
