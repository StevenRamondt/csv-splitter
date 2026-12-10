import codecs
import shutil
from pathlib import Path

import pytest

from csv_splitter.core import Dataset, ReadError, Value, group_by_label, safe_filename_part

DATA = Path(__file__).with_name("data")
CSV_FILES = [
    "utf8_komma.csv",
    "utf8_bom_puntkomma.csv",
    "utf16_tab.csv",
    "cp1252_puntkomma.csv",
    "lege_randen.csv",
    "lege_kolommen.csv",
]


@pytest.fixture
def open_copy(tmp_path):
    opened = []

    def _open(name: str) -> Dataset:
        path = tmp_path / name
        shutil.copy(DATA / name, path)
        ds = Dataset(path)
        opened.append(ds)
        return ds

    yield _open
    for ds in opened:
        ds.close()


@pytest.mark.parametrize("name", CSV_FILES)
def test_reads_every_format(open_copy, name):
    ds = open_copy(name)
    assert [c.name for c in ds.columns] == ["peiljaar", "naam", "bedrag"]
    assert ds.n_rows == 5
    values = {v.value: v.rows for v in ds.values("naam")}
    assert values["José"] == 1 and values["Zoë"] == 1


@pytest.mark.parametrize("name", CSV_FILES)
def test_split_writes_excel_friendly_files(open_copy, name):
    ds = open_copy(name)
    outdir, written = ds.split("peiljaar", {"2023": ["2023"], "leeg": [None]})
    assert outdir.name == f"{Path(name).stem}_gesplitst"
    assert [p.name for p in written] == [
        f"{Path(name).stem}_peiljaar_2023.csv",
        f"{Path(name).stem}_peiljaar_leeg.csv",
    ]
    raw = written[0].read_bytes()
    assert raw.startswith(codecs.BOM_UTF8)
    lines = raw[3:].decode("utf-8").splitlines()
    assert lines == ["peiljaar;naam;bedrag", "2023;José;€ 1,50", "2023;Anna;3"]
    assert written[1].read_bytes()[3:].decode("utf-8").splitlines()[1] == ";Leeg jaar;4"
    assert not list(outdir.glob("*.part"))


def test_values_sorted_numerically_with_empty_last(open_copy):
    ds = open_copy("utf8_komma.csv")
    assert [v.value for v in ds.values("peiljaar")] == ["10", "2023", "2024", None]


def test_too_many_values_returns_none(tmp_path):
    path = tmp_path / "veel.csv"
    path.write_text("id\n" + "\n".join(str(i) for i in range(1500)))
    ds = Dataset(path)
    try:
        assert not ds.columns[0].splittable
        assert ds.values("id") is None
    finally:
        ds.close()


def test_second_split_gets_new_folder(open_copy):
    ds = open_copy("utf8_komma.csv")
    first, _ = ds.split("peiljaar", {"2023": ["2023"]})
    second, _ = ds.split("peiljaar", {"2023": ["2023"]})
    assert second.name == first.name + "_2"


def test_invalid_utf8_later_in_file_falls_back_to_cp1252(tmp_path):
    path = tmp_path / "laat.csv"
    path.write_bytes(b"jaar;naam\n" + b"2023;a\n" * 300_000 + "2024;Zoë\n".encode("cp1252"))
    ds = Dataset(path)
    try:
        assert "Zoë" in [v.value for v in ds.values("naam")]
    finally:
        ds.close()


@pytest.mark.parametrize(
    ("name", "message"),
    [("excel.xlsx", "Excel"), ("leeg.csv", "leeg")],
)
def test_unreadable_files_give_dutch_message(tmp_path, name, message):
    path = tmp_path / name
    shutil.copy(DATA / name, path)
    with pytest.raises(ReadError, match=message):
        Dataset(path)


