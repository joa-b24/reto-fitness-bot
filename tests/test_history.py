"""Casos de conciliación con datos sintéticos."""
from unittest import TestCase
from scripts.history_rehearsal import prepare
from scripts.sheets_sample import read_history


def workbook():
    return dict(Datos=[], Logros=[], Fotos=[], LogrosUsuario=[])


class History(TestCase):
    def test_only_linked_profiles(self):
        tables = workbook()
        tables["Datos"] = [["a","2026-01-01","Agua",0,"",""],["b","2026-01-01","Agua",1,1,2]]
        facts, issues = prepare(tables, {"a":1})
        self.assertEqual(issues, {"cuenta_sin_mapa":1})
        self.assertIsNone(facts[0].points)
        self.assertEqual(facts[0].value, 0)
        with self.assertRaises(ValueError):
            prepare(tables, {"a":1,"b":1})

    def test_ambiguous_and_invalid_are_excluded(self):
        tables = workbook()
        first = ["a","2026-01-01","Lectura",3,1,5]
        tables["Datos"] = [first, first, ["a","2026-01-02","Peso",0,"",""]]
        facts, issues = prepare(tables, {"a":1})
        self.assertFalse(facts)
        self.assertEqual(issues, {"filas_repetidas":2,"grupos_identicos":1,"medicion_apartada":1,"pendientes":2})
        tables["Datos"][1] = first[:-1]+[3]
        facts, issues = prepare(tables, {"a":1})
        self.assertFalse(facts)
        self.assertEqual(issues["divergentes_con_puntos_distintos"], 1)

    def test_last_physical_row_retains_revisions_and_does_not_sum(self):
        tables = workbook()
        first = ["a","2026-01-01","Pasos",200,0,-3]
        tables["Datos"] = [first, first, [*first[:3],300,1,2]]
        facts, issues = prepare(tables, {"a":1}, latest=True)
        self.assertEqual(len(facts),1)
        self.assertEqual(facts[0].points,2)
        self.assertEqual(facts[0].value,300)
        self.assertEqual(issues["revisiones"],2)
        self.assertEqual(facts[0].previous, ((200,False,-3),)*2)
        tables["Datos"].reverse()
        other, _ = prepare(tables, {"a":1}, latest=True)
        self.assertNotEqual(facts[0].fingerprint, other[0].fingerprint)
        self.assertEqual(facts[0].key, other[0].key)

    def test_link_integrity_and_redaction(self):
        tables = workbook()
        tables["Fotos"] = [["a","2026-01-01",1,"https://example.invalid/test","secret","progreso"],
                          ["b","2026-01-01",1,"http://example.invalid/test","",""]]
        tables["LogrosUsuario"] = [["a","L1","2026-01-01"]]
        facts, issues = prepare(tables, {"a":1, "b":2})
        self.assertEqual(issues, {"logro_sin_referencia_unica":1, "invalidas":1})
        self.assertEqual(len(facts), 1)
        self.assertNotIn("secret", repr(facts))
        self.assertNotIn("example.invalid", repr(facts))
        tables["Logros"] = [["L1","A"]]
        matched, _ = prepare(tables, {"a":1,"b":2})
        self.assertTrue(all(f.points is None for f in matched))
        self.assertEqual({f.kind for f in matched}, {"achievement","photo"})

    def test_reject_header_drift(self):
        class Sheet:
            def worksheet(self, name):
                return self

            def get_all_values(self, **kwargs):
                return [["Usuario","Fecha","Hábito","Valor","Puntos","Puntos"]]

        with self.assertRaises(ValueError):
            read_history(Sheet())
