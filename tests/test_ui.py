"""Тести інтерфейсу Streamlit без браузера (streamlit.testing.v1.AppTest)."""
 
from streamlit.testing.v1 import AppTest
 
 
def start(service) -> AppTest:
    at = AppTest.from_file("../streamlit_app.py", default_timeout=60)
    at.session_state["service"] = service          # підмінний сервіс замість Gemini
    return at.run()
 
 
def test_three_tabs_and_no_errors(service):
    at = start(service)
    assert not at.exception
    assert [t.label for t in at.tabs] == [
        "Питання до бази знань", "Команда агентів", "Історія і метрики"]
 
 
def test_chat_answer_with_sources(service):
    at = start(service)
    at.chat_input[0].set_value("Як обчислюється щільність дефектів?").run()
    assistant = [m for m in at.chat_message if m.name == "assistant"]
    text = assistant[-1].markdown[0].value
    assert "[Щільність дефектів#Ключові положення](obsidian://open?vault=test-vault" in text
    assert "Фрагменти, знайдені агентом" in text
 
 
def test_team_run_and_human_approval(service):
    at = start(service)
    at.text_area[0].input("Спроєктуй базу даних для зберігання інформації про студентів та кафедри.")
    at.button[0].click().run()
    assert any("База даних університету" in md.value for md in at.markdown)
    save = next(b for b in at.button if b.label == "Зберегти в Obsidian (Inbox)")
    assert save.disabled
    at.text_input[0].input("Іваненко")
    at.checkbox[0].check().run()
    next(b for b in at.button if b.label == "Зберегти в Obsidian (Inbox)").click().run()
    assert any("Збережено" in s.value for s in at.success)
    assert list((service.vault / "Inbox").glob("*.md"))
 
 
def test_missing_configuration_is_reported(monkeypatch):
    monkeypatch.setenv("OBSIDIAN_VAULT", "/nonexistent/test-vault")
    at = AppTest.from_file("../streamlit_app.py", default_timeout=60).run()
    assert not at.exception
    assert "Не вдалося запустити сервіс" in at.error[0].value

