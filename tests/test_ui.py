from streamlit.testing.v1 import AppTest
from pathlib import Path

def test_dashboard_and_demo_generation(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_PATH', str(tmp_path / 'ui.db'))
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / 'app.py').run(timeout=30)
    assert not app.exception
    next(x for x in app.text_area if x.label == 'Review Text').set_value('Good Staff')
    next(x for x in app.button if x.label == 'Analyze and generate').click()
    app.run(timeout=30)
    assert not app.exception
    assert any('Saved successfully' in s.value for s in app.success)
