
import argparse
import json
import re
import sys
from pathlib import Path


class ConfigError(Exception):
    def __init__(self, message, line, column):
        self.line = line
        self.column = column
        super().__init__(
            f"{message} (строка {line}, столбец {column})"
        )


class Lexer:
    def __init__(self, source):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1

    def advance(self, count=1):
        result = self.source[self.pos:self.pos + count]
        for ch in result:
            if ch == "\n":
                self.line += 1
                self.column = 1
            else:
                self.column += 1
        self.pos += count
        return result

    def tokenize(self):
        tokens = []

        while self.pos < len(self.source):
            ch = self.source[self.pos]

            if ch.isspace():
                self.advance()
                continue

            # Однострочный комментарий
            if self.source.startswith("//", self.pos):
                while (
                    self.pos < len(self.source)
                    and self.source[self.pos] != "\n"
                ):
                    self.advance()
                continue

            line, col = self.line, self.column

            if self.source.startswith("([", self.pos):
                self.advance(2)
                tokens.append(("DICT_START", "([", line, col))
                continue

            if self.source.startswith("])", self.pos):
                self.advance(2)
                tokens.append(("DICT_END", "])", line, col))
                continue

            # Строка
            if self.source.startswith('@"', self.pos):
                self.advance(2)
                value = ""

                while self.pos < len(self.source):
                    c = self.source[self.pos]

                    if c == '"':
                        self.advance()
                        break

                    if c == "\\":
                        self.advance()
                        if self.pos >= len(self.source):
                            raise ConfigError(
                                "Незавершённая escape-последовательность",
                                line, col
                            )
                        escaped = self.advance()
                        value += {
                            "n": "\n",
                            "t": "\t",
                            "r": "\r",
                            '"': '"',
                            "\\": "\\"
                        }.get(escaped, escaped)
                    else:
                        value += self.advance()
                else:
                    raise ConfigError("Незакрытая строка", line, col)

                tokens.append(("STRING", value, line, col))
                continue

            # Числа
            if ch.isdigit() or ch == ".":
                match = re.match(
                    r"(?:\d*\.\d+|\d+)",
                    self.source[self.pos:]
                )

                if not match:
                    raise ConfigError("Некорректное число", line, col)

                value = match.group()
                self.advance(len(value))
                tokens.append(("NUMBER", value, line, col))
                continue

            # Имена и ключевые слова
            if ch.isalpha() and ch.isascii():
                match = re.match(
                    r"[A-Za-z]+",
                    self.source[self.pos:]
                )
                value = match.group()
                self.advance(len(value))

                kind = "NAME" if value.isupper() else "WORD"
                tokens.append((kind, value, line, col))
                continue

            # Символы
            symbols = {
                "{": "LBRACE",
                "}": "RBRACE",
                ":": "COLON",
                ",": "COMMA",
                "=": "EQUAL",
                "+": "PLUS",
                "-": "MINUS",
                "*": "STAR"
            }

            if ch in symbols:
                self.advance()
                tokens.append((symbols[ch], ch, line, col))
                continue

            raise ConfigError(
                f"Недопустимый символ: {ch!r}",
                line, col
            )

        tokens.append(("EOF", "", self.line, self.column))
        return tokens


