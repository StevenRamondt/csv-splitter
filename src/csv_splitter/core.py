"""CSV inlezen in een tijdelijke DuckDB-database en per kolomwaarde opsplitsen."""

import codecs
import re
import shutil
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import duckdb

MAX_VALUES = 1000
EXCEL_MAX_DATA_ROWS = 1_048_575  # Excel-maximum van 1.048.576 rijen min de kopregel
WORK_PREFIX = "csv-splitter-"
SAMPLE_BYTES = 1 << 20
COPY_CHUNK = 1 << 22
EMPTY_LABEL = "leeg"
EXAMPLE_ROWS = 1000
EXAMPLES_PER_COLUMN = 3
GENERATED_COLUMN = re.compile(r"column(\d+)")
UNSAFE_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class ReadError(Exception):
    """Fout met een Nederlandse melding voor de gebruiker."""


@dataclass
class Column:
    name: str
    approx_distinct: int
    examples: list[str]

    @property
    def splittable(self) -> bool:
        return self.approx_distinct <= MAX_VALUES


@dataclass
class Value:
    value: str | None
    rows: int

    @property
    def label(self) -> str:
        return EMPTY_LABEL if self.value is None else self.value


def group_by_label(values: list[Value], labels: list[str]) -> dict[str, list[str | None]]:
    """Waarden met dezelfde bestandsnaam komen samen; een lege naam valt terug op de waarde."""
    groups: dict[str, list[str | None]] = {}
    for value, label in zip(values, labels, strict=True):
        groups.setdefault(label.strip() or value.label, []).append(value.value)
    return groups


def quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def is_quoted(text: str) -> bool:
    return len(text) >= 2 and text.startswith('"') and text.endswith('"')


def detect_encoding(path: Path) -> str:
    """Bepaal de codering aan de hand van de inhoud, niet de bestandsnaam."""
    with path.open("rb") as f:
        head = f.read(SAMPLE_BYTES)
    if not head.strip():
        raise ReadError("Het bestand is leeg.")
    if head.startswith(b"PK\x03\x04") or head.startswith(b"\xd0\xcf\x11\xe0"):
        raise ReadError(
            "Dit is een Excel- of Numbers-bestand, geen CSV. "
            "Open het in Excel, sla het op als CSV en kies het opnieuw."
        )
    if head.startswith(codecs.BOM_UTF8):
        return "utf-8"
    if head.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return "utf-16"
    if head[1::2].count(0) > len(head) // 4:
        return "utf-16-le"
    if head[0::2].count(0) > len(head) // 4:
        return "utf-16-be"
    if b"\x00" in head:
        raise ReadError("Dit lijkt geen tekstbestand. Kies een CSV-bestand.")
    try:
        codecs.getincrementaldecoder("utf-8")().decode(head, final=False)
    except UnicodeDecodeError:
        return "cp1252"
    return "utf-8"


def transcode_to_utf8(source: Path, encoding: str, target: Path) -> None:
    with (
        source.open(encoding=encoding, errors="replace", newline="") as src,
        target.open("w", encoding="utf-8", newline="") as dst,
    ):
        shutil.copyfileobj(src, dst, COPY_CHUNK)


def safe_filename_part(text: str, max_len: int = 60) -> str:
    cleaned = UNSAFE_FILENAME_CHARS.sub("_", text).strip(" .")
    return cleaned[:max_len] or "_"


def unique_dir(path: Path) -> Path:
    candidate, n = path, 2
    while candidate.exists():
        candidate = path.with_name(f"{path.name}_{n}")
        n += 1
    return candidate


def purge_stale_workdirs() -> None:
    """Ruim tijdelijke mappen op van eerdere sessies die niet netjes zijn afgesloten."""
    for old in Path(tempfile.gettempdir()).glob(f"{WORK_PREFIX}*"):
        shutil.rmtree(old, ignore_errors=True)


