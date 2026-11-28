from pathlib import Path
import streamlit as st
from commands import COMMANDS, build_command
from executor import execute_command, save_history, load_history
from ai_functions import analyze_output

st.set_page_config(page_title="BASH WEB GUI", page_icon="🐧", layout="wide")
st.title("🐧 BASH WEB GUI")
st.write("Виконуйте основні команди Linux за допомогою зручного вебінтерфейсу.")

if "current_dir" not in st.session_state:
    st.session_state.current_dir = str(Path.home())
if "last_result" not in st.session_state:
    st.session_state.last_result = None

with st.sidebar:
    st.header("Робоча директорія")
    st.code(st.session_state.current_dir)
    new_dir = st.text_input("Перейти до каталогу", st.session_state.current_dir)
    if st.button("Відкрити каталог"):
        p = Path(new_dir).expanduser()
        if p.is_dir():
            st.session_state.current_dir = str(p.resolve())
            st.rerun()
        else:
            st.error("Вказаний каталог не існує.")
    st.caption("Команда cd змінює каталог у межах цього вебзастосунку.")

st.subheader("1. Вибір команди")
category = st.selectbox("Категорія", list(COMMANDS))
name = st.selectbox("Команда", list(COMMANDS[category]))
info = COMMANDS[category][name]
st.info(info["description"])
flags = st.multiselect("Параметри команди", info["flags"], default=info["default_flags"])
args = []

if name == "grep":
    pattern = st.text_input("Текст для пошуку")
    filename = st.text_input("Файл для пошуку")
    if pattern: args.append(pattern)
    if filename: args.append(filename)
elif name == "cat":
    filename = st.text_input("Файл для перегляду")
    if filename: args.append(filename)
elif name == "ls":
    target = st.text_input("Каталог (порожнє поле — поточний каталог)")
    if target.strip(): args.append(target)
elif name == "cd":
    args.append(st.text_input("Шлях до каталогу", str(Path.home())))

st.subheader("2. Виконання")
if st.button("▶ Виконати команду", type="primary"):
    if name in ("grep", "cat") and not args:
        st.warning("Заповни необхідні поля.")
    elif name == "grep" and len(args) < 2:
        st.warning("Для grep потрібно вказати текст і файл.")
    elif name == "cd":
        target = Path(args[0]).expanduser()
        if not target.is_absolute(): target = Path(st.session_state.current_dir) / target
        if target.is_dir():
            st.session_state.current_dir = str(target.resolve())
            st.success(f"Поточний каталог: {st.session_state.current_dir}")
            st.session_state.last_result = {"command": f"cd {args[0]}", "stdout": str(target.resolve()), "stderr": "", "returncode": 0}
        else:
            st.error("Каталог не знайдено.")
    else:
        try:
            argv = build_command(name, flags, args, st.session_state.current_dir)
            result = execute_command(argv, st.session_state.current_dir)
            st.session_state.last_result = {"command": " ".join(argv), **result}
            save_history(st.session_state.last_result)
        except Exception as e:
            st.error(f"Помилка виконання: {e}")

if st.session_state.last_result:
    result = st.session_state.last_result
    st.divider()
    st.subheader("3. Результат виконання")
    st.caption(f"Команда: {result['command']}")
    st.code(result["stdout"] or "Команда не повернула текстового результату.")
    if result["stderr"]: st.error(result["stderr"])
    st.caption(f"Код завершення: {result['returncode']}")
    st.subheader("4. AI-аналіз результату")
    if st.button("Пояснити результат за допомогою AI"):
        with st.spinner("AI аналізує результат..."):
            answer = analyze_output(result)
        st.markdown(answer or "AI-аналіз недоступний. Перевір OPENROUTER_API_KEY у файлі .env.")

with st.expander("Історія виконання команд"):
    history = load_history()
    if not history:
        st.write("Історія поки порожня.")
    for item in reversed(history[-20:]):
        st.markdown(f"**{item['command']}**")
        st.caption(f"Код завершення: {item['returncode']}")
        st.code(item["stdout"] or "(порожній результат)")
