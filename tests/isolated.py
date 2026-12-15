"""Cargar lógica real con hojas en memoria, sin credenciales ni clientes externos."""
from datetime import datetime
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.api import create_app
from backend.api.challenges import _run_check_logros_bg
from backend.services.achievements import _max_racha


class Sheet:
    def __init__(self, name):
        self.name = name
        self.rows = []
        self.values = []

    def get_all_records(self, **kwargs):
        return [row.copy() for row in self.rows]

    def get_all_values(self):
        return self.values

    def append_row(self, values):
        columns = {
            "Datos": ["Usuario", "Fecha", "Hábito", "Valor", "Cumplido", "Puntos"],
            "LogrosUsuario": ["Usuario", "LogroID", "Fecha"],
            "Historico": ["ID", "Fecha", "Tipo de reto", "ID reto", "Descripción",
                          "Clave bingo", "Fecha fin válida", "Puntos asignables"],
        }[self.name]
        self.rows.append(dict(zip(columns, values, strict=True)))

    def update_cell(self, row, column, value):
        assert self.name == "Metas" and column == 4
        self.rows[row - 2]["Meta"] = value


class Clock(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 11, 15, 12, tzinfo=tz)


class Inline:
    def __init__(self, target, args, daemon):
        self.run = lambda: target(*args)

    def start(self):
        self.run()


def sandbox(frozen=True):
    sheets = {}
    config = ModuleType("config")
    for name in ("Datos", "Leaderboard", "Leaderboard_Total", "Retos",
                 "Historico", "Castigos", "Recompensas"):
        setattr(config, "SHEET_" + name.upper(), name)
        sheets[name] = Sheet(name)

    def get_sheet(name):
        return sheets.setdefault(name, Sheet(name))

    doubles = {"config": config, "sheets": SimpleNamespace(get_sheet=get_sheet),
               "matplotlib": ModuleType("matplotlib"), "matplotlib.pyplot": ModuleType("pyplot")}
    modules = SimpleNamespace(sheet=get_sheet)
    for name in ("habitos", "retos", "ajustes", "leaderboard", "logros"):
        spec = spec_from_file_location(name, ROOT / (name + ".py"))
        module = module_from_spec(spec)
        with patch.dict("sys.modules", doubles):
            spec.loader.exec_module(module)
        if frozen and hasattr(module, "datetime"):
            module.datetime = Clock
        setattr(modules, name, module)
    app = create_app(sheet_provider=get_sheet, worker=Inline)

    def check(user):
        with app.app_context():
            _run_check_logros_bg(user)

    modules.keep_alive = SimpleNamespace(app=app, _max_racha=_max_racha, _run_check_logros_bg=check)
    return modules


def target(user="demo", habit="Pasos", direction="+", limit=10):
    return {"Usuario": user, "Hábito": habit, "Unidad": "", "Tipo": direction,
            "Meta": limit, "Puntos": 8, "Antimeta": 5 if direction == "+" else 15}
