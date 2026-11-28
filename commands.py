COMMANDS = {
    "Файли та каталоги": {
        "ls": {"description": "Показує файли й каталоги.", "flags": ["-l", "-a", "-h"], "default_flags": ["-l", "-h"]},
        "cd": {"description": "Змінює поточний каталог у вебзастосунку.", "flags": [], "default_flags": []},
        "cat": {"description": "Виводить вміст текстового файлу.", "flags": ["-n", "-b"], "default_flags": []},
    },
    "Пошук": {
        "grep": {"description": "Шукає заданий текст у файлі.", "flags": ["-n", "-i", "-w"], "default_flags": ["-n"]},
    },
}

def build_command(name, flags, arguments, current_dir):
    if name not in {"ls", "cat", "grep"}:
        raise ValueError("Ця команда не підтримується.")
    if name == "grep" and len(arguments) != 2:
        raise ValueError("Для grep потрібно вказати текст і файл.")
    group = "Файли та каталоги" if name in {"ls", "cat"} else "Пошук"
    allowed = COMMANDS[group][name]["flags"]
    if any(flag not in allowed for flag in flags):
        raise ValueError("Вибрано непідтримуваний параметр.")
    argv = [name, *flags]
    if name == "ls": argv.append(arguments[0] if arguments else current_dir)
    elif name == "cat": argv.append(arguments[0])
    else: argv.extend(arguments)
    return argv
