import unittest

from cleaning import normalize_code


class CleaningTest(unittest.TestCase):
    def test_sku(self):
        self.assertEqual(normalize_code(" brk-012 "), "BRK-012")
