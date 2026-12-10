import shutil
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parents[1] / "src" / "csv_splitter" / "app.py")
DATA = Path(__file__).with_name("data")


def open_via_path(path: str) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="manual_path").input(path).run()
    at.button[1].click().run()
    return at


def test_opens_file_and_shows_overview(tmp_path):
    path = tmp_path / "data.csv"
    shutil.copy(DATA / "utf8_bom_puntkomma.csv", path)
    at = open_via_path(str(path))
    assert not at.exception
    assert at.subheader[0].value == "data.csv"
    assert any("5 rijen, 3 kolommen" in m.value for m in at.markdown)
    at.session_state.dataset.close()


def test_excel_file_shows_dutch_error(tmp_path):
    path = tmp_path / "data.xlsx"
    shutil.copy(DATA / "excel.xlsx", path)
    at = open_via_path(str(path))
    assert not at.exception
    assert "Excel" in at.error[0].value


def test_missing_file_shows_error():
    at = open_via_path("/bestaat/niet.csv")
    assert "niet gevonden" in at.error[0].value


def test_header_checkbox_reopens_file(tmp_path):
    path = tmp_path / "data.csv"
    shutil.copy(DATA / "zonder_kopregel.csv", path)
    at = open_via_path(str(path))
    assert at.checkbox[0].value is False
    assert any("5 rijen, 3 kolommen" in m.value for m in at.markdown)
    at.checkbox[0].check().run()
    assert not at.exception
    assert at.checkbox[0].value is True
    assert any("4 rijen, 3 kolommen" in m.value for m in at.markdown)
    at.session_state.dataset.close()
