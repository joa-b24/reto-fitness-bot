"""T-04. Sin red, credenciales, procesos persistentes ni hilos reales."""
import asyncio
import subprocess
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from isolated import ROOT, sandbox, target
from backend.api import create_app
from backend.repositories.google_sheets import get_sheet
import bot


class Contracts(unittest.TestCase):
    def setUp(self):
        self.fx = sandbox()
        self.app = self.fx.keep_alive.app
        self.app.testing = True
        self.client = self.app.test_client()
        self.fx.sheet("Metas").rows.append(target())

    def post(self, value=10):
        return self.client.post("/api/registro", json={
            "user": "demo", "fecha": "2026-11-15",
            "entries": [{"habito": "pasos", "valor": value}]})

    def test_api_inventory(self):
        gets = set(("clear-cache users latest ranking points habits retos-debug retos heatmap "
                    "kpi checkpoints vision plan metas logros logros-usuario fotos historia hard75").split())
        posts = {"check-logros", "fotos", "vision", "registro"}
        for method, expected in (("GET", gets), ("POST", posts)):
            actual = {r.rule[5:] for r in self.app.url_map.iter_rules()
                      if r.rule.startswith("/api/") and method in r.methods}
            self.assertEqual(actual, expected)
        self.assertEqual(self.client.get("/ping").json, {"status": "ok", "message": "pong"})
        self.assertEqual(self.client.post("/api/registro", json={}).status_code, 400)
        self.fx.sheet("Metas").rows.clear()
        self.assertEqual(self.post().status_code, 404)

    def test_latest_scopes_limits_and_write_invalidation(self):
        url = "/api/latest?user=demo&limit=1"
        self.assertEqual(self.client.get(url).json, [])
        self.post()
        self.assertEqual(self.client.get(url).json[0]["Puntos"], 8)
        self.post(4)
        self.fx.sheet("Datos").append_row(["other", "2026-11-15", "Pasos", 11, 1, 8])
        self.assertEqual(self.client.get(url).json[0]["Puntos"], -8)
        rows = self.client.get("/api/latest?user=demo&limit=2").json
        self.assertEqual([row["Valor"] for row in rows], [4, 10])
        self.assertEqual(self.client.get("/api/latest?user=other&limit=1").json[0]["Valor"], 11)
        self.assertEqual(sandbox().keep_alive.app.test_client().get(url).json, [])

    def test_ranking_keys_expiry_and_manual_clear(self):
        weekly = self.fx.sheet("Leaderboard")
        weekly.values = [["User", "Points"], ["A", "10"], ["B", "8"]]
        self.fx.sheet("LeaderboardTotal").values = [["User", "Points"], ["B", "18"]]
        path = "/api/ranking?type=semanal&top=1"
        with patch("backend.api.common.monotonic", return_value=10) as clock:
            self.assertEqual(self.client.get(path).json, [{"usuario": "A", "puntos": 10}])
            self.assertEqual(len(self.client.get("/api/ranking?type=semanal&top=2").json), 2)
            self.assertEqual(self.client.get("/api/ranking?type=total&top=1").json[0]["puntos"], 18)
            weekly.values[1][1] = "25"
            self.assertEqual(self.client.get(path).json[0]["puntos"], 10)
            clock.return_value = 41
            self.assertEqual(self.client.get(path).json[0]["puntos"], 25)
            weekly.values[1][1] = "28"
            self.client.get("/api/clear-cache")
            self.assertEqual(self.client.get(path).json[0]["puntos"], 28)

    def test_combined_bot_write_expires_web_cache(self):
        client = Mock()
        client.open.return_value.worksheet.side_effect = self.fx.sheet
        with patch("backend.repositories.google_sheets.connection", return_value=(client, "test")):
            web = create_app().test_client()
            self.assertEqual(web.get("/api/latest").json, [])
            get_sheet("Datos").append_row(["demo", "2026-11-15", "Pasos", 10, 1, 8])
            self.assertEqual(web.get("/api/latest").json[0]["Puntos"], 8)
            self.assertEqual(web.get("/api/metas?user=demo").json[0]["meta"], 10)
            get_sheet("Metas").update_cell(2, 4, 11)
            self.assertEqual(web.get("/api/metas?user=demo").json[0]["meta"], 11)

    def test_partial_reads_are_not_cached(self):
        provider = Mock(side_effect=[self.fx.sheet("Datos"), RuntimeError("offline"),
                                     self.fx.sheet("Datos"), self.fx.sheet("Fotos")])
        client = create_app(provider).test_client()
        with self.assertLogs("backend.api.challenges", level="WARNING"):
            first = client.get("/api/hard75?user=demo")
        self.assertEqual(first.headers["X-FitQuest-Read"], "partial")
        self.assertNotIn("X-FitQuest-Read", client.get("/api/hard75?user=demo").headers)

    def test_read_error_is_not_cached(self):
        provider = Mock(side_effect=[RuntimeError("offline"), self.fx.sheet("Leaderboard")])
        client = create_app(provider).test_client()
        with self.assertLogs("backend.api.dashboard", level="WARNING"):
            first = client.get("/api/ranking")
        self.assertEqual(first.json, [])
        self.assertEqual(first.headers["X-FitQuest-Read"], "unavailable")
        self.assertNotIn("X-FitQuest-Read", client.get("/api/ranking").headers)
        self.assertEqual(provider.call_count, 2)

    def test_command_and_api_write_equivalent_rows(self):
        response = self.post()
        self.assertEqual(response.json["results"], [
            {"habito": "pasos", "valor": 10.0, "cumplido": True, "puntos": 8}])
        author = SimpleNamespace(name="demo")
        message = SimpleNamespace(author=author, content="pasos: 10", channel=AsyncMock())
        with patch.dict(sys.modules, {"habitos": self.fx.habitos, "retos": self.fx.retos}):
            asyncio.run(bot.handle_message(SimpleNamespace(user=None), message))
        message.channel.send.assert_awaited_once()
        web, discord = self.fx.sheet("Datos").rows
        self.assertEqual(web, discord)


