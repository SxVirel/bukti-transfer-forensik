import csv
import io
import json
import os
import sys

import numpy as np
from PIL import Image
from sklearn.metrics import roc_auc_score

from channels import attacker_save, channel_c1, channel_c2, genuine_save
from methods import (FLOORS_M1, FLOORS_M3, fit_profile, m1_features, m2_score, m3_features,
                     profile_score)
from receipt import apply_edit, make_receipt, render

N_GENUINE, N_PER_EDIT = 100, 60
EDITS = ("E1", "E2", "E3")
EXPLORE = ("E4",)
CHANNELS = ("C0", "C1", "C2")
METHODS = ("M1", "M2", "M3")
NAMES = {"M1": "ELA", "M2": "Metadata", "M3": "Tipografi", "ANY": "Gabungan"}


def plan_items() -> list:
    items, rid = [], 0
    for i in range(N_GENUINE):
        items.append({"rid": rid, "edit": "E0", "careless": "", "split": "kal" if i % 2 == 0 else "uji"})
        rid += 1
    for edit in EDITS + EXPLORE:
        for i in range(N_PER_EDIT):
            items.append({"rid": rid, "edit": edit, "careless": int(i % 2 == 0), "split": "uji"})
            rid += 1
    return items


def build_files(items: list, data_dir: str) -> None:
    for it in items:
        rec = make_receipt(it["rid"])
        if it["edit"] == "E0":
            c0 = genuine_save(render(rec))
        else:
            src = make_receipt(10_000 + it["rid"]) if it["edit"] == "E2" else None
            img, _meta = apply_edit(rec, it["edit"], seed=it["rid"], source_rec=src)
            c0 = attacker_save(img, careless=bool(it["careless"]))
        files = {"C0": c0}
        files["C1"] = channel_c1(c0)
        files["C2"] = channel_c2(files["C1"])
        for ch, blob in files.items():
            ext = "png" if blob[:4] == b"\x89PNG" else "jpg"
            os.makedirs(os.path.join(data_dir, ch), exist_ok=True)
            path = os.path.join(data_dir, ch, f"{it['edit']}_{it['rid']:03d}.{ext}")
            with open(path, "wb") as fh:
                fh.write(blob)
            it[f"path_{ch}"] = path


def extract(items: list) -> dict:
    feats = {}
    for it in items:
        for ch in CHANNELS:
            with open(it[f"path_{ch}"], "rb") as fh:
                blob = fh.read()
            img = Image.open(io.BytesIO(blob)).convert("RGB")
            feats[(it["rid"], ch)] = {"m1": m1_features(img), "m3": m3_features(img), "m2": m2_score(blob)}
    return feats


def score_all(items, feats, prof_channel_of) -> dict:
    kal = [it for it in items if it["edit"] == "E0" and it["split"] == "kal"]
    profiles = {}
    for ch in CHANNELS:
        src = prof_channel_of(ch)
        profiles[ch] = {
            "m1": fit_profile([feats[(it["rid"], src)]["m1"] for it in kal], FLOORS_M1),
            "m3": fit_profile([feats[(it["rid"], src)]["m3"] for it in kal], FLOORS_M3),
        }
    scores = {}
    for it in items:
        for ch in CHANNELS:
            f = feats[(it["rid"], ch)]
            scores[(it["rid"], ch)] = {
                "M1": profile_score(f["m1"], *profiles[ch]["m1"]),
                "M2": float(f["m2"]),
                "M3": profile_score(f["m3"], *profiles[ch]["m3"]),
            }
    return scores


def thresholds(items, scores, thr_channel_of) -> dict:
    kal = [it for it in items if it["edit"] == "E0" and it["split"] == "kal"]
    out = {}
    for ch in CHANNELS:
        src = thr_channel_of(ch)
        out[ch] = {m: float(np.quantile([scores[(it["rid"], src)][m] for it in kal], 0.95,
                                        method="higher")) for m in METHODS}
    return out