def test_failed_open_cleans_up_workdir(tmp_path, monkeypatch):
    created = []
    real_mkdtemp = __import__("tempfile").mkdtemp
    monkeypatch.setattr(
        "csv_splitter.core.tempfile.mkdtemp",
        lambda **kw: created.append(real_mkdtemp(**kw)) or created[-1],
    )
    path = tmp_path / "excel.xlsx"
    shutil.copy(DATA / "excel.xlsx", path)
    with pytest.raises(ReadError):
        Dataset(path)
    assert not Path(created[0]).exists()


def test_safe_filename_part():
    assert safe_filename_part('a/b:c*?"<>|. ') == "a_b_c______"
    assert safe_filename_part("...") == "_"


def test_without_header_numbers_columns_and_writes_no_header(open_copy):
    ds = open_copy("zonder_kopregel.csv")
    assert not ds.has_header
    assert [c.name for c in ds.columns] == ["kolom 1", "kolom 2", "kolom 3"]
    assert ds.n_rows == 5
    assert ds.columns[1].examples == ["José", "Zoë", "Anna"]
    _, written = ds.split("kolom 1", {"2023": ["2023"]})
    lines = written[0].read_bytes()[3:].decode("utf-8").splitlines()
    assert lines == ["2023;José;1", "2023;Anna;3"]


def test_header_choice_overrides_guess(tmp_path):
    for name, header, first_column, rows in [
        ("zonder_kopregel.csv", True, "2023", 4),
        ("utf8_bom_puntkomma.csv", False, "kolom 1", 6),
    ]:
        path = tmp_path / name
        shutil.copy(DATA / name, path)
        ds = Dataset(path, header=header)
        try:
            assert ds.has_header is header
            assert ds.columns[0].name == first_column
            assert ds.n_rows == rows
        finally:
            ds.close()


def test_examples_skip_empty_and_duplicates(open_copy):
    ds = open_copy("utf8_komma.csv")
    assert ds.columns[0].examples == ["2023", "2024", "10"]


def test_double_quoted_values_are_unquoted(open_copy):
    ds = open_copy("dubbel_aanhalingstekens.csv")
    assert [c.name for c in ds.columns] == ["peiljaar", "naam", "bedrag"]
    assert [v.value for v in ds.values("peiljaar")] == ["10", "2023", "2024", None]
    _, written = ds.split("peiljaar", {"2023": ["2023"]})
    lines = written[0].read_bytes()[3:].decode("utf-8").splitlines()
    assert lines == ["peiljaar;naam;bedrag", "2023;José;1", "2023;Anna;3"]


def test_quotes_kept_when_not_every_value_is_quoted(tmp_path):
    path = tmp_path / "gemengd.csv"
    path.write_text('code;naam\n"""A""";x\nB;y\n', encoding="utf-8")
    ds = Dataset(path)
    try:
        assert [v.value for v in ds.values("code")] == ['"A"', "B"]
    finally:
        ds.close()


def test_group_by_label_combines_same_names():
    values = [Value("2019", 1), Value("2020", 1), Value("2021", 1), Value(None, 1)]
    labels = ["2019-2020", " 2019-2020 ", "", "leeg"]
    assert group_by_label(values, labels) == {
        "2019-2020": ["2019", "2020"],
        "2021": ["2021"],
        "leeg": [None],
    }


def test_split_group_writes_values_together(open_copy):
    ds = open_copy("utf8_komma.csv")
    _, written = ds.split("peiljaar", {"oud": ["10", "2023"], "rest": ["2024", None]})
    assert [p.name for p in written] == [
        "utf8_komma_peiljaar_oud.csv",
        "utf8_komma_peiljaar_rest.csv",
    ]
    oud = written[0].read_bytes()[3:].decode("utf-8").splitlines()
    rest = written[1].read_bytes()[3:].decode("utf-8").splitlines()
    assert sorted(oud[1:]) == ["10;Tien;5", "2023;Anna;3", "2023;José;€ 1,50"]
    assert sorted(rest[1:]) == ["2024;Zoë;2", ";Leeg jaar;4"]
