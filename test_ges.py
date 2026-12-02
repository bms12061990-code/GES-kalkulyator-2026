import unittest

from ges_kalkulyator import (calculate_power, compare, format_comparison,
                             normalize_efficiency, parse_number)

ARGS = dict(head=100, flow=2.5, g=9.81, eta_gen=0.96, eta_tur=0.90)
EXPECTED = 100 * 2.5 * 9.81 * 0.96 * 0.90  # 2118.96 kVt


class ParseTests(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(parse_number("1 250,5"), 1250.5)
        self.assertEqual(parse_number("9.81"), 9.81)
        self.assertIsNone(parse_number("   "))

    def test_invalid(self):
        for bad in ("abc", "nan", "inf", "1..2"):
            with self.assertRaises(ValueError):
                parse_number(bad)

    def test_efficiency(self):
        self.assertAlmostEqual(normalize_efficiency(96), 0.96)
        self.assertAlmostEqual(normalize_efficiency(0.9), 0.9)
        for bad in (0, -0.5, 150):
            with self.assertRaises(ValueError):
                normalize_efficiency(bad)


class PowerTests(unittest.TestCase):
    def test_power(self):
        self.assertAlmostEqual(calculate_power(**ARGS), EXPECTED)

    def test_non_positive(self):
        for key in ("head", "flow", "g"):
            with self.assertRaises(ValueError):
                calculate_power(**{**ARGS, key: 0})


class CompareTests(unittest.TestCase):
    def level(self, factor):
        return compare(**ARGS, actual_kw=EXPECTED * factor)

    def test_levels(self):
        self.assertEqual(self.level(1.01).level.title, "Me’yorda")
        self.assertEqual(self.level(0.97).level.title, "Kichik og‘ish")
        self.assertEqual(self.level(0.92).level.title, "Sezilarli og‘ish")
        self.assertEqual(self.level(0.80).level.title, "Katta og‘ish")
        self.assertEqual(self.level(1.07).level.title, "Sezilarli og‘ish")

    def test_causes(self):
        self.assertEqual(self.level(1.01).causes, ())
        self.assertIn("past", self.level(0.9).causes[0])
        self.assertIn("yuqori", self.level(1.1).causes[0])

    def test_numbers(self):
        c = self.level(0.9)
        self.assertAlmostEqual(c.percent, -10)
        self.assertAlmostEqual(c.difference, -EXPECTED * 0.1)
        self.assertAlmostEqual(c.real_efficiency, 0.9 * 0.96 * 0.90)

    def test_text(self):
        text = format_comparison(self.level(0.9))
        self.assertIn("−", text)
        self.assertIn("Haqiqiy umumiy FIK", text)
        self.assertIn("ehtimoliy sabablari", text)


if __name__ == "__main__":
    unittest.main()
