import unittest
from scripts.sheets_sample import sample


class SampleTests(unittest.TestCase):
    def test_non_scoring_and_ambiguous(self):
        row = ["test", "2026-03-01", "Lectura", 0, 0, -2]
        same = ["test", "2026-03-02", "Duolingo", 2, 1, 5]
        other = ["test", "2026-03-03", "Lectura", 5, 1, 1]
        rows, issues = sample([row, same, same, other, other[:-1]+[2],
                               ["test", "2026-03-01", "peso"], row[:-1]])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3:], (0, False, -2))
        self.assertEqual(issues, dict(fuera=1, invalidas=1, ambiguas=4,
                                      grupos_identicos=1, grupos_divergentes=1))

    def test_no_guessing(self):
        with self.assertRaises(ValueError):
            sample([["test", "2026-01-01", "Lectura", "NaN", 1, 1]])

    def test_empty_is_not_zero(self):
        rows, issues = sample([
            ["a","2026-02-03","Pasos",0,0,0],
            ["a","2026-02-03","Agua",0],
            ["a","2026-02-03","Peso",1],
            ["a","2026-02-03","Ducha",1,1],
        ], extended=True)
        self.assertEqual([r[-2:] for r in rows], [(False,0),(None,None)])
        self.assertEqual(issues["fuera"],1)
        self.assertEqual(issues["invalidas"],1)
