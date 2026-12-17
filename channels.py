import io

from PIL import Image

EDITOR_SOFTWARE = "Editor Foto 1.0"
CHAT_LONG_SIDE = 1600
CHAT_QUALITY = 75
SCREEN_WIDTH = 1080


def _to_bytes(img: Image.Image, fmt: str, **kwargs) -> bytes:
    buf = io.BytesIO()
    img.save(buf, fmt, **kwargs)
    return buf.getvalue()


def jpeg_roundtrip(img: Image.Image, quality: int) -> Image.Image:
    data = _to_bytes(img.convert("RGB"), "JPEG", quality=quality)
    return Image.open(io.BytesIO(data)).convert("RGB")


def genuine_save(img: Image.Image) -> bytes:
    return _to_bytes(img.convert("RGB"), "PNG")


def attacker_save(img: Image.Image, careless: bool) -> bytes:
    if careless:
        exif = Image.Exif()
        exif[0x0131] = EDITOR_SOFTWARE
        return _to_bytes(img.convert("RGB"), "JPEG", quality=90, exif=exif.tobytes())
    return _to_bytes(img.convert("RGB"), "PNG")


def channel_c1(data: bytes) -> bytes:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    w, h = img.size
    scale = CHAT_LONG_SIDE / max(w, h)
    if scale < 1:
        img = img.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
    return _to_bytes(img, "JPEG", quality=CHAT_QUALITY)


def channel_c2(received: bytes) -> bytes:
    img = Image.open(io.BytesIO(received)).convert("RGB")
    w, h = img.size
    scale = SCREEN_WIDTH / w
    shot = img.resize((SCREEN_WIDTH, round(h * scale)), Image.LANCZOS)
    return channel_c1(_to_bytes(shot, "PNG"))
