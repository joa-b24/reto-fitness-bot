from unittest import TestCase
from unittest.mock import patch

import psycopg
from backend.dev_connection import connect_dev, diagnosis
from scripts import configure_dev as wizard


class DiagnosticTests(TestCase):
    def test_safe_errors(self):
        for msg, prefix in (("connection timeout","Tiempo"), ("password authentication failed","Autenticación"),
                            ("certificate verify failed","TLS"), ("unknown","Diagnóstico")):
            result = diagnosis(psycopg.OperationalError(msg+" private-value"))
            self.assertTrue(result.startswith(prefix))
            self.assertNotIn("private-value", result)

    @patch("backend.dev_connection.psycopg.connect")
    def test_tls_retry(self, connect):
        connect.side_effect = [psycopg.OperationalError("certificate verify failed"), object()]
        connect_dev(dict(sslrootcert="system",host="example.pooler.supabase.com",sslmode="verify-full"),"fixture")
        self.assertEqual(connect.call_count,2)
        self.assertEqual(connect.call_args.kwargs["sslmode"],"verify-full")

    @patch.object(wizard,"configure")
    @patch.object(wizard,"connect_dev")
    @patch.object(wizard,"connection_options",return_value={"user":"fq_dev_app"})
    @patch.object(wizard,"dev_host")
    @patch.object(wizard,"getpass",return_value="fixture")
    @patch("builtins.input",return_value="example")
    @patch("sys.stdin.isatty",return_value=True)
    def test_read_only_and_resume(self,tty,read,prompt,host,opts,connect,configure):
        query = connect.return_value.__enter__.return_value.execute
        with patch("builtins.print"):
            for row in (None,(False,),(True,)):
                query.return_value.fetchone.return_value = row
                with patch("sys.argv",["wizard","--check"]):
                    wizard.main()
            self.assertEqual(connect.call_count,3)
            self.assertTrue(all(c.args[0].startswith("SELECT ") for c in query.call_args_list))
            query.return_value.fetchone.side_effect = [(True,),("fq_dev_app",0)]
            with patch("sys.argv",["wizard"]):
                wizard.main()
            configure.assert_not_called()