def metrics(items, scores, thr) -> dict:
    genuine = [it for it in items if it["edit"] == "E0" and it["split"] == "uji"]
    res = {}
    for ch in CHANNELS:
        def flag(it, m):
            s = scores[(it["rid"], ch)]
            if m == "ANY":
                return any(s[k] > thr[ch][k] for k in METHODS)
            return s[m] > thr[ch][m]
        for m in METHODS + ("ANY",):
            fpr = float(np.mean([flag(it, m) for it in genuine]))
            res[f"{m}|{ch}|FPR"] = fpr
            for edit in EDITS + EXPLORE + ("ALL",):
                fakes = [it for it in items if (it["edit"] == edit or (edit == "ALL" and it["edit"] in EDITS))]
                res[f"{m}|{ch}|{edit}|TPR"] = float(np.mean([flag(it, m) for it in fakes]))
                if m != "ANY":
                    y = [0] * len(genuine) + [1] * len(fakes)
                    s = [scores[(it["rid"], ch)][m] for it in genuine + fakes]
                    res[f"{m}|{ch}|{edit}|AUC"] = float(roc_auc_score(y, s))
            for label, val in (("ceroboh", 1), ("hati", 0)):
                for edit in EDITS + EXPLORE + ("ALL",):
                    sub = [it for it in items if it["careless"] == val and
                           (it["edit"] == edit or (edit == "ALL" and it["edit"] in EDITS))]
                    res[f"{m}|{ch}|{edit}|{label}|TPR"] = float(np.mean([flag(it, m) for it in sub]))
                res[f"{m}|{ch}|{label}|TPR"] = res[f"{m}|{ch}|ALL|{label}|TPR"]
    return res


def hypotheses(r: dict) -> dict:
    h1_drop = r["M1|C0|E2|TPR"] - r["M1|C1|E2|TPR"]
    h2_auc = [r["M2|C1|ALL|AUC"], r["M2|C2|ALL|AUC"]]
    h3_drops = [r["M3|C0|E3|TPR"] - r[f"M3|{c}|E3|TPR"] for c in ("C1", "C2")]
    h3_best = all(r[f"M3|{c}|E3|TPR"] >= max(r[f"M1|{c}|E3|TPR"], r[f"M2|{c}|E3|TPR"]) for c in ("C1", "C2"))
    h3_e1_weak = all(r[f"M3|{c}|E1|TPR"] < 0.50 for c in CHANNELS)
    return {
        "H1": {"turun_pp": round(100 * h1_drop, 1), "didukung": h1_drop >= 0.50},
        "H2": {"auc_C1_C2": [round(a, 3) for a in h2_auc], "didukung": all(abs(a - 0.5) < 0.10 for a in h2_auc)},
        "H3a_tahan_kompresi_E3": {"turun_pp_C1_C2": [round(100 * d, 1) for d in h3_drops],
                                  "m3_terbaik_di_E3": h3_best,
                                  "didukung": all(d < 0.20 for d in h3_drops) and h3_best},
        "H3b_lemah_di_E1": {"tpr_M3_E1": [round(100 * r[f"M3|{c}|E1|TPR"], 1) for c in CHANNELS],
                            "didukung": h3_e1_weak},
        "Eksplorasi_E4_presisi": {f"{m}|{c}": round(100 * r[f"{m}|{c}|E4|TPR"], 1)
                                  for m in METHODS + ("ANY",) for c in CHANNELS},
    }


def pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def write_markdown(path, r_main, r_naive, hyp, thr_main) -> None:
    lines = ["# Hasil eksperimen bukti transfer palsu", "",
             f"Data: {N_GENUINE} asli (50 kalibrasi, 50 uji), {N_PER_EDIT} palsu per jenis edit, kanal C0/C1/C2.",
             "Ambang utama dikalibrasi per kanal pada bukti asli set kalibrasi (FPR <= 5%).", "",
             "## TPR (tingkat deteksi) per metode, edit, kanal - kalibrasi per kanal", "",
             "| Metode | Kanal | E1 font sama | E2 tempelan | E3 font lain | Semua E1-E3 | E4 presisi (eksplorasi) | FPR asli |",
             "|---|---|---|---|---|---|---|---|"]
    for m in METHODS + ("ANY",):
        for ch in CHANNELS:
            lines.append(f"| {NAMES[m]} | {ch} | " + " | ".join(pct(r_main[f'{m}|{ch}|{e}|TPR']) for e in EDITS + ("ALL",) + EXPLORE)
                         + f" | {pct(r_main[f'{m}|{ch}|FPR'])} |")
    lines += ["", "## AUC per metode, edit, kanal", "",
              "| Metode | Kanal | E1 | E2 | E3 | Semua E1-E3 | E4 |", "|---|---|---|---|---|---|---|"]
    for m in METHODS:
        for ch in CHANNELS:
            lines.append(f"| {NAMES[m]} | {ch} | " + " | ".join(f"{r_main[f'{m}|{ch}|{e}|AUC']:.2f}" for e in EDITS + ("ALL",) + EXPLORE) + " |")
    lines += ["", "## Metadata menurut tipe penyerang (TPR)", "",
              "| Kanal | Ceroboh (JPEG q90 + tag editor) | Hati-hati (PNG tanpa metadata) |", "|---|---|---|"]
    for ch in CHANNELS:
        lines.append(f"| {ch} | {pct(r_main[f'M2|{ch}|ceroboh|TPR'])} | {pct(r_main[f'M2|{ch}|hati|TPR'])} |")
    lines += ["", "## ELA dan Tipografi menurut tipe penyerang (TPR, per edit)", "",
              "| Metode | Kanal | Tipe | E1 | E2 | E3 | E4 (eksplorasi) |", "|---|---|---|---|---|---|---|"]
    for m in ("M1", "M3"):
        for ch in CHANNELS:
            for label, name in (("ceroboh", "ceroboh"), ("hati", "hati-hati")):
                lines.append(f"| {NAMES[m]} | {ch} | {name} | " + " | ".join(
                    pct(r_main[f'{m}|{ch}|{e}|{label}|TPR']) for e in EDITS + EXPLORE) + " |")
    lines += ["", "## Kalibrasi naif (profil dan ambang dari C0 dipakai di C1/C2)", "",
              "| Metode | Kanal | TPR semua palsu | FPR asli |", "|---|---|---|---|"]
    for m in METHODS:
        for ch in CHANNELS:
            lines.append(f"| {NAMES[m]} | {ch} | {pct(r_naive[f'{m}|{ch}|ALL|TPR'])} | {pct(r_naive[f'{m}|{ch}|FPR'])} |")
    lines += ["", "## Hipotesis", "", "```", json.dumps(hyp, indent=2), "```", "",
              "## Ambang utama", "", "```", json.dumps(thr_main, indent=2), "```"]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main(data_dir: str, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    items = plan_items()
    build_files(items, data_dir)
    feats = extract(items)
    same = lambda ch: ch
    from_c0 = lambda ch: "C0"
    s_main = score_all(items, feats, same)
    thr_main = thresholds(items, s_main, same)
    r_main = metrics(items, s_main, thr_main)
    s_naive = score_all(items, feats, from_c0)
    thr_naive = thresholds(items, s_naive, from_c0)
    r_naive = metrics(items, s_naive, thr_naive)
    hyp = hypotheses(r_main)
    with open(os.path.join(out_dir, "scores.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["rid", "edit", "ceroboh", "split", "kanal", "M1", "M2", "M3"])
        for it in items:
            for ch in CHANNELS:
                s = s_main[(it["rid"], ch)]
                w.writerow([it["rid"], it["edit"], it["careless"], it["split"], ch,
                            f"{s['M1']:.4f}", f"{s['M2']:.0f}", f"{s['M3']:.4f}"])
    with open(os.path.join(out_dir, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump({"utama": r_main, "naif": r_naive, "hipotesis": hyp, "ambang_utama": thr_main}, fh, indent=2)
    write_markdown(os.path.join(out_dir, "metrics.md"), r_main, r_naive, hyp, thr_main)
    print(json.dumps(hyp, indent=2))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
