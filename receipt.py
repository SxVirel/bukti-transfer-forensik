import os
import random

from PIL import Image, ImageDraw, ImageFont

from channels import jpeg_roundtrip

W, H = 1080, 2340
SEED = 20261216
FONT_DIR = os.environ.get("FONT_DIR", "C:/Windows/Fonts/")
FAMILIES = {
    "segoe": ("segoeui.ttf", "segoeuib.ttf"),
    "arial": ("arial.ttf", "arialbd.ttf"),
    "opensans": ("OpenSans-Regular.ttf", "OpenSans-Bold.ttf"),
}
WHITE = (255, 255, 255)
CARD = (243, 245, 247)
HEADER = (11, 85, 99)
INK = (28, 28, 30)
GREY = (110, 114, 120)
GREEN = (22, 163, 74)

FIRST = ["Siti", "Agus", "Dewi", "Rizky", "Putri", "Bayu", "Nadia", "Fajar",
         "Intan", "Yoga", "Rina", "Dimas", "Ayu", "Hendra", "Lestari", "Arif"]
LAST = ["Rahmawati", "Pratama", "Kusuma", "Saputra", "Wulandari", "Hidayat",
        "Permata", "Nugroho", "Maharani", "Setiawan", "Anggraini", "Wijaya"]
BANKS = ["Bank Dummy Nusantara", "Bank Contoh Sejahtera", "Bank Fiktif Mandala"]
BERITA = ["bayar pesanan", "DP barang", "pelunasan", "ongkir", "-"]

ROW_LABELS = [("penerima", "Penerima"), ("bank", "Bank Tujuan"), ("rekening", "No. Rekening"),
              ("nominal_baris", "Nominal"), ("biaya", "Biaya Admin"), ("total", "Total"),
              ("referensi", "No. Referensi"), ("berita", "Berita")]
ROW_Y0, ROW_STEP = 1050, 110
LABEL_X, VALUE_X = 110, 970

FIELDS = {
    "nominal_besar": ("ms", 540, 790, 96, True, INK),
    "waktu": ("ms", 540, 870, 36, False, GREY),
}
for _i, (_key, _label) in enumerate(ROW_LABELS):
    FIELDS[_key] = ("rs", VALUE_X, ROW_Y0 + _i * ROW_STEP,
                    44 if _key == "total" else 40, _key == "total", INK)

EDITED = ("nominal_besar", "nominal_baris", "total")
REFS = ("penerima", "rekening", "referensi", "waktu")


def _zone(key: str) -> tuple:
    anchor, _x, base, size, _bold, _color = FIELDS[key]
    top, bottom = base - int(size * 1.15), base + int(size * 0.35)
    return (60, top, W - 60, bottom) if anchor == "ms" else (520, top, 1000, bottom)


ZONES = {k: _zone(k) for k in FIELDS}
EDIT_ZONES = {k: ZONES[k] for k in EDITED}
REF_ZONES = {k: ZONES[k] for k in REFS}

_fonts = {}


def font(family: str, size: int, bold: bool) -> ImageFont.FreeTypeFont:
    key = (family, size, bold)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONT_DIR + FAMILIES[family][1 if bold else 0], size)
    return _fonts[key]


def rupiah(n: int) -> str:
    return "Rp" + f"{n:,}".replace(",", ".")


def draw_nominal(rnd: random.Random) -> int:
    return rnd.randrange(20, 4000) * 500


def make_receipt(rid: int) -> dict:
    rnd = random.Random(SEED + rid)
    bank = rnd.choice(BANKS)
    day, hh, mm, ss = rnd.randint(1, 15), rnd.randint(7, 22), rnd.randint(0, 59), rnd.randint(0, 59)
    rek = "88" + "".join(str(rnd.randint(0, 9)) for _ in range(10))
    return {
        "id": rid,
        "nominal": draw_nominal(rnd),
        "biaya": 0 if bank == BANKS[0] else rnd.choice([2500, 6500]),
        "penerima": f"{rnd.choice(FIRST)} {rnd.choice(LAST)}".upper(),
        "bank": bank,
        "rekening": f"{rek[0:4]} {rek[4:8]} {rek[8:12]}",
        "waktu": f"{day:02d} Des 2026, {hh:02d}:{mm:02d}:{ss:02d} WIB",
        "referensi": f"BDN2612{day:02d}" + "".join(str(rnd.randint(0, 9)) for _ in range(10)),
        "berita": rnd.choice(BERITA),
    }


def field_texts(rec: dict) -> dict:
    return {
        "nominal_besar": rupiah(rec["nominal"]),
        "waktu": rec["waktu"],
        "penerima": rec["penerima"],
        "bank": rec["bank"],
        "rekening": rec["rekening"],
        "nominal_baris": rupiah(rec["nominal"]),
        "biaya": rupiah(rec["biaya"]),
        "total": rupiah(rec["nominal"] + rec["biaya"]),
        "referensi": rec["referensi"],
        "berita": rec["berita"],
    }


