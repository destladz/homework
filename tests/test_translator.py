"""Unit tests for lexical analysis, parsing, and translation."""

import unittest

from src.errors import ConfigError
from src.lexer import Lexer
from src.main import translate
from src.parser import Parser


class LexerTests(unittest.TestCase):
    """Tests for tokenization."""

    def test_dictionary_and_string_tokens(self):
        tokens = Lexer('([ NAME: @"Ada" ])').tokenize()
        self.assertEqual(tokens[0][0], "DICT_START")
        self.assertEqual(tokens[2][0], "STRING")
        self.assertEqual(tokens[-1][0], "EOF")

    def test_comment_is_ignored(self):
        tokens = Lexer("// comment\n42").tokenize()
        self.assertEqual(tokens[0][0], "NUMBER")


class ParserTests(unittest.TestCase):
    """Tests for parsing and evaluation."""

    def test_nested_dictionary(self):
        source = '([ USER: ([ NAME: @"Ada" ]) ])'
        self.assertEqual(Parser(source).parse(), {"USER": {"NAME": "Ada"}})

    def test_constants_and_arithmetic(self):
        source = "let A = 4\nlet B = {* A 3}\n([ TOTAL: B ])"
        self.assertEqual(Parser(source).parse(), {"TOTAL": 12})

    def test_ord(self):
        self.assertEqual(Parser('{ord @"A"}').parse(), 65)

    def test_duplicate_key(self):
        with self.assertRaises(ConfigError):
            Parser("([ A: 1, A: 2 ])").parse()

    def test_unknown_constant(self):
        with self.assertRaises(ConfigError):
            Parser("([ A: UNKNOWN ])").parse()


class TranslationTests(unittest.TestCase):
    """Tests for YAML output."""

    def test_translation(self):
        result = translate('([ NAME: @"Ada", AGE: 20 ])')
        self.assertIn('NAME: "Ada"', result)
        self.assertIn("AGE: 20", result)


if __name__ == "__main__":
    unittest.main()
