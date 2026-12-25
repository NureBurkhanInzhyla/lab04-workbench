from workbench.storage import HistoryStore


def test_history_store(tmp_path):
    history = HistoryStore(tmp_path / "history.db")

    run_id = history.add(
        kind="team",
        input_text="Проєктування бази даних",
        output="Схема бази даних",
        llm_calls=4,
        tokens=100,
        seconds=2.0,
        stop_reason="approved",
    )

    history.rate(run_id, 1)

    assert history.get(run_id)["rating"] == 1
    assert len(history.list()) == 1
    assert history.summary()["runs"] == 1
    assert history.summary()["avg_calls"] == 4
    assert history.summary()["positive_share"] == 1.0