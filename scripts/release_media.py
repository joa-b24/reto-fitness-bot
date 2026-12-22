"""Copia privada sin redirecciones ni nombres de archivo de origen."""
from hashlib import sha256
from http.client import HTTPSConnection
from urllib.parse import urlsplit
from uuid import UUID

from backend.services.photo_files import compress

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
        path = folder / f"{label}_{digest(url)}.webp"
        raw = fetch(url)
        if len(raw)>LIMIT:
            raise ValueError("Imagen demasiado grande")
        data = compress(raw, pixels=24_000_000)
        if not path.exists():
            with path.open("xb") as out:
                out.write(data)
        if path.is_symlink() or path.read_bytes()!=data:
            raise ValueError("Conflicto de archivo")
        manifest[path.relative_to(root)] = sha256(data).digest()
    return manifest


def verify_images(root, manifest):
    actual = {p.relative_to(root):sha256(p.read_bytes()).digest()
              for p in root.glob("*/*.webp") if not p.is_symlink()}
    if actual!=manifest:
        raise ValueError("Restauración de imágenes incompleta")