class Dataset:
    """Een ingelezen CSV-bestand, opgeslagen in een tijdelijke DuckDB-database."""

    def __init__(self, path: Path, header: bool | None = None):
        """header=None laat DuckDB raden of de eerste regel kolomnamen bevat."""
        self.path = path
        self.header = header
        self.workdir = Path(tempfile.mkdtemp(prefix=WORK_PREFIX))
        try:
            self.con = duckdb.connect(str(self.workdir / "data.duckdb"))
            self.con.execute("SET temp_directory = ?", [str(self.workdir / "tmp")])
            self._load()
            self.n_rows = self.con.execute("SELECT count(*) FROM data").fetchone()[0]
            self.columns = self._column_stats()
        except BaseException:
            self.close()
            raise

    def _load(self) -> None:
        encoding = detect_encoding(self.path)
        source = self.path
        if encoding != "utf-8":
            source = self._transcode(encoding)
        try:
            self._import(source)
        except duckdb.InvalidInputException as e:
            # Een UTF-8-begin kan later toch Windows-1252 blijken te zijn.
            if encoding != "utf-8" or "unicode" not in str(e).lower():
                raise ReadError(
                    "Het bestand kon niet als CSV gelezen worden. Controleer of het een "
                    "tabel is met op elke regel hetzelfde aantal kolommen."
                ) from e
            self._import(self._transcode("cp1252"))
        self._drop_empty_padding_columns()
        self.has_header = not all(GENERATED_COLUMN.fullmatch(n) for n in self._names())
        if self.has_header:
            self._unquote_names()
        else:
            self._number_columns()
        self._unquote_values()

    def _transcode(self, encoding: str) -> Path:
        target = self.workdir / "invoer.csv"
        transcode_to_utf8(self.path, encoding, target)
        return target

    def _import(self, source: Path) -> None:
        header = "" if self.header is None else f", header = {str(self.header).lower()}"
        self.con.execute(
            "CREATE OR REPLACE TABLE data AS "
            f"SELECT * FROM read_csv(?, all_varchar = true{header})",
            [str(source)],
        )

    def _names(self) -> list[str]:
        return [r[0] for r in self.con.execute("DESCRIBE data").fetchall()]

    def _drop_empty_padding_columns(self) -> None:
        names = self._names()
        padding = [n for n in names if GENERATED_COLUMN.fullmatch(n)]
        if not padding:
            return
        counts = self.con.execute(
            "SELECT " + ", ".join(f"count({quote_ident(n)})" for n in padding) + " FROM data"
        ).fetchone()
        for name, count in zip(padding, counts, strict=True):
            if count == 0:
                self.con.execute(f"ALTER TABLE data DROP COLUMN {quote_ident(name)}")

    def _number_columns(self) -> None:
        """Zonder kopregel: column00, column01 wordt kolom 1, kolom 2 (positie in het bestand)."""
        for name in self._names():
            number = int(GENERATED_COLUMN.fullmatch(name).group(1)) + 1
            self.con.execute(
                f"ALTER TABLE data RENAME COLUMN {quote_ident(name)} TO "
                f"{quote_ident(f'kolom {number}')}"
            )

    def _unquote_names(self) -> None:
        for name in self._names():
            if is_quoted(name):
                self.con.execute(
                    f"ALTER TABLE data RENAME COLUMN {quote_ident(name)} TO "
                    f"{quote_ident(name[1:-1])}"
                )

    def _unquote_values(self) -> None:
        """Haal aanhalingstekens weg uit kolommen waarin elke waarde tussen "..." staat.

        Sommige exports zetten waarden dubbel tussen aanhalingstekens. Na het inlezen
        blijft dan "Totaal" over in plaats van Totaal.
        """
        names = self._names()
        checks = self.con.execute(
            "SELECT "
            + ", ".join(f"bool_and({quote_ident(n)} LIKE '\"%\"')" for n in names)
            + " FROM data"
        ).fetchone()
        if not any(checks):
            return
        columns = [
            f"nullif({quote_ident(n)}[2:-2], '') AS {quote_ident(n)}" if strip else quote_ident(n)
            for n, strip in zip(names, checks, strict=True)
        ]
        self.con.execute(f"CREATE OR REPLACE TABLE data AS SELECT {', '.join(columns)} FROM data")

    def _column_stats(self) -> list[Column]:
        names = self._names()
        counts = self.con.execute(
            "SELECT "
            + ", ".join(f"approx_count_distinct({quote_ident(n)})" for n in names)
            + " FROM data"
        ).fetchone()
        sample = self.con.execute(f"SELECT * FROM data LIMIT {EXAMPLE_ROWS}").fetchall()
        examples = [
            list(dict.fromkeys(v for v in col if v is not None))[:EXAMPLES_PER_COLUMN]
            for col in zip(*sample, strict=True)
        ] or [[] for _ in names]
        return [Column(*c) for c in zip(names, counts, examples, strict=True)]

    def values(self, column: str) -> list[Value] | None:
        """Waarden met aantal rijen; None als de kolom meer dan MAX_VALUES waarden heeft."""
        col = quote_ident(column)
        rows = self.con.execute(
            f"SELECT v, n FROM (SELECT {col} AS v, count(*) AS n FROM data GROUP BY {col}) "
            f"ORDER BY try_cast(v AS DOUBLE) NULLS LAST, v NULLS LAST "
            f"LIMIT {MAX_VALUES + 1}"
        ).fetchall()
        if len(rows) > MAX_VALUES:
            return None
        return [Value(v, n) for v, n in rows]

    def split(
        self,
        column: str,
        groups: dict[str, list[str | None]],
        progress: Callable[[int, int], None] = lambda done, total: None,
    ) -> tuple[Path, list[Path]]:
        """Schrijf per groep een CSV (UTF-8 met BOM, puntkomma) naast het origineel.

        groups koppelt een naam voor het bestand aan de waarden die erin komen.
        Zonder kopregel in de invoer krijgt de uitvoer ook geen kopregel.
        """
        outdir = unique_dir(self.path.with_name(f"{self.path.stem}_gesplitst"))
        outdir.mkdir()
        col = quote_ident(column)
        header = str(self.has_header).lower()
        written: list[Path] = []
        used: set[str] = set()
        for i, (label, values) in enumerate(groups.items()):
            stem = "_".join(safe_filename_part(p) for p in (self.path.stem, column, label))
            name, n = stem, 2
            while name.lower() in used:
                name, n = f"{stem}_{n}", n + 1
            used.add(name.lower())
            target = outdir / f"{name}.csv"
            part = outdir / f"{name}.part"
            params = [v for v in values if v is not None]
            conditions = [f"{col} IN ({', '.join('?' * len(params))})"] if params else []
            if None in values:
                conditions.append(f"{col} IS NULL")
            query = f"SELECT * FROM data WHERE {' OR '.join(conditions)}"
            self.con.execute(
                f"COPY ({query}) TO ? (FORMAT csv, HEADER {header}, DELIMITER ';')",
                [*params, str(part)],
            )
            with target.open("wb") as dst, part.open("rb") as src:
                dst.write(codecs.BOM_UTF8)
                shutil.copyfileobj(src, dst, COPY_CHUNK)
            part.unlink()
            written.append(target)
            progress(i + 1, len(groups))
        return outdir, written

    def close(self) -> None:
        con = getattr(self, "con", None)
        if con is not None:
            con.close()
        shutil.rmtree(self.workdir, ignore_errors=True)