def _draw_field(d, key, text, family="segoe", dx=0, dy=0, size_mul=1.0):
    anchor, x, base, size, bold, color = FIELDS[key]
    d.text((x + dx, base + dy), text, font=font(family, round(size * size_mul), bold),
           fill=color, anchor=anchor)


def _text_box(d, key, text):
    anchor, x, base, size, bold, _color = FIELDS[key]
    return d.textbbox((x, base), text, font=font("segoe", size, bold), anchor=anchor)


def render(rec: dict) -> Image.Image:
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 230), fill=HEADER)
    d.text((60, 52), "14:32", font=font("segoe", 30, True), fill=WHITE, anchor="ls")
    d.rectangle((960, 28, 1010, 52), outline=WHITE, width=3)
    d.rectangle((964, 32, 995, 48), fill=WHITE)
    d.text((60, 170), "Bank Dummy Nusantara", font=font("segoe", 46, True), fill=WHITE, anchor="ls")
    d.text((1020, 170), "DATA SINTETIS", font=font("segoe", 26, False), fill=WHITE, anchor="rs")
    d.ellipse((460, 380, 620, 540), fill=GREEN)
    d.line([(500, 462), (530, 495), (585, 428)], fill=WHITE, width=14, joint="curve")
    d.text((540, 650), "Transfer Berhasil", font=font("segoe", 52, True), fill=INK, anchor="ms")
    d.rounded_rectangle((70, 960, 1010, 1900), radius=28, fill=CARD)
    for i, (_key, label) in enumerate(ROW_LABELS):
        d.text((LABEL_X, ROW_Y0 + i * ROW_STEP), label, font=font("segoe", 36, False),
               fill=GREY, anchor="ls")
    for key, text in field_texts(rec).items():
        _draw_field(d, key, text)
    d.rounded_rectangle((70, 1990, 1010, 2110), radius=60, outline=HEADER, width=4)
    d.text((540, 2068), "Bagikan Bukti", font=font("segoe", 38, True), fill=HEADER, anchor="ms")
    d.text((540, 2230), "DATA SINTETIS - dibuat untuk riset, bukan bukti transaksi",
           font=font("segoe", 26, False), fill=GREY, anchor="ms")
    return img


def _clip_inside(box, zone, margin=2):
    return (max(box[0], zone[0] + margin), max(box[1], zone[1] + margin),
            min(box[2], zone[2] - margin), min(box[3], zone[3] - margin))


def _jitter(rnd):
    return rnd.randint(-2, 2), rnd.randint(-2, 2), 1 + rnd.uniform(-0.02, 0.02)


def apply_edit(rec: dict, edit: str, seed: int, source_rec: dict | None = None):
    rnd = random.Random(seed * 7919 + 17)
    img = render(rec)
    if edit == "E0":
        return img, {"new_nominal": rec["nominal"]}
    d = ImageDraw.Draw(img)
    old = field_texts(rec)
    if edit in ("E1", "E3", "E4"):
        new_nominal = draw_nominal(rnd)
        while new_nominal == rec["nominal"]:
            new_nominal = draw_nominal(rnd)
        family = "segoe" if edit in ("E1", "E4") else rnd.choice(["arial", "opensans"])
        new = {"nominal_besar": rupiah(new_nominal), "nominal_baris": rupiah(new_nominal),
               "total": rupiah(new_nominal + rec["biaya"])}
        jitters = {}
        for key in EDITED:
            bg = WHITE if FIELDS[key][0] == "ms" else CARD
            x0, y0, x1, y1 = _text_box(d, key, old[key])
            d.rectangle(_clip_inside((x0 - 4, y0 - 4, x1 + 4, y1 + 4), EDIT_ZONES[key]), fill=bg)
            dx, dy, mul = (0, 0, 1.0) if edit == "E4" else _jitter(rnd)
            jitters[key] = (dx, dy, round(mul, 4))
            _draw_field(d, key, new[key], family=family, dx=dx, dy=dy, size_mul=mul)
        return img, {"new_nominal": new_nominal, "family": family, "jitter": jitters}
    if edit == "E2":
        src_img = jpeg_roundtrip(render(source_rec), 75)
        src = field_texts(source_rec)
        shifts = {}
        for key in EDITED:
            a = _text_box(d, key, old[key])
            b = _text_box(d, key, src[key])
            box = (min(a[0], b[0]) - 6, min(a[1], b[1]) - 6, max(a[2], b[2]) + 6, max(a[3], b[3]) + 6)
            box = _clip_inside(box, EDIT_ZONES[key], margin=3)
            dx, dy = rnd.randint(-2, 2), rnd.randint(-2, 2)
            img.paste(src_img.crop(box), (box[0] + dx, box[1] + dy))
            shifts[key] = (dx, dy)
        return img, {"new_nominal": source_rec["nominal"], "source_id": source_rec["id"],
                     "family": "segoe", "shift": shifts}
    raise ValueError(f"edit tidak dikenal: {edit}")