class Parser:
    def __init__(self, source):
        self.tokens = Lexer(source).tokenize()
        self.pos = 0
        self.constants = {}

    @property
    def current(self):
        return self.tokens[self.pos]

    def take(self, kind):
        token = self.current

        if token[0] != kind:
            raise ConfigError(
                f"Ожидалось {kind}, получено {token[1]!r}",
                token[2], token[3]
            )

        self.pos += 1
        return token

    def accept(self, kind):
        if self.current[0] == kind:
            token = self.current
            self.pos += 1
            return token
        return None

    def parse(self):
        # Объявления констант
        while (
            self.current[0] == "WORD"
            and self.current[1] == "let"
        ):
            self.parse_let()

        result = self.parse_value()

        if self.current[0] != "EOF":
            t = self.current
            raise ConfigError(
                "Лишний текст после значения",
                t[2], t[3]
            )

        return result

    def parse_let(self):
        self.take("WORD")
        name = self.take("NAME")
        self.take("EQUAL")

        if name[1] in self.constants:
            raise ConfigError(
                f"Константа {name[1]} уже объявлена",
                name[2], name[3]
            )

        self.constants[name[1]] = self.parse_value()

    def parse_value(self):
        token = self.current

        if token[0] == "NUMBER":
            self.pos += 1
            return (
                float(token[1])
                if "." in token[1]
                else int(token[1])
            )

        if token[0] == "STRING":
            self.pos += 1
            return token[1]

        if token[0] == "DICT_START":
            return self.parse_dict()

        if token[0] == "LBRACE":
            return self.parse_expression()

        if token[0] == "NAME":
            self.pos += 1

            if token[1] not in self.constants:
                raise ConfigError(
                    f"Неизвестная константа {token[1]}",
                    token[2], token[3]
                )

            return self.constants[token[1]]

        raise ConfigError(
            "Ожидалось значение",
            token[2], token[3]
        )

    def parse_dict(self):
        self.take("DICT_START")
        result = {}

        if self.accept("DICT_END"):
            return result

        while True:
            key = self.take("NAME")

            if key[1] in result:
                raise ConfigError(
                    f"Повторяющийся ключ {key[1]}",
                    key[2], key[3]
                )

            self.take("COLON")
            result[key[1]] = self.parse_value()

            if self.accept("DICT_END"):
                return result

            self.take("COMMA")

            if self.accept("DICT_END"):
                return result

    def parse_expression(self):
        self.take("LBRACE")

        token = self.current

        if token[0] not in (
            "WORD", "PLUS", "MINUS", "STAR"
        ):
            raise ConfigError(
                "Ожидалась операция",
                token[2], token[3]
            )

        self.pos += 1
        op = {
            "+": "+",
            "-": "-",
            "*": "*"
        }.get(token[1], token[1].lower())

        # Арифметические операции и max
        if op in ("+", "-", "*", "max"):
            a = self.parse_value()
            b = self.parse_value()
            self.take("RBRACE")

            if not self.is_number(a) or not self.is_number(b):
                raise ConfigError(
                    "Операция принимает только числа",
                    token[2], token[3]
                )

            if op == "+":
                return a + b
            if op == "-":
                return a - b
            if op == "*":
                return a * b
            return max(a, b)

        # ord()
        if op == "ord":
            value = self.parse_value()
            self.take("RBRACE")

            if not isinstance(value, str) or len(value) != 1:
                raise ConfigError(
                    "ord принимает строку из одного символа",
                    token[2], token[3]
                )

            return ord(value)

        raise ConfigError(
            f"Неизвестная операция {op}",
            token[2], token[3]
        )

    @staticmethod
    def is_number(value):
        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
        )


# Преобразование в YAML
def yaml_scalar(value):
    if isinstance(value, bool):
        return "true" if value else "false"

    if value is None:
        return "null"

    if isinstance(value, (int, float)):
        return str(value)

    return json.dumps(value, ensure_ascii=False)


def to_yaml(value, indent=0):
    pad = " " * indent

    if isinstance(value, dict):
        if not value:
            return pad + "{}"

        lines = []

        for key, item in value.items():
            if isinstance(item, dict):
                if item:
                    lines.append(f"{pad}{key}:")
                    lines.append(to_yaml(item, indent + 2))
                else:
                    lines.append(f"{pad}{key}: {{}}")
            elif isinstance(item, list):
                if item:
                    lines.append(f"{pad}{key}:")
                    lines.append(to_yaml(item, indent + 2))
                else:
                    lines.append(f"{pad}{key}: []")
            else:
                lines.append(
                    f"{pad}{key}: {yaml_scalar(item)}"
                )

        return "\n".join(lines)

    if isinstance(value, list):
        lines = []

        for item in value:
            if isinstance(item, (dict, list)):
                lines.append(pad + "-")
                lines.append(to_yaml(item, indent + 2))
            else:
                lines.append(
                    f"{pad}- {yaml_scalar(item)}"
                )

        return "\n".join(lines)

    return pad + yaml_scalar(value)


def translate(source):
    parsed = Parser(source).parse()
    return to_yaml(parsed) + "\n"


def main():
    arg_parser = argparse.ArgumentParser(
        description="Транслятор учебного языка конфигурации в YAML"
    )

    arg_parser.add_argument(
        "--input", "-i",
        required=True,
        help="Путь к входному файлу"
    )

    args = arg_parser.parse_args()

    try:
        source = Path(args.input).read_text(
            encoding="utf-8"
        )

        result = translate(source)
        print(result, end="")

    except ConfigError as error:
        print(
            f"Синтаксическая ошибка: {error}",
            file=sys.stderr
        )
        sys.exit(2)

    except OSError as error:
        print(
            f"Ошибка чтения файла: {error}",
            file=sys.stderr
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
