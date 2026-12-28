import unittest

from pyweb.strings import Str


class StringEditing(unittest.TestCase):
    def test_markers(self):
        values = iter(["?", "b", "extra"])
        self.assertEqual(Str.replace_array("?", values, "??"), "?b")
        self.assertEqual(next(values), "extra")
        self.assertEqual(Str.replace_array("::", [], "a::b"), "a::b")
        with self.assertRaises(ValueError):
            Str.replace_array("", [], "abc")

    def test_splice(self):
        self.assertEqual(Str.substr_replace("a🙂cd", "X", -3, -1), "aXd")
        self.assertEqual(Str.substr_replace("abc", "X", 1, 0), "aXbc")
        self.assertEqual(Str.substr_replace("abc", "X", -8), "X")

    def test_literal(self):
        self.assertEqual(Str.deduplicate("a...b..", "."), "a.b.")
        self.assertEqual(Str.deduplicate("a  b"), "a b")

    def test_lines(self):
        self.assertEqual(Str.word_wrap("ab cd\r\n\nxyz", 2, "|"), "ab|cd||xyz")
        self.assertEqual(Str.word_wrap("abcd", 2, cut=True), "ab\ncd")

    def test_counters(self):
        self.assertEqual(Str.increment("file_009"), "file_010")
        self.assertEqual(Str.increment("v99", ""), "v100")
        self.assertEqual(Str.increment("v2", "::", 3), "v2::3")
        self.assertEqual(Str.increment("a_٢"), "a_٢_1")
