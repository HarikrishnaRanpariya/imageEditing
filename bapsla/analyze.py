"""Image analysis: size, orientation, brightness, palette, sharpness, faces, focal point.

OpenCV is optional; without it faces/sharpness are skipped and the focal point
defaults to the upper-centre (where heads usually are in darshan photos).
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps, ImageStat

try:  # optional
    import cv2  # type: ignore
    import numpy as np  # type: ignore
except Exception:  # pragma: no cover
    cv2 = None
    np = None

_FACE = None
YUNET = Path(__file__).resolve().parent.parent / "assets" / "models" / "face_detection_yunet_2023mar.onnx"


def _yunet_faces(arr) -> list[list[float]] | None:
    """Accurate DNN face detection (OpenCV YuNet). Returns None when unavailable."""
    if cv2 is None or not hasattr(cv2, "FaceDetectorYN") or not YUNET.exists():
        return None
    h, w = arr.shape[:2]
    det = cv2.FaceDetectorYN.create(str(YUNET), "", (w, h), score_threshold=0.75, nms_threshold=0.3, top_k=50)
    _, faces = det.detect(cv2.cvtColor(arr, cv2.COLOR_RGB2BGR))
    if faces is None:
        return []
    return [[round(float(f[0]) / w, 4), round(float(f[1]) / h, 4), round(float(f[2]) / w, 4), round(float(f[3]) / h, 4)]
            for f in faces if f[2] > 0 and f[3] > 0]


def _face_detector():
    global _FACE
    if _FACE is None and cv2 is not None and hasattr(cv2, "CascadeClassifier"):
        _FACE = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    return _FACE


def orientation(w: int, h: int) -> str:
    r = w / h
    if r >= 1.9:
        return "panorama"
    if r >= 1.15:
        return "landscape"
    if r <= 0.87:
        return "portrait"
    return "square"


def analyze(path: Path) -> dict:
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size
        small = im.copy()
        small.thumbnail((256, 256))
        stat = ImageStat.Stat(small.convert("L"))
        brightness = round(stat.mean[0] / 255, 3)
        pal = small.quantize(colors=5, method=Image.Quantize.MEDIANCUT)
        palette_raw = pal.getpalette()[:15]
        counts = sorted(pal.getcolors(), reverse=True)
        palette = []
        for _count, idx in counts[:5]:
            r, g, b = palette_raw[idx * 3: idx * 3 + 3]
            palette.append(f"#{r:02x}{g:02x}{b:02x}")
        result = {
            "width": w, "height": h, "orientation": orientation(w, h),
            "brightness": brightness, "palette": palette,
            "faces": [], "focal": [0.5, 0.38], "sharpness": None,
        }
        if cv2 is not None:
            arr = np.array(im.resize((min(w, 900), int(h * min(w, 900) / w))))
            gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
            result["sharpness"] = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 1)
            gh, gw = gray.shape
            boxes = _yunet_faces(arr)
            if boxes is None:
                detector = _face_detector()
                faces = [] if detector is None else detector.detectMultiScale(
                    gray, scaleFactor=1.1, minNeighbors=6, minSize=(max(24, gw // 30), max(24, gw // 30)))
                boxes = [[round(x / gw, 4), round(y / gh, 4), round(fw / gw, 4), round(fh / gh, 4)]
                         for (x, y, fw, fh) in faces]
            boxes.sort(key=lambda b: b[2] * b[3], reverse=True)
            result["faces"] = boxes[:6]
            if boxes:
                tot = sum(b[2] * b[3] for b in boxes[:3])
                fx = sum((b[0] + b[2] / 2) * b[2] * b[3] for b in boxes[:3]) / tot
                fy = sum((b[1] + b[3] / 2) * b[2] * b[3] for b in boxes[:3]) / tot
                result["focal"] = [round(fx, 3), round(fy, 3)]
        return result
