"""T-14. Reloj, canales y servicios simulados para el inventario del bot 1.0."""
import asyncio
from datetime import datetime, timedelta
import importlib
import sys
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import AsyncMock, Mock, patch

import bot


def doubles():
    services = {name: Mock() for name in (
        "sheets", "estadisticas", "retos", "leaderboard", "logros", "habitos", "ajustes")}
    services["habitos"].registrar_habitos.return_value = ["registro"]
    services["habitos"].registrar_mediciones.return_value = ["medición"]
    services["ajustes"].sugerir_ajustes.return_value = ["ajuste"]
    services["sheets"].get_sheet.return_value.get_all_records.return_value = []
    services["retos"].publicar_bingo.return_value = ("bingo", object())
    services["logros"].revisar_logros.return_value = ["logro"]
    services["retos"].verificar_retos_auto.return_value = ["reto"]
    services["discord"] = Mock()
    services["discord"].utils.get.side_effect = lambda channels, name: channels[name]
    services["discord.ext"] = SimpleNamespace(tasks=SimpleNamespace(loop=lambda **kw: lambda f: f))
    return services


class DiscordInventory(TestCase):
    def test_interactions(self):
        channels = AsyncMock()
        client = SimpleNamespace(user=None)
        author = SimpleNamespace(name="demo")
        commands = ("!ranking", "!total_ranking", "!finsemana", "!reto_semanal", "!mini_reto",
                    "!bingo", "Reto semanal completado, R001", "Mini-reto completado, M001",
                    "BINGO BNG1234", "!sugerencias", "!subirmeta pasos", "!stats",
                    "!resumen", "!logros", "!help")
        fields = "agua pasos ejercicio calorias sueño duolingo lectura celular dientes ducha peso cintura"
        with patch.dict(sys.modules, doubles()):
            for text in [*commands, *(key+": 1" for key in fields.split())]:
                with self.subTest(text=text):
                    channels.reset_mock()
                    message = SimpleNamespace(content=text, author=author, channel=channels)
                    asyncio.run(bot.handle_message(client, message))
                    channels.send.assert_awaited_once()
                    self.assertEqual("file" in channels.send.await_args.kwargs, text == "!bingo")

    def test_schedules(self):
        cases = [
            ("publicar_reto_diario", 1, 5, 0, "retos"),
            ("publicar_reto_semanal_auto", 0, 5, 0, "retos"),
            ("fin_semana_auto", 0, 6, 0, "retos"),
            ("completar_registros", 1, 7, 0, "sistema-bot"),
            ("publicar_bingo_auto", 2, 5, 0, "retos"),
            ("recordatorio_diario", 1, 23, 0, "registro-diario"),
            ("revisar_logros_auto", 6, 23, 0, "estadisticas"),
            ("estadistica_diaria", 1, 23, 30, "estadisticas"),
            ("revisar_retos_semanales_auto", 1, 23, 45, "retos"),
            ("enviar_resumen_semanal", 6, 23, 59, "estadisticas"),
        ]
        with patch.dict(sys.modules, doubles()), patch("builtins.print"):
            sys.modules.pop("tasks", None)
            tasks = importlib.import_module("tasks")
            tasks.TARGET_USERS = ["demo"]
            clock = Mock()
            tasks.datetime = SimpleNamespace(datetime=clock, timedelta=timedelta)
            for name, weekday, hour, minute, destination in cases:
                with self.subTest(name=name):
                    channel = AsyncMock()
                    client = SimpleNamespace(get_all_channels=lambda: {destination: channel},
                                             wait_until_ready=AsyncMock())
                    due = datetime(2026, 12, 14 + weekday, hour, minute)
                    for instant in (due-timedelta(minutes=1), due+timedelta(minutes=1), due):
                        clock.now.return_value = instant
                        asyncio.run(getattr(tasks, name)(client))
                        self.assertEqual(channel.send.await_count, int(instant == due))
