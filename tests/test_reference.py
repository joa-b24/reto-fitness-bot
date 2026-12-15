import io
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from isolated import sandbox, target


class Reference(unittest.TestCase):
    def setUp(self):
        self.fx = sandbox()
        self.api = self.fx.keep_alive
        self.api.app.testing = True
        self.client = self.api.app.test_client()
        self.rows = self.fx.sheet("Datos").rows
        self.rules = self.fx.sheet("Metas").rows
        self.rules.append(target())

    def post(self, value):
        response = self.client.post("/api/registro", json={
            "user": "demo", "fecha": "2026-11-15",
            "entries": [{"habito": "pasos", "valor": value}]})
        self.assertEqual(response.status_code, 200)
        return response.json["results"][0]["puntos"]

    def test_limits_and_units_both_channels(self):
        for direction, value, unit, expected in [
            ("+", 10, 0, 8), ("+", 5, 0, 0), ("+", 0, 0, -8),
            ("-", 10, 0, 8), ("-", 15, 0, 0), ("-", 16, 0, -8),
            ("+", 3, 3, -4), ("-", 17, 3, -4), ("+", 4, 7, -8)
        ]:
            with self.subTest(direction=direction, value=value, unit=unit):
                rule = target(direction=direction)
                rule.update(PenaltyUnit=unit, PenaltyPerUnit=2)
                self.rules[:] = [rule]
                self.assertEqual(self.post(value), expected)
                web = self.rows[-1]
                with redirect_stdout(io.StringIO()):
                    self.fx.habitos.registrar_habitos(SimpleNamespace(content=f"pasos: {value}"), "demo")
                self.assertEqual(self.rows[-1], web)
        self.assertEqual(len(self.rows), 18)

    def test_missing_and_measurement(self):
        self.assertEqual(self.client.post("/api/registro", json={}).status_code, 400)
        self.assertEqual(self.rows, [])
        self.fx.habitos.registrar_mediciones(SimpleNamespace(content="peso: 1"), "demo")
        self.assertEqual(self.rows[-1]["Puntos"], "")

    def test_adjustment(self):
        self.rules[0]["Tipo ajuste"] = "racha"
        self.fx.ajustes.subir_meta("demo", "pasos")
        self.assertEqual(self.rules[0]["Meta"], 11)
        self.assertEqual(self.rows[-1]["Puntos"], 10)

    def test_legacy_repeated_post_appends(self):
        self.post(10)
        self.post(10)
        self.assertEqual(sum(r["Puntos"] for r in self.rows), 16)

    def test_publication_limits_and_expiry(self):
        for index, kind in enumerate(["Mini"] + ["Semanal"] * 4):
            self.fx.sheet("Retos").rows.append({"ID": str(index), "Tipo": kind,
                                                "Descripción": "Demo", "Puntos": 7})
        self.fx.retos.publicar_mini_reto()
        self.fx.retos.publicar_reto_semanal()
        history = self.fx.sheet("Historico").rows
        self.assertEqual(len({r["ID reto"] for r in history}), 4)
        self.assertEqual([r["Fecha fin válida"] for r in history],
                         ["2026-11-16 12:00:00"] + ["2026-11-22 12:00:00"] * 3)

    def test_web_streak_saved_once_without_bonus_row(self):
        self.fx.sheet("Logros").rows.append({"ID": "L", "Tipo": "racha",
                                             "Criterio": "pasos", "Valor requerido": 1})
        self.post(10)
        self.api._run_check_logros_bg("demo")
        awards = self.fx.sheet("LogrosUsuario").rows
        self.assertEqual([a["LogroID"] for a in awards], ["L"])
        self.assertEqual(len(self.rows), 1)

    def test_challenges_and_legacy_bingo_replay(self):
        history = self.fx.sheet("Historico").rows
        for kind, code in [("Mini", "mini-reto"), ("Semanal", "reto semanal")]:
            history.append({"Tipo de reto": kind, "Clave bingo": "", "ID reto": "R1", "Puntos asignables": 7,
                            "Fecha fin válida": "2026-11-16 00:00:00"})
            self.fx.retos.validar_reto("demo", code + " completado, R1")
            self.assertEqual(self.rows[-1]["Hábito"], kind + " (R1)")
            history[-1]["Fecha fin válida"] = "2026-11-14 00:00:00"
            self.assertIn("expiró", self.fx.retos.validar_reto("demo", code + " completado, R1"))
        history.append({"Tipo de reto": "Bingo", "Clave bingo": "B1",
                        "Fecha fin válida": "2026-11-14 00:00:00"})
        for _ in range(2):
            self.fx.retos.validar_reto("demo", "bingo B1")
        self.assertEqual([r["Puntos"] for r in self.rows], [7, 7, 20, 20])

    def test_weekly_distinct_dates_and_streak(self):
        for day in [1, 2, 2, 4, 5, 6, 7]:
            self.fx.sheet("Datos").append_row(["demo", f"2026-11-{day:02}", "Agua", 1, 1, 1])
        check = self.fx.retos.evaluar_reto_semanal_criterio
        self.assertFalse(check("RS01", self.rows, []))
        self.assertEqual(self.api._max_racha(self.rows, "agua"), 4)
        self.rows[2]["Fecha"] = "2026-11-03"
        self.assertTrue(check("RS01", self.rows, []))
        self.assertEqual(self.api._max_racha(self.rows, "cualquiera"), 7)

    def test_achievement_once(self):
        self.post(10)
        self.fx.sheet("Logros").rows.append({"Nombre": "A", "Tipo": "puntos", "Valor": 8, "Puntos": 3})
        for _ in range(2):
            self.fx.logros.revisar_logros("demo")
        self.assertEqual([r["Puntos"] for r in self.rows], [8, 3])

    def test_tied_ranking_and_awards_follow_sheet_order(self):
        self.fx.sheet("Leaderboard").values = [["Usuario", "Puntos"], ["Beta", "9"], ["Alfa", "9"]]
        for name in ("Castigos", "Recompensas"):
            self.fx.sheet(name).values = [[], ["1", name, "X"]]
        board = self.fx.leaderboard.get_ranking()
        self.assertLess(board.index("Beta"), board.index("Alfa"))
        with patch.object(self.fx.leaderboard.random, "choice", side_effect=lambda items: items[0]):
            result = self.fx.leaderboard.fin_semana()
        for label in ("Beta", "Alfa", "Castigos", "Recompensas"):
            self.assertIn(label, result)
