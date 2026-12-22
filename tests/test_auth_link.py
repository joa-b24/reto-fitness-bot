"""Alta y recuperación sintéticas sin claves ni servicios externos."""
from secrets import token_hex
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4

from flask import Flask

from backend.dev_sessions import install
from backend.supabase_dev import CheckError, client
from scripts.auth_link import generate, prepare


class AuthLinkTests(TestCase):
    def setUp(self):
        self.origin = "https://fixture.invalid"
        self.uid = str(uuid4())
        self.email = "alias@example.invalid"
        self.payload = dict(type="recovery", token_hash=token_hex(28), password=token_hex(12))
        self.user = dict(id=self.uid, role="authenticated", email=self.email, email_confirmed_at=True)
        self.session = dict(user=self.user, access_token=token_hex(), refresh_token=token_hex(), expires_in=600)
        self.call = Mock(return_value=self.session)
        self.active = Mock(return_value=True)
        app = Flask(__name__)
        app.config.update(DEV_ORIGIN=self.origin, FQ_DIRECTORY={"alias":dict(uid=self.uid,email=self.email)})
        install(app,self.call,self.active)
        self.client = app.test_client()

    def post(self, body, path="password", origin=None):
        return self.client.post("/api/auth/"+path, base_url=self.origin, json=body,
                                headers={"Origin":origin or self.origin})

    @patch("backend.dev_sessions.monotonic")
    def test_short_token_keeps_absolute_deadline(self, clock):
        clock.return_value = 100
        self.assertEqual(self.post(dict(account="alias",password="unused"),"login").status_code,200)
        for instant, response, status in [(650, self.session, 200), (710, self.user, 200), (3701, None, 401)]:
            clock.return_value = instant
            self.call.return_value = response
            result = self.client.get("/api/auth/session", base_url=self.origin)
            self.assertEqual(result.status_code, status)

    def test_reset_and_reuse(self):
        self.assertEqual(self.post(dict(account="alias",password="unused"),"login").status_code,200)
        self.call.reset_mock()
        self.call.side_effect = [self.session, self.user, {}, CheckError("used",403)]
        result = self.post(self.payload)
        self.assertEqual(result.json, {"ok":True,"remote":True})
        self.assertNotIn("Set-Cookie",result.headers)
        self.assertTrue(result.cache_control.no_store)
        self.assertEqual([c.args[0] for c in self.call.call_args_list],
                         ["verify","user","logout?scope=global"])
        self.assertEqual(self.call.call_args_list[1].args[1],self.session["access_token"])
        self.assertEqual(self.client.get("/api/auth/session",base_url=self.origin).status_code,401)
        self.assertEqual(self.post(self.payload).status_code,401)

    def test_invalid_before_verify(self):
        self.assertEqual(self.post(self.payload,origin="https://other.invalid").status_code,403)
        for key, value in (("type","magiclink"),("password","short"),("password","😊"*20),
                           ("token_hash",""),("token_hash",123)):
            self.assertEqual(self.post({**self.payload,key:value}).status_code,400)
        self.call.assert_not_called()

    def test_wrong_or_inactive_account(self):
        for field, value in (("id",str(uuid4())),("email","other@example.invalid"),("email_confirmed_at",None)):
            self.call.return_value = dict(self.session,user={**self.user,field:value})
            self.assertIn(self.post(self.payload).status_code,(401,403))
        self.call.return_value = self.session
        self.active.return_value = False
        self.assertEqual(self.post(self.payload).status_code,403)
        self.assertFalse(any(c.args[0]=="user" for c in self.call.call_args_list))

    def test_invite_and_errors(self):
        self.call.side_effect = [self.session,CheckError("rejected",422),{},
                                 self.session,self.user,CheckError("offline")]
        self.assertEqual(self.post(self.payload).status_code,422)
        self.call.assert_called_with("logout?scope=local", self.session["access_token"])
        self.assertEqual(self.post(dict(self.payload,type="invite")).json, {"ok":True,"remote":False})

    @patch("scripts.auth_link.HTTPSConnection")
    def test_prepare_two_unconfirmed_without_links(self, connection):
        import json
        emails = [self.email, "other@example.invalid"]
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.side_effect = [json.dumps(dict(email=e,id=str(uuid4()))) for e in emails]
        with patch("builtins.input",side_effect=["a"*20,"SI",""]), patch("builtins.print"), \
                patch("scripts.auth_link.getpass",side_effect=["sb_secret_"+token_hex(),
                      self.email,self.email,emails[1],emails[1]]), patch("scripts.auth_link.subprocess.run") as clip:
            prepare("a"*20)
        clip.assert_not_called()
        calls = connection.return_value.request.call_args_list
        self.assertEqual(len(calls),2)
        for email,c in zip(emails,calls):
            self.assertEqual(c.args[:2],("POST","/auth/v1/admin/users"))
            self.assertEqual(json.loads(c.args[2]),{"email":email,"email_confirm":False})

    @patch("scripts.auth_link.HTTPSConnection")
    def test_admin_link(self, connection):
        import json
        res = connection.return_value.getresponse.return_value
        res.status = 200
        args = ("a"*20,self.origin,"sb_secret_"+token_hex(),self.email)
        for kind,uid in (("invite",None),("recovery",self.uid)):
            res.read.return_value = json.dumps(dict(self.user,hashed_token=self.payload["token_hash"],
                                                    verification_type=kind)).encode()
            url = generate(*args,uid)
            self.assertEqual(url,self.origin+"/#fq="+kind+"&token_hash="+self.payload["token_hash"])
            self.assertNotIn(self.email,url)
        with self.assertRaises(ValueError):
            generate(*args,str(uuid4()))
        res.status = 302
        with self.assertRaises(RuntimeError):
            generate(*args,self.uid)

    @patch("backend.supabase_dev.HTTPSConnection")
    def test_update_transport(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{}'
        call = client("example.invalid","sb_publishable_"+token_hex())
        call("user",token_hex(),body={"password":self.payload["password"]})
        self.assertEqual(connection.return_value.request.call_args.args[:2],("PUT","/auth/v1/user"))
