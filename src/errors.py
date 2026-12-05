"""Translator exceptions."""


class ConfigError(Exception):
    """Syntax error with source coordinates."""

    def __init__(self, message, line, column):
        self.line = line
        self.column = column
        super().__init__(f"{message} (строка {line}, столбец {column})")
