"""CLI entry point for the configuration translator."""

import argparse
import sys
from pathlib import Path

from .errors import ConfigError
from .parser import Parser
from .yaml_writer import to_yaml


def translate(source):
    """Translate configuration source into YAML."""
    return to_yaml(Parser(source).parse()) + "\n"


def build_argument_parser():
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description="Транслятор учебного языка конфигурации в YAML"
    )
    parser.add_argument(
        "--input", "-i", required=True, help="Путь к входному файлу"
    )
    return parser


def run(input_path):
    """Read and translate the requested file."""
    source = Path(input_path).read_text(encoding="utf-8")
    return translate(source)


def main():
    """Execute the CLI and return its process status."""
    args = build_argument_parser().parse_args()
    try:
        print(run(args.input), end="")
    except ConfigError as error:
        print(f"Синтаксическая ошибка: {error}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"Ошибка чтения файла: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
