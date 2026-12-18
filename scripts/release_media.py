"""Copia privada sin redirecciones ni nombres de archivo de origen."""
from hashlib import sha256
from http.client import HTTPSConnection
from io import BytesIO
from urllib.parse import urlsplit
from uuid import UUID

from PIL import Image, ImageOps

from scripts.history_rehearsal import digest, parse_date

LIMIT = 16 * 1024**2


def download(url):
    link = urlsplit(url)
    if (link.scheme != "https" or link.netloc != "res.cloudinary.com" or link.query or link.fragment
            or link.path.split("/")[2:4] != ["image","upload"] or ".." in link.path):
        raise ValueError("Origen de imagen inesperado")
    conn = HTTPSConnection(link.hostname,timeout=15)
    try:
        conn.request("GET", link.path)
        response = conn.getresponse()
        if response.status != 200 or not response.getheader("Content-Type","").startswith("image/"):
            raise ValueError("Archivo inaccesible")
        return response.read(LIMIT+1)
    finally:
        conn.close()


def prepare_images(root, history, tabs, accounts, fetch=download):
    sources = [(who, parse_date(day).isoformat(), url)
               for who,day,_,url,_,_ in history["Fotos"]]
    sources += [(r["Usuario"], "vision", r["URL"]) for r in tabs.get("Visión",[]) if r["URL"]]
    manifest = {}
    for who,label,url in sources:
        folder = root / str(UUID(str(accounts[who])))
        folder.mkdir(mode=0o700,parents=True,exist_ok=True)
        if folder.is_symlink() or folder.resolve().parent != root.resolve():
            raise ValueError("Ruta no privada")
        path = folder / f"{label}_{digest(url)}.jpg"
        raw = fetch(url)
        if len(raw)>LIMIT:
            raise ValueError("Imagen demasiado grande")
        with Image.open(BytesIO(raw), formats=["JPEG","PNG","WEBP"]) as image:
            if image.width*image.height>24000000 or getattr(image,"is_animated",False):
                raise ValueError("Formato no admitido")
            clean = ImageOps.exif_transpose(image).convert("RGB")
            clean.info.clear()
            output = BytesIO()
            clean.save(output,"JPEG",quality=95)
        data = output.getvalue()
        if not path.exists():
            with path.open("xb") as out:
                out.write(data)
        if path.is_symlink() or path.read_bytes()!=data:
            raise ValueError("Conflicto de archivo")
        manifest[path.relative_to(root)] = sha256(data).digest()
    return manifest


def verify_images(root, manifest):
    actual = {p.relative_to(root):sha256(p.read_bytes()).digest()
              for p in root.glob("*/*.jpg") if not p.is_symlink()}
    if actual!=manifest:
        raise ValueError("Restauración de imágenes incompleta")
