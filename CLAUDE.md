# csv-splitter

Streamlit-app die een groot CSV-bestand inleest en per waarde in een kolom opsplitst. Doelplatform: Windows, installatie via Scoop. Persoonlijk project, geen cedanl-repo.

## Structuur

- `src/csv_splitter/__init__.py`: entry point `csv-splitter`. Kiest een vrije poort, start Streamlit en opent de browser.
- `src/csv_splitter/__main__.py`: `python -m csv_splitter`, zo start de Scoop-installatie de app.
- `src/csv_splitter/app.py`: het scherm (Streamlit).
- `src/csv_splitter/core.py`: inlezen en splitsen. Leest de CSV in een tijdelijke DuckDB-database (alles als tekst), zet niet-UTF-8 eerst om naar UTF-8, schrijft per waarde een CSV met UTF-8-BOM en puntkomma.
- `src/csv_splitter/dialog.py`: Windows-kiesvenster (Tk) in een apart proces.
- `bucket/csv-splitter.json`: Scoop-manifest. Hangt af van `uv`; `uv tool install` installeert de app in de Scoop-map. Startmenu en commando `csv-splitter` starten `python -m csv_splitter` uit die installatie, niet de `.exe` die uv maakt: beheerde laptops blokkeren die als onbekend programma.
- `tests/data/`: testbestand per codering/scheidingsteken, gemaakt met `tests/make_testdata.py`.

## Draaien en testen

- `uv run csv-splitter` start de app.
- `uv run pytest` draait de tests.
- CI (`.github/workflows/windows.yml`) draait de tests op Windows en installeert de app echt via Scoop.
- `CSV_SPLITTER_PORT` en `CSV_SPLITTER_NO_BROWSER` zijn alleen voor CI.

## Nieuwe versie uitbrengen

1. Verhoog de versie in `pyproject.toml` en in `bucket/csv-splitter.json` (`version`, `url`, `extract_dir`).
2. Merge naar `main`.
3. Tag de merge-commit als `v<versie>` en push de tag. Zonder tag faalt `scoop install` met een 404.
