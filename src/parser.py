"""Recursive-descent parser and expression evaluator."""

from .errors import ConfigError
from .lexer import Lexer


class Parser:
    """Parse the language into native Python values."""

    def __init__(self, source):
        self.tokens = Lexer(source).tokenize()
        self.pos = 0
        self.constants = {}

    @property
    def current(self):
        """Return the current token."""
        return self.tokens[self.pos]

    def take(self, kind):
        """Consume a token of the expected type."""
        token = self.current
        if token[0] != kind:
            raise ConfigError(
                f"Ожидалось {kind}, получено {token[1]!r}",
                token[2], token[3]
            )
        self.pos += 1
        return token

    def accept(self, kind):
        """Consume a token if its type matches."""
        if self.current[0] != kind:
            return None
        token = self.current
        self.pos += 1
        return token

    def parse(self):
        """Parse declarations followed by the root value."""
        while self.current[0] == "WORD" and self.current[1] == "let":
            self.parse_constant()
        result = self.parse_value()
        if self.current[0] != "EOF":
            token = self.current
            raise ConfigError("Лишний текст после значения", token[2], token[3])
        return result

    def parse_constant(self):
        """Parse a let NAME = value declaration."""
        self.take("WORD")
        name = self.take("NAME")
        self.take("EQUAL")
        if name[1] in self.constants:
            raise ConfigError(
                f"Константа {name[1]} уже объявлена", name[2], name[3]
            )
        self.constants[name[1]] = self.parse_value()

    def parse_value(self):
        """Parse a scalar, dictionary, expression, or constant."""
        token = self.current
        if token[0] == "NUMBER":
            self.pos += 1
            return float(token[1]) if "." in token[1] else int(token[1])
        if token[0] == "STRING":
            self.pos += 1
            return token[1]
        if token[0] == "DICT_START":
            return self.parse_dict()
        if token[0] == "LBRACE":
            return self.parse_expression()
        if token[0] == "NAME":
            return self.parse_constant_reference()
        raise ConfigError("Ожидалось значение", token[2], token[3])

    def parse_constant_reference(self):
        """Resolve a previously declared constant."""
        token = self.take("NAME")
        if token[1] not in self.constants:
            raise ConfigError(
                f"Неизвестная константа {token[1]}", token[2], token[3]
            )
        return self.constants[token[1]]

    def parse_dict(self):
        """Parse a dictionary delimited by ([ and ])."""
        self.take("DICT_START")
        result = {}
        if self.accept("DICT_END"):
            return result
        while True:
            self.parse_dict_entry(result)
            if self.accept("DICT_END"):
                return result
            self.take("COMMA")
            if self.accept("DICT_END"):
                return result

    def parse_dict_entry(self, result):
        """Parse one dictionary entry and reject duplicate keys."""
        key = self.take("NAME")
        if key[1] in result:
            raise ConfigError(
                f"Повторяющийся ключ {key[1]}", key[2], key[3]
            )
        self.take("COLON")
        result[key[1]] = self.parse_value()

    def parse_expression(self):
        """Parse an operation enclosed in braces."""
        self.take("LBRACE")
        token = self.current
        if token[0] not in ("WORD", "PLUS", "MINUS", "STAR"):
            raise ConfigError("Ожидалась операция", token[2], token[3])
        self.pos += 1
        operation = self.normalize_operator(token)
        if operation == "ord":
            return self.evaluate_ord(token)
        return self.evaluate_binary(operation, token)

    @staticmethod
    def normalize_operator(token):
        """Normalize symbolic and named operators."""
        symbols = {"PLUS": "+", "MINUS": "-", "STAR": "*"}
        return symbols.get(token[0], token[1].lower())

    def evaluate_binary(self, operation, token):
        """Evaluate a two-argument arithmetic operation."""
        operations = {
            "+": lambda left, right: left + right,
            "-": lambda left, right: left - right,
            "*": lambda left, right: left * right,
            "max": max,
        }
        if operation not in operations:
            raise ConfigError(
                f"Неизвестная операция {operation}", token[2], token[3]
            )
        left = self.parse_value()
        right = self.parse_value()
        self.take("RBRACE")
        if not self.is_number(left) or not self.is_number(right):
            raise ConfigError(
                "Операция принимает только числа", token[2], token[3]
            )
        return operations[operation](left, right)

    def evaluate_ord(self, token):
        """Return the Unicode code point of a one-character string."""
        value = self.parse_value()
        self.take("RBRACE")
        if not isinstance(value, str) or len(value) != 1:
            raise ConfigError(
                "ord принимает строку из одного символа", token[2], token[3]
            )
        return ord(value)

    @staticmethod
    def is_number(value):
        """Check numbers while excluding booleans."""
        return isinstance(value, (int, float)) and not isinstance(value, bool)
