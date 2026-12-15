import unittest
from unittest.mock import Mock, patch
from uuid import UUID

from scripts import check_dev_auth as auth


class DevAuthTests(unittest.TestCase):
    def test_four_distinct_sessions(self):
        seen = set()
        for i, name in enumerate(auth.ACCOUNTS, 1):
            user = dict(id=str(UUID(int=i)), email=name+"@fitquest.example", role="authenticated")
            call = Mock(side_effect=[dict(access_token="fixture", user=user), user, {}])
            auth.check_account(call, name, "fixture", seen)
            self.assertEqual(call.call_args_list[1].args, ("user", "fixture"))
            call.assert_called_with("logout?scope=local", "fixture")
        self.assertEqual(len(seen), 4)

    def test_mismatch_duplicate_and_failed_validation_close_session(self):
        uid = UUID(int=1)
        user = dict(id=str(uid), email="admin@fitquest.example", role="authenticated")
        for result, seen in [(user, {uid}), (dict(user, email=""), set()),
                             (auth.CheckError("fixture"), set())]:
            call = Mock(side_effect=[dict(access_token="fixture", user=user), result, {}])
            with self.assertRaises(auth.CheckError):
                auth.check_account(call, "admin", "fixture", seen)
            call.assert_called_with("logout?scope=local", "fixture")

    @patch("backend.supabase_dev.HTTPSConnection")
    def test_reject_other_project_keys_and_accounts(self, conn):
        with self.assertRaises(auth.CheckError):
            auth.dev_host("x"*20)
        with self.assertRaises(auth.CheckError):
            auth.client("example.invalid", "sb_secret_fixture")
        with self.assertRaises(auth.CheckError):
            auth.check_account(Mock(), "other", "fixture", set())
        conn.assert_not_called()

    @patch("backend.supabase_dev.HTTPSConnection")
    def test_errors_are_redacted_and_redirects_rejected(self, conn):
        response = conn.return_value.getresponse.return_value
        call = auth.client("example.invalid", "sb_publishable_fixture")
        for status in (302, 401, 429):
            response.status = status
            with self.assertRaisesRegex(auth.CheckError, f"^user: HTTP {status}$"):
                call("user", "fixture")
            response.read.assert_not_called()
            conn.return_value.close.assert_called()
