"""Procesamiento común a la carga de imágenes y al ensayo histórico."""
from io import BytesIO
from PIL import Image, ImageOps


class Oversized(ValueError):
    pass


def compress(raw, pixels=16_000_000):
    with Image.open(BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as source:
        if source.width * source.height > pixels or getattr(source, "is_animated", False):
            raise Oversized("Imagen demasiado grande o animada")
        source.thumbnail((1280, 1280))
        clean = ImageOps.exif_transpose(source).convert("RGB")
        clean.info.clear()
    for edge, quality in ((1280, 86), (1280, 76), (1080, 72), (900, 70), (720, 68), (512, 64)):
        clean.thumbnail((edge, edge))
        buf = BytesIO()
        clean.save(buf, "WEBP", quality=quality)
        if buf.tell() <= 200_000:
            return buf.getvalue()
    raise Oversized("No se pudo reducir la imagen")


def warning(used, capacity):
    if capacity <= 0 or used < 0:
        raise ValueError("Capacidad inválida")
    return used * 10 >= capacity * 9
