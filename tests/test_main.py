import unittest

from main import Lexer, Parser, ConfigError, to_yaml


def parse(text):
    return Parser(Lexer(text).tokenize()).parse()


class TestConfigParser(unittest.TestCase):

    def test_number(self):
        self.assertEqual(parse("42"), 42)

    def test_string(self):
        self.assertEqual(parse('@"hello"'), "hello")

    def test_empty_dict(self):
        self.assertEqual(parse("{}"), {})

    def test_simple_dict(self):
        self.assertEqual(parse("{NAME: 10}"), {"NAME": 10})

    def test_nested_dict(self):
        self.assertEqual(
            parse("{A: {B: {C: 5}}}"),
            {"A": {"B": {"C": 5}}}
        )

    def test_constant(self):
        text = "let X = 10\n{A: X}"
        self.assertEqual(parse(text), {"A": 10})

    def test_addition(self):
        self.assertEqual(parse("{A: {+ 2 3}}"), {"A": 5})

    def test_subtraction(self):
        self.assertEqual(parse("{A: {- 10 4}}"), {"A": 6})

    def test_multiplication(self):
        self.assertEqual(parse("{A: {* 3 4}}"), {"A": 12})

    def test_max(self):
        self.assertEqual(parse("{A: {max 3 8}}"), {"A": 8})

    def test_ord(self):
        self.assertEqual(parse('{A: {ord @"A"}}'), {"A": 65})

    def test_yaml(self):
        self.assertEqual(
            to_yaml({"NAME": "Ivan", "AGE": 20}),
            'NAME: "Ivan"\nAGE: 20'
        )

    def test_duplicate_key(self):
        with self.assertRaises(ConfigError):
            parse("{A: 1, A: 2}")

    def test_unknown_constant(self):
        with self.assertRaises(ConfigError):
            parse("{A: UNKNOWN}")

    def test_invalid_ord(self):
        with self.assertRaises(ConfigError):
            parse('{A: {ord @"AB"}}')


if __name__ == "__main__":
    unittest.main()