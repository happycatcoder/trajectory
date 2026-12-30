from streamlit.testing.v1 import AppTest


def test_explore(monkeypatch):
    monkeypatch.setenv("TRAJECTORY_MODE", "demo")
    app = AppTest.from_file("../app.py").run(timeout=15)
    assert not app.exception and len(app.expander) == 3
    app.checkbox[0].check().run()
    assert len(app.expander) == 1
    app.radio[0].set_value("Medicine").run()
    assert not app.expander
    app.button[0].click().run()
    assert len(app.expander) == 3
    app.text_input[0].input("hospital").run()
    assert len(app.expander) == 1 and "Health" in app.expander[0].label
    app.segmented_control[0].set_value("Pathways").run()
    assert not app.exception and len(app.selectbox) == 2
    app.selectbox[0].select("Purdue University").run()
    assert len(app.get("progress")) == 3


def test_missing_settings(monkeypatch):
    monkeypatch.setenv("TRAJECTORY_MODE", "supabase")
    monkeypatch.setenv("SUPABASE_URL", "")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "")
    app = AppTest.from_file("../app.py").run(timeout=15)
    assert app.error and not app.expander
