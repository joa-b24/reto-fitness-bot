"""Genera SQL para revisión. Nunca abre una conexión ni crea usuarios Auth."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def schema():
    files = [ROOT / "migrations" / name for name in
             ("001_core.sql", "002_planning.sql", "003_competition.sql", "004_access.sql")]
    files.append(ROOT / "release" / "005_runtime.sql")
    return "\n".join(path.read_text(encoding="utf8") for path in files)


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf8")
    print("BEGIN;", schema(), "COMMIT;", sep="\n")
