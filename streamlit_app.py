"""Робоче місце розробника БД: база знань + команда агентів.
 
Запуск: uv run streamlit run streamlit_app.py
"""
 
from html import escape

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from workbench.service import WorkbenchService, build_service
 
MAX_TEAM_RUNS = 10            # захист квоти: запусків команди за сесію
NODE_LABELS = {
    "intake": "Перевірка запиту",
    "retrieve_context": "Пошук контексту в базі знань",
    "data_modeler": "Проєктування схеми БД",
    "format_check": "Перевірка формату",
    "normalization_checker": "Перевірка нормалізації",
    "index_advisor": "Підбір індексів",
    "reviews": "Збирання рецензій",
    "db_reviewer": "Рецензування схеми БД",
    "gate": "Прийняття рішення",
    "publish": "Формування звіту",
    "reject": "Запит відхилено",
}
 
st.set_page_config(page_title="Робоче місце розробника БД", page_icon="🗄️", layout="wide")
 
 
@st.cache_resource
def cached_service() -> WorkbenchService:
    return build_service()
 
 
def get_service() -> WorkbenchService | None:
    if "service" in st.session_state:                 # тести підставляють свій сервіс
        return st.session_state["service"]
    try:
        return cached_service()
    except Exception as exc:                          # немає ключа, індексу чи сховища
        st.error(f"Не вдалося запустити сервіс: {exc}")
        st.info("Перевірте .env (GEMINI_API_KEY, OBSIDIAN_VAULT, CHROMA_PATH) "
                "і виконайте індексацію: uv run python -m kb.indexer")
        return None
 

def show_mermaid(diagram: str) -> None:
    """Відображення ER-діаграми Mermaid."""
    components.html(
        f"""
        <div style="background:white; padding:16px; overflow:auto;">
            <pre class="mermaid">{escape(diagram)}</pre>
        </div>
        <script type="module">
            import mermaid from
                'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';

            mermaid.initialize({{
                startOnLoad: true,
                securityLevel: 'strict'
            }});
        </script>
        """,
        height=500,
        scrolling=True,
    )

 
service = get_service()
if service is None:
    st.stop()
 
state = st.session_state
state.setdefault("messages", [])
state.setdefault("team_runs", 0)
 
tab_ask, tab_team, tab_history = st.tabs(
    ["Питання до бази знань", "Команда агентів", "Історія і метрики"])
 
# ---------------------------------------------------------------- База знань
with tab_ask:
    for message in state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    question = st.chat_input("Запитайте про правила і практики тестування ПЗ")
    if question:
        state.messages.append({"role": "user", "content": question})
        with st.status("Агент шукає в базі знань…", expanded=False) as status:
            def log(event: dict) -> None:
                if event["author"] != "user" and event["text"]:
                    status.write(f"{event['author']}: {event['text'][:80]}")
            answer = service.ask(question, on_event=log)
            status.update(label="Відповідь готова", state="complete")
        sources = "\n".join(f"- [{s['label']}]({s['url']})" for s in answer.sources)
        content = answer.linked_text + (
            f"\n\n**Фрагменти, знайдені агентом:**\n{sources}" if sources else "")
        if answer.invalid_citations:
            content += ("\n\n:warning: Посилання без підтвердження: "
                        + ", ".join(answer.invalid_citations))
        state.messages.append({"role": "assistant", "content": content})
        st.rerun()
 
# ---------------------------------------------------------------- Команда агентів
with tab_team:
    with st.form("team_form"):
        request = st.text_area(
            "Опис вимог до бази даних",
            height=120,
            placeholder=(
                "Спроєктуй базу даних музичного сервісу "
                "для виконавців, альбомів, треків і плейлистів."
            ),
        )

        submitted = st.form_submit_button(
            "Запустити команду",
            disabled=state.team_runs >= MAX_TEAM_RUNS,
        )

    if submitted and request.strip():
        state.team_runs += 1

        with st.status(
            "Команда працює…", expanded=True
        ) as status:

            def show(event: dict) -> None:
                base = event["node"].split("@")[0]

                if base in NODE_LABELS:
                    route = (
                        f" → {event['route']}"
                        if event["route"] else ""
                    )
                    status.write(f"{NODE_LABELS[base]}{route}")

            state.last_run = service.run_team(
                request.strip(),
                on_event=show,
            )

            status.update(
                label="Готово",
                state="complete",
                expanded=False,
            )

    run = state.get("last_run")

    if run:
        cols = st.columns(4)

        cols[0].metric(
            "Чернеток",
            run.result.state.get("drafts", "—"),
        )
        cols[1].metric(
            "Викликів LLM",
            sum(run.result.llm_calls.values()),
        )
        cols[2].metric("Токенів", run.result.tokens)
        cols[3].metric("Час, с", run.result.seconds)

        st.markdown(run.report)

        c1, c2, c3 = st.columns(3)

        c1.download_button(
            "Завантажити звіт .md",
            run.report,
            file_name="database_schema.md",
        )

        if run.sql:
            c2.download_button(
                "Завантажити DDL .sql",
                run.sql,
                file_name="database_schema.sql",
            )

        if run.mermaid:
            c3.download_button(
                "Завантажити ER-діаграму",
                run.mermaid,
                file_name="database_schema.mmd",
            )

            st.subheader("ER-діаграма")
            show_mermaid(run.mermaid)

            with st.expander("Код Mermaid"):
                st.code(run.mermaid, language="text")

        if run.sql:
            with st.expander("DDL-схема бази даних"):
                st.code(run.sql, language="sql")

        st.subheader("Перевірка людиною")

        reviewer = st.text_input("Ваше ім'я")

        confirmed = st.checkbox(
            "Я перевірила схему БД, нормалізацію та індекси",
            key=f"confirmed_{run.run_id}",
        )

        if st.button(
            "Зберегти в Obsidian (Inbox)",
            disabled=not (
                confirmed and reviewer.strip() and run.schema
            ),
        ):
            path = service.save_schema(run, reviewer)

            st.success(
                f"Збережено: {path.name}. "
                "Переіндексуйте базу знань."
            )

        rating = st.feedback(
            "thumbs",
            key=f"rate_{run.run_id}",
        )

        if rating is not None:
            service.rate(
                run.run_id,
                positive=bool(rating),
            )
 
# ---------------------------------------------------------------- Історія
with tab_history:
    summary = service.history.summary()
    cols = st.columns(4)
    cols[0].metric("Запусків", summary["runs"] or 0)
    cols[1].metric("Сер. викликів LLM", round(summary["avg_calls"] or 0, 1))
    cols[2].metric("Сер. час, с", round(summary["avg_seconds"] or 0, 1))
    share = summary["positive_share"]
    cols[3].metric("Позитивних оцінок", "—" if share is None else f"{share:.0%}")
    rows = service.history.list()
    if rows:
        frame = pd.DataFrame(rows)
        st.dataframe(frame, hide_index=True)
        st.download_button("Експорт CSV", frame.to_csv(index=False), file_name="runs.csv")
    else:
        st.caption("Запусків ще немає.")
 
# Бічну панель малюємо останньою, щоб лічильник уже враховував поточний запуск
with st.sidebar:
    st.header("Робоче місце розробника БД")
    st.caption("Етап ЖЦ ПЗ: проєктування")
    st.metric("Запусків команди в сесії", f"{state.team_runs} / {MAX_TEAM_RUNS}",)
    st.caption(f"Сховище Obsidian: " f"{service.vault_name or 'не налаштовано'}")