class Startup(unittest.TestCase):
    def test_web_import_needs_no_bot_or_google(self):
        code = """
import sys
import keep_alive
assert keep_alive.app.test_client().get('/ping').status_code == 200
assert not {'discord', 'bot', 'tasks', 'gspread', 'dotenv'}.intersection(sys.modules)
"""
        subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, check=True)

    def test_real_client_offline(self):
        code = """
import sys
import bot
client = bot.create_bot()
assert client.intents.message_content
assert not {'flask', 'keep_alive', 'gspread', 'dotenv'}.intersection(sys.modules)
"""
        subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, check=True)

    def test_bot_only_and_combined(self):
        web, client = Mock(), Mock()
        with patch.dict(sys.modules, {"keep_alive": web}), patch.object(
            bot, "discord_token", return_value="synthetic"
        ), patch.object(bot, "create_bot", return_value=client):
            bot.main(["--bot-only"])
            web.keep_alive.assert_not_called()
            bot.main([])
            web.keep_alive.assert_called_once_with()
            self.assertEqual(client.run.call_count, 2)

    def test_reconnect_starts_each_loop_once(self):
        loops = []

        def loop(**kwargs):
            def decorate(function):
                job = Mock(name=function.__name__)
                job.is_running.side_effect = lambda: job.start.called
                loops.append(job)
                return job
            return decorate

        client = SimpleNamespace(event=lambda fn: setattr(client, fn.__name__, fn))
        discord = Mock()
        discord.Client.return_value = client
        modules = {"discord": discord, "discord.ext": SimpleNamespace(tasks=SimpleNamespace(loop=loop)),
                   "retos": sandbox().retos}
        with patch.dict(sys.modules, modules):
            sys.modules.pop("tasks", None)
            self.assertIs(bot.create_bot(), client)
            asyncio.run(client.on_ready())
            asyncio.run(client.on_ready())
        self.assertEqual(len(loops), 10)
        for job in loops:
            job.start.assert_called_once_with(client)
