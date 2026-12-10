"""Maakt de testbestanden in tests/data. Eenmalig draaien: uv run python tests/make_testdata.py"""

from pathlib import Path

import openpyxl

DATA = Path(__file__).with_name("data")
ROWS = [
    ["peiljaar", "naam", "bedrag"],
    ["2023", "José", "€ 1,50"],
    ["2024", "Zoë", "2"],
    ["2023", "Anna", "3"],
    ["", "Leeg jaar", "4"],
    ["10", "Tien", "5"],
]


def write(name: str, sep: str, encoding: str, rows=ROWS, pre: str = "", post: str = "") -> None:
    text = pre + "".join(sep.join(r) + "\r\n" for r in rows) + post
    (DATA / name).write_bytes(text.encode(encoding))


def main() -> None:
    DATA.mkdir(exist_ok=True)
    write("utf8_komma.csv", ",", "utf-8", [[f'"{c}"' if "," in c else c for c in r] for r in ROWS])
    write("utf8_bom_puntkomma.csv", ";", "utf-8-sig")
    write("utf16_tab.csv", "\t", "utf-16")
    write("cp1252_puntkomma.csv", ";", "cp1252")
    write("lege_randen.csv", ";", "utf-8", pre="\r\n\r\n", post="\r\n\r\n")
    padded = [[""] + r + [""] for r in ROWS]
    write("lege_kolommen.csv", ";", "utf-8", padded, pre="\r\n")
    # Alleen getallen in kolom 1 en 3: DuckDB raadt dan "geen kopregel".
    write(
        "zonder_kopregel.csv",
        ";",
        "utf-8",
        [[r[0], r[1], r[2].replace("€ 1,50", "1")] for r in ROWS[1:]],
    )
    # Waarden dubbel tussen aanhalingstekens, getallen niet.
    quoted = [[f'"""{c}"""' if i != 2 else c for i, c in enumerate(r)] for r in ROWS]
    write(
        "dubbel_aanhalingstekens.csv",
        ",",
        "utf-8",
        [[c.replace("€ 1,50", "1") for c in r] for r in quoted],
    )
    (DATA / "leeg.csv").write_bytes(b"\r\n")
    wb = openpyxl.Workbook()
    for r in ROWS:
        wb.active.append(r)
    wb.save(DATA / "excel.xlsx")


if __name__ == "__main__":
    main()
