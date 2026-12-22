"""Sin red ni datos personales."""
import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from PIL import Image

from backend.photo_bucket import Bucket, Unavailable
from backend.release import configuration
from backend.services.photo_files import compress, warning, Oversized
from scripts.release_backup import BackupError, command, verify, sha
from scripts.release_media import prepare_images


class PrivateMedia(TestCase):
    @patch("scripts.release_backup.subprocess.run")
    def test_restore_diagnostic_is_private(self, run):
        run.return_value.returncode = 1
        run.return_value.stderr = b'ERROR: role "private_fixture" does not exist\nSQL hidden'
        with self.assertRaises(BackupError) as failure:
            command({}, "pg_restore", "private_folder")
        self.assertEqual(str(failure.exception),
                         "Falló pg_restore (código 1). Falta un rol en el ensayo.")

    def test_compression(self):
        source = Image.effect_noise((1800, 1400), 95).convert("RGB")
        tags = Image.Exif()
        tags[274] = 6
        tags[270] = "fixture"
        raw = BytesIO()
        source.save(raw, "PNG", exif=tags)
        data = compress(raw.getvalue())
        self.assertLessEqual(len(data), 200000)
        with Image.open(BytesIO(data)) as result:
            self.assertEqual(result.format, "WEBP")
            self.assertGreater(result.height, result.width)
            self.assertLessEqual(max(result.size),1280)
            self.assertFalse(result.getexif())
        with self.assertRaises(Oversized):
            compress(raw.getvalue(), pixels=10)
        with self.assertRaises(OSError):
            compress(b"invalid")

    def test_archive_and_corruption(self):
        raw = BytesIO()
        Image.new("RGB",(80,60)).save(raw,"JPEG")
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            rows = {"Fotos":[("fixture","2026-01-01",1,"a","","")]}
            images = prepare_images(folder,rows,{},{"fixture":uuid4()},lambda _:raw.getvalue())
            path = next(iter(images))
            self.assertEqual((folder/path).read_bytes(),compress(raw.getvalue()))
            (folder/"app.dump").write_bytes(b"fixture")
            files = {p.as_posix():sha(folder/p) for p in (path,Path("app.dump"))}
            (folder/"manifest.json").write_text(json.dumps({"files":files}))
            verify(folder)
            (folder/path).write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                verify(folder)

    def test_config_without_local_storage(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)/"private.json"
            directory.write_text(json.dumps({"fixture":{"uid":str(uuid4()),"email":"test@example.invalid"}}))
            ref = "b"*20
            env = dict(FQ_ORIGIN="https://example.invalid", FQ_REF=ref,
                       FQ_DB_HOST="db."+ref+".supabase.co", FQ_STORAGE="supabase",
                       FQ_DIRECTORY=directory, FQ_CA="system", FQ_DB_PASSWORD=str(uuid4()),
                       FQ_PUBLISHABLE_KEY="sb_publishable_"+uuid4().hex)
            self.assertIsInstance(configuration(env)[2],Bucket)
            with self.assertRaises(ValueError):
                configuration(dict(env,FQ_STORAGE_BYTES="0"))

    def test_capacity(self):
        self.assertFalse(warning(899999999,1000000000))
        for value in (900000000,900000001,1000000001):
            self.assertTrue(warning(value,1000000000))

    @patch("backend.photo_bucket.HTTPSConnection")
    def test_private_api(self, connection):
        storage = Bucket("a"*20,"fixture")
        uid = uuid4()
        name = "2026-01-01.webp"
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.side_effect = [json.dumps([{"name":name}]*100).encode(),b"[]"]
        self.assertEqual(len(storage.names(uid,"session")),100)
        args = connection.return_value.request.call_args.args
        self.assertEqual(json.loads(args[2])["offset"],100)
        self.assertEqual(args[3]["Authorization"],"Bearer session")
        with self.assertRaises(ValueError):
            storage.object(uid,"../"+name,"session")
        response.status = 400
        response.read.side_effect = [b'{"error":"Duplicate"}']
        with self.assertRaises(FileExistsError):
            storage.object(uid,name,"session",b"data")
        response.status = 302
        response.read.side_effect = [b""]
        with self.assertRaises(Unavailable):
            storage.object(uid,name,"session")
