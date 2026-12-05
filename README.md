# Configuration Language Translator

CLI-транслятор учебного конфигурационного языка в YAML на Python.

## Возможности

- Числа и строки в формате `@"..."`.
- Вложенные словари с ключами в верхнем регистре.
- Комментарии, начинающиеся с `//`.
- Константы через `let NAME = value`.
- Операции `+`, `-`, `*`, `max` и `ord`.
- Сообщения об ошибках с номером строки и столбца.

## Требования

- Python 3.8 или новее.
- Внешние зависимости не требуются.

## Структура проекта

```text
homework/
├── src/
│   ├── errors.py
│   ├── lexer.py
│   ├── parser.py
│   ├── yaml_writer.py
│   └── main.py
├── tests/
│   └── test_translator.py
├── examples/
│   ├── university.conf
│   └── shop.conf
├── run.sh
├── run.bat
├── main.py
└── README.md
```

## Запуск

Из корня репозитория:

```bash
python -m src.main -i examples/university.conf
```

Linux/macOS:

```bash
bash run.sh -i examples/university.conf
```

Windows:

```bat
run.bat -i examples/university.conf
```

Параметр `-i` или `--input` обязателен.

## Синтаксис

Комментарии:

```text
// Это комментарий
```

Строки и числа:

```text
@"Hello, world!"
42
3.14
```

Словари ограничиваются маркерами `([` и `])`; элементы разделяются запятыми:

```text
([
    UNIVERSITY: @"Technical University",
    YEAR: 2026,
    STUDENT: ([
        NAME: @"Alex",
        GROUP: @"CS21"
    ])
])
```

Константы и выражения:

```text
let PRICE = 19.5
let QUANTITY = 4

([
    TOTAL: {* PRICE QUANTITY},
    MAXIMUM: {max 10 20},
    DIFFERENCE: {- 15 5},
    LETTER_CODE: {ord @"A"}
])
```

## Тесты

```bash
python -m unittest discover -v
```

## Лицензия

Учебный проект.
