from streamlit.testing.v1 import AppTest


def cards(app):
    return [e.proto.body for e in app.get("html") if 'class="programs"' in e.proto.body]


def test_explore(monkeypatch):
    monkeypatch.setenv("TRAJECTORY_MODE", "demo")
    app = AppTest.from_file("../app.py").run(timeout=15)
    assert not app.exception and cards(app)[0].count("<details") == 3
    app.checkbox[0].check().run()
    assert cards(app)[0].count("<details") == 1
    app.radio[0].set_value("Medicine").run()
    assert not cards(app)
    app.button(key="all_domains").click().run()
    assert cards(app)[0].count("<details") == 3
    app.text_input[0].input("hospital").run()
    assert cards(app)[0].count("<details") == 1 and "Health" in cards(app)[0]
    app.segmented_control[0].set_value("Pathways").run()
    assert not app.exception and len(app.selectbox) == 2
    app.selectbox[0].select("Purdue University").run()
    assert len(app.get("progress")) == 3


def test_missing_settings(monkeypatch):
    monkeypatch.setenv("TRAJECTORY_MODE", "supabase")
    monkeypatch.setenv("SUPABASE_URL", "")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "")
    app = AppTest.from_file("../app.py").run(timeout=15)
    assert app.error and not cards(app)


def test_pagination_and_safe_markup(monkeypatch):
    import catalog

    def sample(*_):
        return [
            {
                "name": f"Test {i:02d}",
                "route": "General",
                "provider": "Sample & Co",
                "domains": ["Engineering"],
                "duration": "1 week",
                "requirements": "<b>text</b>",
                "opens": None,
                "deadline": None,
                "website": "https://example.org",
            }
            for i in range(21)
        ]

    monkeypatch.setenv("TRAJECTORY_MODE", "demo")
    monkeypatch.setenv("SUPABASE_URL", "https://example.org")
    monkeypatch.setattr(catalog, "read_rows", sample)
    app = AppTest.from_file("../app.py").run(timeout=15)
    assert cards(app)[0].count("<details") == 20
    assert "&lt;b&gt;text&lt;/b&gt;" in cards(app)[0]
    app.button(key="more_programs").click().run()
    assert cards(app)[0].count("<details") == 21
    app.text_input[0].input("Sample").run()
    assert cards(app)[0].count("<details") == 20


def test_domain_drawer(monkeypatch):
    monkeypatch.setenv("TRAJECTORY_MODE", "demo")
    app = AppTest.from_file("../app.py").run(timeout=15)

    def pick(key):
        app.button(key="menu").click().run()
        app.button(key=f"pick_{key}").click().run()
        assert not app.exception

    pick("Engineering")
    assert app.radio[0].value == "Engineering"
    assert cards(app)[0].count("<details") == 1
    app.segmented_control[0].set_value("Pathways").run()
    app.segmented_control[0].set_value("Explore").run()
    assert app.radio[0].value == "Engineering"
    app.button(key="chip").click().run()
    assert app.radio[0].value is None
    app.checkbox[0].check().run()
    app.text_input[0].input("hospital").run()
    pick("all")
    assert app.text_input[0].value == "" and not app.checkbox[0].value
    assert cards(app)[0].count("<details") == 3
    app.segmented_control[0].set_value("Pathways").run()
    pick("Medicine")
    assert app.segmented_control[0].value == "Explore"
    assert app.radio[0].value == "Medicine"
    assert "Hospital" in cards(app)[0]
