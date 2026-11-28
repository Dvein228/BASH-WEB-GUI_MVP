COMMANDS = {
    "Файли та каталоги": {
        "ls": {"description": "Показує файли й каталоги.", "flags": ["-l", "-a", "-h"], "default_flags": ["-l", "-h"]},
        "cd": {"description": "Змінює робочий каталог на комп'ютері користувача.", "flags": [], "default_flags": []},
        "cat": {"description": "Виводить вміст текстового файлу.", "flags": ["-n", "-b"], "default_flags": []},
    },
    "Пошук": {
        "grep": {"description": "Шукає заданий текст у файлі.", "flags": ["-n", "-i", "-w"], "default_flags": ["-n"]},
    },
}
