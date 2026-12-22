from datetime import datetime
from types import SimpleNamespace
from unittest import TestCase
from scripts.serve_fitquest import resolve_channels
from backend.services.discord_runtime import pending_publications


class DiscordProductionTests(TestCase):
    def test_channel_access(self):
        permissions = SimpleNamespace(view_channel=True,send_messages=True,attach_files=True)
        guild = SimpleNamespace(me=object(),text_channels=[
            SimpleNamespace(id=i,name=name,permissions_for=lambda member:permissions)
            for i,name in enumerate(("retos","registro-diario","sistema-bot"),1)])
        self.assertEqual(resolve_channels(guild)["retos"],1)
        permissions.attach_files=False
        with self.assertRaises(ValueError):
            resolve_channels(guild)
        permissions.attach_files=True
        guild.text_channels.append(guild.text_channels[0])
        with self.assertRaises(ValueError):
            resolve_channels(guild)

    def test_resume_only_current_day_publications(self):
        self.assertEqual(pending_publications(datetime(2026,12,23,4)),[])
        self.assertEqual(pending_publications(datetime(2026,12,23,23,15)),["mini","bingo"])
        self.assertEqual(pending_publications(datetime(2026,12,24,10)),["mini"])
