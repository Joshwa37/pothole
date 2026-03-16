from ultralytics import YOLO
import torch
import numpy as np

_model = None
_device = "cpu"


def load_model(model_path: str = "best.pt"):
    global _model, _device

    _device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[model_loader] Loading model on {_device.upper()} from {model_path}")

    _model = YOLO(model_path)
    _model.to(_device)


def predict(frame: np.ndarray) -> list:
    global _model

    if _model is None:
        return []

    results = _model(frame, conf=0.4)

    detections = []

    for r in results:
        if r.boxes is None:
            continue

        for box in r.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            conf = float(box.conf[0])
            cls = int(box.cls[0])
            label = _model.names[cls]

            detections.append({
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
                "confidence": conf,
                "label": label
            })

    return detections
