"""Сервіс без мережі: підмінні моделі, лексичні ембединги, тимчасові БД."""
 
import pytest
 
 
def test_team_uses_knowledge_base_context(service):
    events = []
    run = service.run_team(
        "Спроєктуй базу даних для зберігання інформації про студентів та кафедри.",
        on_event=events.append)
    assert run.schema["title"] == "База даних університету"
    assert run.sql.startswith("CREATE TABLE")
    assert run.result.state["kb_context"].startswith(("<fragment", "NOT_FOUND"))
    assert any(e["node"].startswith("retrieve_context") for e in events)
    assert service.history.get(run.run_id)["stop_reason"] == "approved"
 
 
def test_ask_returns_verified_sources(service):
    answer = service.ask("Як обчислюється щільність дефектів?")
    labels = [s["label"] for s in answer.sources]
    assert answer.text.endswith("[[Щільність дефектів#Ключові положення]].")
    assert answer.invalid_citations == []
    assert any(label.startswith("Щільність дефектів#") for label in labels)
    assert answer.sources[0]["url"].startswith("obsidian://open?vault=test-vault&file=")
 
 
def test_save_story_requires_reviewer(service):
    run = service.run_team("Спроєктуй базу даних для зберігання інформації про студентів та кафедри.")
    with pytest.raises(ValueError):
        service.save_schema(run, reviewer=" ")
    path = service.save_schema(run, reviewer="Іваненко")
    assert path.parent.name == "Inbox"
    assert "approved_by: 'Іваненко'" in path.read_text(encoding="utf-8")

