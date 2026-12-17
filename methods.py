import io
import math

import cv2
import numpy as np
from PIL import Image

from receipt import EDIT_ZONES, EDITED, FIELDS, H, REF_ZONES, REFS, W

STD_LUMA = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55,
            14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62,
            18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92,
            49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99]
EDITOR_QUALITY_MIN = 88
ELA_QUALITY = 90
INK_THRESHOLD = 140
EDGE_THRESHOLD = 200

FLOORS_M1 = np.full(len(EDITED), 0.05)
FLOORS_M3 = np.tile([0.5, 0.5, 0.5, 0.01, 0.1], len(EDITED))
M3_FEATURES = ("tinggi", "baseline", "jangkar", "rasio", "goresan")


def _ijg_table(q: int) -> list:
    scale = 5000 // q if q < 50 else 200 - 2 * q
    return [min(255, max(1, (v * scale + 50) // 100)) for v in STD_LUMA]


def estimate_jpeg_quality(img: Image.Image) -> int | None:
    tables = getattr(img, "quantization", None)
    if not tables:
        return None
    actual = sorted(tables[0] if 0 in tables else next(iter(tables.values())))
    return min(range(1, 101),
               key=lambda q: sum(abs(a - b) for a, b in zip(sorted(_ijg_table(q)), actual)))


def m2_score(data: bytes) -> int:
    img = Image.open(io.BytesIO(data))
    score = 0
    if img.getexif().get(0x0131) or img.info.get("Software") or img.info.get("software"):
        score += 1
    if img.format == "JPEG":
        q = estimate_jpeg_quality(img)
        if q is not None and q >= EDITOR_QUALITY_MIN:
            score += 1
    return score


def scaled_box(box: tuple, img: Image.Image) -> tuple:
    sx, sy = img.width / W, img.height / H
    return (round(box[0] * sx), round(box[1] * sy), round(box[2] * sx), round(box[3] * sy))


def ela_map(img: Image.Image, quality: int = ELA_QUALITY) -> np.ndarray:
    rgb = img.convert("RGB")
    buf = io.BytesIO()
    rgb.save(buf, "JPEG", quality=quality)
    rec = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
    diff = np.abs(np.asarray(rgb, np.int16) - np.asarray(rec, np.int16))
    return diff.max(axis=2).astype(np.float64)


def _edge_mask(gray: np.ndarray) -> np.ndarray:
    mask = (gray < EDGE_THRESHOLD).astype(np.uint8)
    return cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=2).astype(bool)


def ela_text_mean(img: Image.Image, box: tuple, ela: np.ndarray | None = None) -> float:
    e = ela_map(img) if ela is None else ela
    x0, y0, x1, y1 = scaled_box(box, img)
    gray = np.asarray(img.convert("L"), np.float64)[y0:y1, x0:x1]
    mask = _edge_mask(gray)
    zone = e[y0:y1, x0:x1]
    return float(zone[mask].mean()) + 1e-6 if mask.any() else 1e-6


def m1_features(img: Image.Image) -> np.ndarray:
    e = ela_map(img)
    ref = np.mean([ela_text_mean(img, REF_ZONES[k], e) for k in REFS])
    return np.array([math.log(ela_text_mean(img, EDIT_ZONES[k], e) / ref) for k in EDITED])


def m3_features(img: Image.Image) -> np.ndarray:
    gray = np.asarray(img.convert("L"), np.float64)
    s = img.height / H
    feats = []
    for key in EDITED:
        anchor, ax_t, base_t = FIELDS[key][0], FIELDS[key][1], FIELDS[key][2]
        x0, y0, x1, y1 = scaled_box(EDIT_ZONES[key], img)
        ink = (gray[y0:y1, x0:x1] < INK_THRESHOLD).astype(np.uint8)
        n, _lab, stats, _c = cv2.connectedComponentsWithStats(ink, connectivity=8)
        comps = [stats[i] for i in range(1, n) if stats[i][cv2.CC_STAT_AREA] >= 6]
        if not comps:
            feats += [0.0] * len(M3_FEATURES)
            continue
        hmax = max(c[3] for c in comps)
        tall = [c for c in comps if c[3] >= 0.6 * hmax]
        tops = np.median([c[1] for c in tall])
        bottoms = np.median([c[1] + c[3] for c in tall])
        left = min(c[0] for c in comps)
        right = max(c[0] + c[2] for c in comps)
        ax = x0 + ((left + right) / 2 if anchor == "ms" else right)
        dt = cv2.distanceTransform(ink, cv2.DIST_L2, 3)
        ridge = (dt > 0) & (dt >= cv2.dilate(dt, np.ones((3, 3), np.uint8)))
        feats += [
            (bottoms - tops) / s,
            (y0 + bottoms) / s - base_t,
            ax / s - ax_t,
            float(np.median([c[2] / c[3] for c in tall])),
            2 * float(np.median(dt[ridge])) / s if ridge.any() else 0.0,
        ]
    return np.array(feats, float)


def fit_profile(rows, floors: np.ndarray):
    x = np.asarray(rows, float)
    mu = x.mean(axis=0)
    sd = x.std(axis=0, ddof=1) if len(x) > 1 else np.zeros(x.shape[1])
    return mu, np.maximum(sd, floors)


def profile_score(features, mu: np.ndarray, sd: np.ndarray) -> float:
    return float(np.max(np.abs((np.asarray(features, float) - mu) / sd)))
