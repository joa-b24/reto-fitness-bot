"""Comprobaciones sintéticas de transición, sin credenciales ni clientes remotos."""
from datetime import date
import json
from pathlib import Path
from secrets import token_hex
from tempfile import TemporaryDirectory
from unittest import TestCase
from uuid import uuid4

from backend.release import configuration
from backend.supabase_dev import CheckError
from scripts.check_deployment import assets
from scripts.release_audit import consecutive_entries, streak
from scripts.release_aux import weeks
from scripts.release_media import download
from scripts.history_rehearsal import digest
from scripts.release_import import selected_history


class ReleaseGuards(TestCase):
    def test_selected_history(self):
        history = {tab: [["x"], ["a"], ["b"]] for tab in
                   ("Datos", "LogrosUsuario", "Fotos", "LeaderboardTotal")}
        private = {"Usuario":"x", "PesoMeta":""}
        general = {"Usuario":"", "PesoMeta":""}
        tabs = {"Metas":[private], "Rachas":[{"Usuario":"a","_negative_limit":2}],
                "Checkpoints":[private, general, {"Usuario":"", "PesoMeta":1},
                               {"Usuario":"unknown","PesoMeta":""}]}
        scoped, aux = selected_history(history, tabs, {"a","b"}, digest("x"))
        self.assertTrue(all(rows == [["a"],["b"]] for rows in scoped.values()))
        self.assertEqual(aux["Checkpoints"], [general])
        self.assertEqual(aux["Metas"], [])
        self.assertEqual(aux["Rachas"][0]["_negative_limit"],1)
        self.assertEqual(tabs["Rachas"][0]["_negative_limit"],2)
        self.assertEqual(len(history["Datos"]),3)
        with self.assertRaises(ValueError):
            selected_history(history, tabs, {"a","b"}, digest("b"))
        history["Datos"].append(["new"])
        with self.assertRaises(ValueError):
            selected_history(history, tabs, {"a","b"}, digest("x"))

    def test_weeks(self):
        self.assertEqual(weeks({"Fase":1,"Semana":46113}),(1,4))
        self.assertEqual(weeks({"Fase":3,"Semana":46302}),(7,10))
        self.assertEqual(weeks({"Fase":5,"Semana":"13-16"}),(13,16))
        with self.assertRaises(ValueError):
            weeks({"Fase":3,"Semana":46113})

    def test_streak_semantics(self):
        self.assertEqual(consecutive_entries([0,1,1,0,0,0]),(0,2,3,3))
        self.assertEqual(consecutive_entries([1,1]),(2,2,0,0))
        self.assertEqual(streak([(date(2026,12,31),True),(date(2027,1,1),True)]),(2,2))
        self.assertEqual(streak([(date(2026,12,31),True),(date(2027,1,2),True)]),(1,1))

    def test_foreign_media(self):
        for url in ("https://example.invalid/x/image/upload/a", "http://res.cloudinary.com/x/image/upload/a",
                    "https://res.cloudinary.com@localhost/x/image/upload/a"):
            with self.assertRaises(ValueError):
                download(url)

    def test_asset_gate(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"assets").mkdir()
            (root/"index.html").write_text('<html data-lab="production"><script src="/assets/app.js"></script>')
            with self.assertRaises(ValueError):
                assets(root)
            (root/"assets/app.js").write_text("fitquest-dev")
            with self.assertRaises(ValueError):
                assets(root)
            (root/"assets/app.js").write_text("ok")
            assets(root)

    def test_offline_environment(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"images").mkdir()
            directory = root/"private.json"
            directory.write_text(json.dumps({"alpha":{"uid":str(uuid4()),"email":"alpha@example.invalid"}}))
            ref = "a"*20
            env = dict(FQ_ORIGIN="https://example.invalid",FQ_REF=ref,
                       FQ_DB_HOST="db."+ref+".supabase.co",FQ_PHOTOS=root/"images",
                       FQ_DIRECTORY=directory,FQ_CA="system",FQ_DB_PASSWORD=token_hex(16),
                       FQ_PUBLISHABLE_KEY="sb_publishable_"+token_hex(16))
            opts = configuration(env)[-1]
            self.assertEqual((opts["sslmode"],opts["user"]),("verify-full","fq_app"))
            for key,bad in (("FQ_ORIGIN","http://example.invalid"),("FQ_DB_HOST","localhost"),
                            ("FQ_DB_PASSWORD",""),("FQ_PUBLISHABLE_KEY","invalid")):
                with self.assertRaises((ValueError,CheckError)):
                    configuration({**env,key:bad})
