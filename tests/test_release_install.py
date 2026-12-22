from datetime import datetime
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch, Mock
from zoneinfo import ZoneInfo

from scripts import release_install as cut


class InstallTests(TestCase):
    def test_active_blocks_before_connecting(self):
        now = datetime(2026,12,22,11,tzinfo=ZoneInfo("America/Mexico_City"))
        tabs = {"RetosHistóricos":[{"Fecha fin válida":t} for t in
                ("2026-12-22 10:59:59","2026-12-22 11:00:00","2099-01-01 00:00:00")]}
        self.assertEqual(cut.pending(tabs,now),2)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/"map.excluded").write_text("fixture")
            with (patch.dict(cut.os.environ,FQ_DIRECTORY=str(folder/"map.json")),
                  patch.object(cut,"read_directory",return_value={}),
                  patch.object(cut,"selected",return_value=({},tabs,{})),
                  patch.object(cut,"installation_connection") as connect):
                with self.assertRaisesRegex(cut.Stop,"Esperar"):
                    cut.install(folder/"run",True)
                connect.assert_not_called()

    def test_existing_photo_is_verified_without_overwrite(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = Path("fixture/photo.webp")
            (root/path).parent.mkdir()
            (root/path).write_bytes(b"fixture")
            manifest = {path:sha256(b"fixture").digest()}
            bucket = Mock()
            bucket.object.return_value = b"other"
            with self.assertRaises(cut.Stop):
                cut.sync_media(bucket,root,manifest,{path.as_posix()})
            bucket.object.assert_called_once_with(*path.parts)
            bucket.object.return_value = b"fixture"
            cut.sync_media(bucket,root,manifest,set())
            bucket.object.assert_any_call(*path.parts,data=b"fixture")
