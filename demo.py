import glob
import io
import json
import os
import sys

import numpy as np
from PIL import Image

from methods import FLOORS_M1, FLOORS_M3, fit_profile, m1_features, m2_score, m3_features, profile_score

HERE = os.path.dirname(os.path.abspath(__file__))
CHANNELS = ("C0", "C1")
CHANNEL_NAMES = {"C0": "file asli", "C1": "setelah chat"}
METHODS = ("M1", "M2", "M3")
NAMES = {"M1": "ELA", "M2": "Metadata", "M3": "Tipografi"}
KAL_RIDS = range(0, 100, 2)
DEMO_FILES = (
    ("E0_003", "asli"),
    ("E2_160", "palsu E2 tempelan, ceroboh"),
    ("E4_281", "palsu E4 presisi, hati-hati"),
)


def _path(data_dir: str, stem: str, ch: str) -> str:
    found = glob.glob(os.path.join(data_dir, ch, stem + ".*"))
    if len(found) != 1:
        raise FileNotFoundError(f"{stem} di {ch}: jalankan run_eval.py dulu")
    return found[0]


def _features(data_dir: str, stem: str, ch: str) -> dict:
    with open(_path(data_dir, stem, ch), "rb") as fh:
        blob = fh.read()
    img = Image.open(io.BytesIO(blob)).convert("RGB")
    return {"m1": m1_features(img), "m2": float(m2_score(blob)), "m3": m3_features(img)}


def _score(f: dict, prof: dict) -> dict:
    return {"M1": profile_score(f["m1"], *prof["m1"]), "M2": f["m2"],
            "M3": profile_score(f["m3"], *prof["m3"])}


def calibrate(data_dir: str, cache_path: str) -> dict:
    if os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as fh:
            raw = json.load(fh)
        return {ch: {"m1": tuple(np.array(v) for v in raw[ch]["m1"]),
                     "m3": tuple(np.array(v) for v in raw[ch]["m3"]),
                     "thr": raw[ch]["thr"]} for ch in raw}
    calib = {}
    for ch in CHANNELS:
        feats = [_features(data_dir, f"E0_{rid:03d}", ch) for rid in KAL_RIDS]
        prof = {"m1": fit_profile([f["m1"] for f in feats], FLOORS_M1),
                "m3": fit_profile([f["m3"] for f in feats], FLOORS_M3)}
        scores = [_score(f, prof) for f in feats]
        prof["thr"] = {m: float(np.quantile([s[m] for s in scores], 0.95, method="higher"))
                       for m in METHODS}
        calib[ch] = prof
    with open(cache_path, "w", encoding="utf-8") as fh:
        json.dump({ch: {"m1": [a.tolist() for a in c["m1"]], "m3": [a.tolist() for a in c["m3"]],
                        "thr": c["thr"]} for ch, c in calib.items()}, fh)
    return calib


def score_file(data_dir: str, stem: str, ch: str, calib: dict) -> dict:
    return _score(_features(data_dir, stem, ch), calib[ch])


def verdict(scores: dict, thr: dict) -> list:
    return [m for m in METHODS if scores[m] > thr[m]]


def main(data_dir: str, cache_path: str) -> None:
    cached = os.path.exists(cache_path)
    calib = calibrate(data_dir, cache_path)
    print("DEMO cek bukti transfer palsu (data sintetis, dijalankan lokal)")
    print("Ambang dari 50 bukti asli kalibrasi, salah tuduh <= 5%"
          + (" [cache]" if cached else " [baru dihitung]") + ":")
    for ch in CHANNELS:
        t = calib[ch]["thr"]
        print(f"  {ch} {CHANNEL_NAMES[ch]:<13} ELA > {t['M1']:.2f} | Metadata > {t['M2']:.0f} | "
              f"Tipografi > {t['M3']:.2f}")
    print()
    print(f"{'File':<8} {'Jenis':<28} {'Kanal':<5} {'ELA':>8} {'Meta':>5} {'Tipo':>7}  Vonis")
    print("-" * 84)
    for stem, label in DEMO_FILES:
        for ch in CHANNELS:
            s = score_file(data_dir, stem, ch, calib)
            flags = verdict(s, calib[ch]["thr"])
            cell = {m: ("*" if m in flags else " ") for m in METHODS}
            hasil = "PALSU (" + ", ".join(NAMES[m] for m in flags) + ")" if flags else "tidak ditandai"
            print(f"{stem:<8} {label:<28} {ch:<5} {s['M1']:>7.2f}{cell['M1']} {s['M2']:>4.0f}{cell['M2']} "
                  f"{s['M3']:>6.2f}{cell['M3']}  {hasil}")
        print()
    print("* = skor di atas ambang")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "data"),
         sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "results", "demo_kalibrasi.json"))
