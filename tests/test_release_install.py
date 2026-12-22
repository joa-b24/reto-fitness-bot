from datetime import datetime
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch, Mock
from zoneinfo import ZoneInfo

from scripts import release_install as cut
from scripts.release_backup import portable_schema


class InstallTests(TestCase):
    def test_only_retry_transient_reads(self):
        response = Mock(status_code=429)
        response.json.return_value = {"error":{"code":429,"message":"private","status":"RESOURCE_EXHAUSTED"}}
        failure = cut.APIError(response)
        with (patch.object(cut,"source",side_effect=[failure,({}, {})]) as source,
              patch.object(cut,"selected_history",return_value=({},{})),
              patch.object(cut.time,"sleep") as sleep):
            cut.selected({},"")
            sleep.assert_called_once_with(5)
            self.assertEqual(source.call_count,2)
        response.status_code = 403
        with patch.object(cut,"source",side_effect=failure) as source:
            with self.assertRaisesRegex(cut.Stop,"HTTP 403"):
                cut.selected({},"")
            source.assert_called_once()

    def test_database_error_does_not_reveal_values(self):
        message = cut.database_diagnostic(cut.psycopg.errors.UndefinedTable("private"))
        self.assertIn("42P01",message)
        self.assertNotIn("private",message)

    def test_only_remove_standalone_provider_column_metadata(self):
        column = b'ALTER TABLE ONLY fitquest.cells ALTER COLUMN "position" SET '
        option = column + b'(pg_attver=123);'
        keep = (column + b'(n_distinct=2);\n' +
                option.replace(b'fitquest.', b'public.') + b'\n' +
                b"SELECT 'pg_attver=123';\n")
        schema = option + b'\r\n' + option.replace(b'"position"', b'code') + b'\n' + keep
        self.assertEqual(portable_schema(schema), b'\n\n' + keep)
        self.assertEqual(portable_schema(keep), keep)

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
