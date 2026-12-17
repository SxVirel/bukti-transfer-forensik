import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from receipt import apply_edit, make_receipt, render

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
STYLE = {"M1": ("-", "o", "ELA"), "M2": ("--", "s", "Metadata"),
         "M3": (":", "^", "Tipografi"), "ANY": ("-.", "x", "Gabungan")}
CH = ("C0", "C1", "C2")


def fig_alur(path):
    fig, ax = plt.subplots(figsize=(6.6, 1.05), dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 14)
    ax.axis("off")
    boxes = ["Generator bukti\nsintetis\n(bank fiktif)", "Edit E0-E4,\nsimpan ceroboh/\nhati-hati",
             "Kanal C0/C1/C2\n(simulasi lokal\nkompresi chat)", "M1 ELA\nM2 Metadata\nM3 Tipografi",
             "Kalibrasi\nFPR ≤ 5%;\nTPR, FPR, AUC"]
    for i, text in enumerate(boxes):
        x = 1 + i * 20
        ax.add_patch(FancyBboxPatch((x, 1.5), 16, 11, boxstyle="round,pad=0.3", fc="white", ec="black", lw=0.8))
        ax.text(x + 8, 7, text, ha="center", va="center", fontsize=6.5, linespacing=1.25)
        if i < len(boxes) - 1:
            ax.add_patch(FancyArrowPatch((x + 16.6, 7), (x + 20.4, 7), arrowstyle="-|>", mutation_scale=8, color="black"))
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def fig_contoh(path):
    rec = make_receipt(5)
    variants = [("(a) Asli", render(rec)),
                ("(b) E1 font sama", apply_edit(rec, "E1", 5)[0]),
                ("(c) E2 tempelan", apply_edit(rec, "E2", 5, make_receipt(10005))[0]),
                ("(d) E3 font lain", apply_edit(rec, "E3", 5)[0])]
    fig, axes = plt.subplots(1, 4, figsize=(6.6, 1.4), dpi=200)
    for ax, (title, img) in zip(axes, variants):
        ax.imshow(img.crop((0, 110, 1080, 900)))
        ax.set_title(title, fontsize=7)
        ax.axis("off")
    fig.tight_layout(pad=0.3)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def fig_tpr(metrics, path):
    r = metrics["utama"]
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.3), dpi=200, sharey=True)
    for ax, (edit, title) in zip(axes, (("ALL", "(a) Edit E1-E3 (rancangan)"), ("E4", "(b) Edit presisi E4 (eksplorasi)"))):
        for m, (ls, mk, label) in STYLE.items():
            ax.plot(CH, [100 * r[f"{m}|{c}|{edit}|TPR"] for c in CH], ls=ls, marker=mk, color="black",
                    lw=1, ms=4, label=label)
        ax.plot(CH, [100 * r[f"ANY|{c}|FPR"] for c in CH], color="0.6", lw=0.8, label="FPR gabungan")
        ax.set_title(title, fontsize=8)
        ax.set_ylim(-5, 105)
        ax.grid(axis="y", color="0.85", lw=0.5)
        ax.set_xlabel("Kanal: C0 asli, C1 chat, C2 kirim ulang", fontsize=7)
    axes[0].set_ylabel("Tingkat deteksi (%)")
    axes[1].legend(fontsize=6, loc="upper right", frameon=False)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main(data_dir, out_dir):
    metrics = json.load(open(os.path.join(out_dir, "metrics.json"), encoding="utf-8"))
    fig_alur(os.path.join(out_dir, "fig_alur.png"))
    fig_tpr(metrics, os.path.join(out_dir, "fig_tpr.png"))
    fig_contoh(os.path.join(out_dir, "fig_contoh.png"))
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
