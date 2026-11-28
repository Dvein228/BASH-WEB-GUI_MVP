import streamlit as st
from commands import COMMANDS
from executor import execute_command, resolve_directory, get_agent_info, save_history, load_history
from ai_functions import analyze_output

st.set_page_config(page_title="BASH WEB GUI", page_icon="🐧", layout="wide")
st.title("🐧 BASH WEB GUI")
st.write("Виконуйте основні команди Linux за допомогою зручного вебінтерфейсу.")

for key, default in {"agent_url": "", "agent_token": "", "current_dir": None, "last_result": None}.items():
    if key not in st.session_state:
        st.session_state[key] = default

with st.sidebar:
    st.header("Підключення до Local Agent")
    st.caption("Запустіть Agent і Cloudflare Tunnel на своєму комп'ютері.")
    st.text_input("Адреса тунелю", key="agent_url", placeholder="https://....trycloudflare.com")
    st.text_input("Токен Agent", key="agent_token", type="password")
    if st.button("Перевірити з'єднання"):
        try:
            info = get_agent_info(st.session_state.agent_url, st.session_state.agent_token)
            st.session_state.current_dir = info["home"]
            st.success("Local Agent підключено.")
        except Exception as error:
            st.error(f"Не вдалося підключитися: {error}")

    st.divider()
    st.header("Робоча директорія")
    if st.session_state.current_dir:
        st.code(st.session_state.current_dir)
    new_dir = st.text_input("Перейти до каталогу", st.session_state.current_dir or "")
    if st.button("Відкрити каталог"):
        try:
            st.session_state.current_dir = resolve_directory(
                st.session_state.agent_url, st.session_state.agent_token,
                new_dir, st.session_state.current_dir or "",
            )
            st.success(f"Поточний каталог: {st.session_state.current_dir}")
        except Exception as error:
            st.error(f"Не вдалося відкрити каталог: {error}")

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
    args.append(st.text_input("Шлях до каталогу", st.session_state.current_dir or ""))

st.subheader("2. Виконання")
if st.button("▶ Виконати команду", type="primary"):
    if not st.session_state.agent_url or not st.session_state.agent_token:
        st.warning("Спочатку вкажіть адресу тунелю та токен Local Agent.")
    elif not st.session_state.current_dir:
        st.warning("Спочатку підключіть Local Agent.")
    elif name in ("grep", "cat") and not args:
        st.warning("Заповніть необхідні поля.")
    elif name == "grep" and len(args) < 2:
        st.warning("Для grep потрібно вказати текст і файл.")
    else:
        try:
            if name == "cd":
                new_path = resolve_directory(
                    st.session_state.agent_url, st.session_state.agent_token,
                    args[0], st.session_state.current_dir,
                )
                st.session_state.current_dir = new_path
                result = {"command": f"cd {args[0]}", "stdout": new_path, "stderr": "", "returncode": 0}
            else:
                result = execute_command(
                    st.session_state.agent_url, st.session_state.agent_token,
                    name, flags, args, st.session_state.current_dir,
                )
            st.session_state.last_result = result
            save_history(result)
        except Exception as error:
            st.error(f"Помилка виконання: {error}")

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
        st.markdown(answer or "AI-аналіз недоступний. Перевірте OPENROUTER_API_KEY у секретах Streamlit.")

with st.expander("Історія виконання команд"):
    history = load_history()
    if not history:
        st.write("Історія поки порожня.")
    for item in reversed(history[-20:]):
        st.markdown(f"**{item['command']}**")
        st.caption(f"Код завершення: {item['returncode']}")
        st.code(item["stdout"] or "(порожній результат)")
