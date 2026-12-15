import unittest
from dataclasses import replace
from unittest.mock import patch
from technical_demo.engine import calculate, RECORDS, validate
from technical_demo.evaluate import run


class DemoTests(unittest.TestCase):
    def test_comparison(self):
        self.assertEqual([o['value'] for o in calculate('revenue_comparison', 'side_by_side')['operands']], ['12000','9000'])
    def test_difference(self):
        self.assertEqual(calculate('revenue_comparison', 'absolute_difference')['value'], '3000')
    def test_growth(self):
        self.assertEqual(calculate('alpha_growth', 'reported_yoy_growth')['value'], '20.00')
    def test_unknown_pair(self):
        with self.assertRaises(ValueError):
            calculate('unknown','side_by_side')
    def test_unapproved_operation(self):
        with self.assertRaises(ValueError):
            calculate('alpha_growth','absolute_difference')
    def test_currency_mismatch(self):
        with self.assertRaises(ValueError):
            validate(RECORDS['A25'],replace(RECORDS['B25'],unit='USD'),'side_by_side')
    def test_basis_mismatch(self):
        with self.assertRaises(ValueError):
            validate(RECORDS['A25'],replace(RECORDS['B25'],basis='standalone'),'side_by_side')
    def test_date_mismatch(self):
        with self.assertRaises(ValueError):
            validate(RECORDS['A25'],replace(RECORDS['B25'],period_end='2024-03-31'),'side_by_side')
    def test_zero_base(self):
        with patch.dict(RECORDS, {'A24': replace(RECORDS['A24'],value='0')}):
            with self.assertRaises(ValueError):
                calculate('alpha_growth','reported_yoy_growth')
    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            validate(RECORDS['A25'],replace(RECORDS['B25'],value='NaN'),'side_by_side')
    def test_synthetic_sources(self):
        self.assertTrue(all(o['source'].startswith('SYNTHETIC-') for o in calculate('revenue_comparison','side_by_side')['operands']))
    def test_diagnostics(self):
        self.assertEqual(run()['passed'],7)


if __name__ == '__main__':
    unittest.main()
