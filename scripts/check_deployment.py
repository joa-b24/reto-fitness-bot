"""11E. Comprobación local, sin conexiones, sin emitir configuración."""
import argparse
import os
from pathlib import Path
import re
from tempfile import TemporaryFile

ROOT = Path(__file__).resolve().parents[1]


def assets(root):
    html = (root/"index.html").read_text(encoding="utf8")
    files = re.findall(r'(?:src|href)="/assets/([a-zA-Z0-9_.-]+)"', html)
    if 'data-lab="production"' not in html or not any(f.endswith(".js") for f in files):
        raise ValueError("Entrada no válida")
    if any(not (root/"assets"/name).is_file() for name in files):
        raise ValueError("Recursos incompletos")
    for path in root.rglob("*"):
        if path.is_symlink() or path.suffix in (".map",".env",".json",".sql",".pem"):
            raise ValueError("Revisar el contenido de la compilación")
        if path.suffix in (".js",".html"):
            text = path.read_text(encoding="utf8")
            if any(word in text for word in ("Laboratorio local","fitquest-dev","Cuenta de prueba",
                    "Solo imágenes ficticias","demo1@","sb_secret_","postgresql://","BEGIN PRIVATE KEY")):
                raise ValueError("Contenido no publicable")


def smoke(app, origin):
    """Sondeo WSGI de solo lectura antes de abrir el acceso."""
    client = app.test_client()
    for path,expected in (("/healthz",200),("/",200),("/api/profile",401),
                          ("/api/auth/session",401),("/api/fotos",401)):
        response = client.get(path,base_url=origin)
        if (response.status_code!=expected or not response.cache_control.no_store
                or response.headers.get("Referrer-Policy")!="no-referrer"):
            raise ValueError("Respuesta inesperada")
        if path=="/healthz" and response.json!={"ok":True}:
            raise ValueError("Respuesta de salud inesperada")
    if client.get("/",base_url="http://invalid.example").status_code!=403:
        raise ValueError("Fallo de control del origen")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config",action="store_true")
    parser.add_argument("--smoke",action="store_true",help="Conecta al destino configurado en modo de comprobación")
    args = parser.parse_args()
    try:
        assets(ROOT/"static"/"release")
        print("Cliente y recursos comprobados")
        if args.config or args.smoke:
            from backend.release import configuration
            _,_,photos,_,_ = configuration(os.environ)
            if isinstance(photos, Path):
                with TemporaryFile(dir=photos) as probe:
                    probe.write(b"ok")
                    probe.flush()
            print("Configuración local comprobada sin conectar servicios")
        if args.smoke:
            from backend.release import create
            smoke(create(),os.environ["FQ_ORIGIN"])
            print("Servicio privado comprobado sin abrir puertos")
    except Exception as exc:
        raise SystemExit("Revisar preparación: "+type(exc).__name__) from None


if __name__ == "__main__":
    main()
