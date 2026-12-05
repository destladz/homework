"""Lexical analysis for the configuration language."""

import re

from .errors import ConfigError


class Lexer:
    """Convert source text into positioned tokens."""

    SYMBOLS = {
        "{": "LBRACE", "}": "RBRACE", ":": "COLON",
        ",": "COMMA", "=": "EQUAL", "+": "PLUS",
        "-": "MINUS", "*": "STAR",
    }
    ESCAPES = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}

    def __init__(self, source):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1

    def advance(self, count=1):
        """Consume characters and update line and column."""
        value = self.source[self.pos:self.pos + count]
        for char in value:
            if char == "\n":
                self.line += 1
                self.column = 1
            else:
                self.column += 1
        self.pos += count
        return value

    def tokenize(self):
        """Tokenize the entire input and append EOF."""
        tokens = []
        while self.pos < len(self.source):
            token = self.next_token()
            if token is not None:
                tokens.append(token)
        tokens.append(("EOF", "", self.line, self.column))
        return tokens

    def next_token(self):
        """Read the next token, skipping whitespace and comments."""
        char = self.source[self.pos]
        if char.isspace():
            self.advance()
            return None
        if self.source.startswith("//", self.pos):
            self.skip_comment()
            return None
        line, column = self.line, self.column
        if self.source.startswith("([", self.pos):
            self.advance(2)
            return ("DICT_START", "([", line, column)
        if self.source.startswith("])", self.pos):
            self.advance(2)
            return ("DICT_END", "])", line, column)
        if self.source.startswith('@\"', self.pos):
            return self.read_string(line, column)
        if char.isdigit() or char == ".":
            return self.read_number(line, column)
        if char.isalpha() and char.isascii():
            return self.read_word(line, column)
        if char in self.SYMBOLS:
            self.advance()
            return (self.SYMBOLS[char], char, line, column)
        raise ConfigError(f"Недопустимый символ: {char!r}", line, column)

    def skip_comment(self):
        """Skip a // comment."""
        while self.pos < len(self.source):
            if self.advance() == "\n":
                break

    def read_string(self, line, column):
        """Read a quoted string and decode backslash escapes."""
        self.advance(2)
        value = []
        while self.pos < len(self.source):
            char = self.advance()
            if char == '"':
                return ("STRING", "".join(value), line, column)
            if char == "\\":
                if self.pos >= len(self.source):
                    break
                escaped = self.advance()
                value.append(self.ESCAPES.get(escaped, escaped))
            else:
                value.append(char)
        raise ConfigError("Незакрытая или некорректная строка", line, column)

    def read_number(self, line, column):
        """Read an integer or decimal literal."""
        match = re.match(r"(?:\d*\.\d+|\d+)", self.source[self.pos:])
        if not match:
            raise ConfigError("Некорректное число", line, column)
        value = match.group()
        self.advance(len(value))
        return ("NUMBER", value, line, column)

    def read_word(self, line, column):
        """Read a word and classify uppercase identifiers."""
        match = re.match(r"[A-Za-z]+", self.source[self.pos:])
        value = match.group()
        self.advance(len(value))
        kind = "NAME" if value.isupper() else "WORD"
        return (kind, value, line, column)
