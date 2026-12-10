"""Streamlit-scherm: bestand kiezen, kolom kiezen, waarden aanvinken en groeperen, splitsen."""

import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

from csv_splitter.core import (
    EMPTY_LABEL,
    EXCEL_MAX_DATA_ROWS,
    MAX_VALUES,
    Dataset,
    ReadError,
    Value,
    group_by_label,
)
from csv_splitter.dialog import choose_file


def fmt(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def open_folder(path: Path) -> None:
    if os.name == "nt":
        os.startfile(path)
    else:
        subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", str(path)])


def open_dataset(raw_path: str, header: bool | None = None) -> None:
    path = Path(raw_path.strip().strip('"'))
    if not path.is_file():
        st.session_state.error = f"Bestand niet gevonden: {path}"
        return
    old = st.session_state.pop("dataset", None)
    if old is not None:
        old.close()
    st.session_state.pop("values_cache", None)
    st.session_state.pop("result", None)
    try:
        with st.spinner("Bestand inlezen. Bij grote bestanden kan dit enkele minuten duren."):
            st.session_state.dataset = Dataset(path, header)
    except ReadError as e:
        st.session_state.error = str(e)
    except Exception:
        st.session_state.error = (
            "Het bestand kon niet gelezen worden. Controleer of het een CSV-bestand is "
            "en of het niet in een ander programma geopend is."
        )


def pick_file() -> None:
    try:
        path = choose_file()
    except Exception:
        st.session_state.error = (
            "Het kiesvenster kon niet geopend worden. Vul het pad naar het bestand hieronder in."
        )
        return
    if path:
        open_dataset(path)


def file_section() -> None:
    st.button("Kies CSV-bestand", type="primary", on_click=pick_file)
    with st.expander("Pad handmatig invoeren"):
        manual = st.text_input("Pad naar het CSV-bestand", key="manual_path")
        st.button("Openen", on_click=lambda: open_dataset(manual), disabled=not manual)
    if error := st.session_state.pop("error", None):
        st.error(error)


def choose_column(ds: Dataset) -> str | None:
    table = pd.DataFrame(
        {
            "Kolom": [c.name for c in ds.columns],
            "Voorbeelden": [", ".join(c.examples) for c in ds.columns],
            "Aantal waarden": [
                fmt(c.approx_distinct) if c.splittable else f"meer dan {fmt(MAX_VALUES)}"
                for c in ds.columns
            ],
        }
    )
    st.markdown("**Kies een kolom**")
    event = st.dataframe(
        table,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        width="stretch",
        key=f"columns_{ds.workdir.name}",
    )
    selected = event.selection.rows
    return ds.columns[selected[0]].name if selected else None


def cached_values(ds: Dataset, column: str) -> list[Value] | None:
    cache = st.session_state.setdefault("values_cache", {})
    if column not in cache:
        with st.spinner("Waarden tellen..."):
            cache[column] = ds.values(column)
    return cache[column]


def split_section(ds: Dataset, column: str) -> None:
    values = cached_values(ds, column)
    if values is None:
        st.info(
            f"De kolom **{column}** heeft meer dan {fmt(MAX_VALUES)} verschillende waarden. "
            "Kies een kolom met minder waarden."
        )
        return

    st.markdown(f"**Waarden in {column}**")
    st.caption("Geef waarden dezelfde naam onder Bestand om ze samen in één bestand te zetten.")
    version_key = f"version_{column}"
    a, b, _ = st.columns([1, 1, 4])
    for container, label, state in ((a, "Alles aan", True), (b, "Alles uit", False)):
        if container.button(label, key=f"{label}_{column}"):
            st.session_state[f"all_{column}"] = state
            st.session_state[version_key] = st.session_state.get(version_key, 0) + 1
    default = st.session_state.get(f"all_{column}", True)

    table = pd.DataFrame(
        {
            "Splitsen": [default] * len(values),
            "Waarde": [f"({EMPTY_LABEL})" if v.value is None else v.value for v in values],
            "Rijen": [fmt(v.rows) for v in values],
            "Bestand": [v.label for v in values],
        }
    )
    edited = st.data_editor(
        table,
        hide_index=True,
        disabled=["Waarde", "Rijen"],
        width="stretch",
        key=f"values_{ds.workdir.name}_{column}_{st.session_state.get(version_key, 0)}",
    )
    kept = [
        (v, name)
        for v, name, keep in zip(values, edited["Bestand"], edited["Splitsen"], strict=True)
        if keep
    ]
    groups = group_by_label([v for v, _ in kept], [str(name or "") for _, name in kept])
    rows = {v.value: v.rows for v in values}
    for name, members in groups.items():
        total = sum(rows[m] for m in members)
        if total > EXCEL_MAX_DATA_ROWS:
            st.warning(f"Bestand **{name}** krijgt {fmt(total)} rijen: te groot voor Excel.")

    label = f"Splitsen in {len(groups)} bestand" + ("" if len(groups) == 1 else "en")
    if st.button(label, type="primary", disabled=not groups):
        bar = st.progress(0.0, text="Bestanden schrijven...")
        try:
            outdir, written = ds.split(
                column,
                groups,
                lambda done, total: bar.progress(
                    done / total, text=f"{done} van {total} bestanden"
                ),
            )
        except OSError:
            bar.empty()
            st.error(
                "Opslaan lukte niet. Controleer of er genoeg schijfruimte is en of je "
                "mag schrijven in de map van het bestand."
            )
            return
        bar.empty()
        st.session_state.result = (column, outdir, len(written))

    result = st.session_state.get("result")
    if result and result[0] == column:
        _, outdir, count = result
        st.success(f"{count} bestand{'' if count == 1 else 'en'} opgeslagen in {outdir}")
        st.button("Open map", on_click=open_folder, args=(outdir,))


def main() -> None:
    st.set_page_config(page_title="CSV Splitter", layout="wide")
    st.title("CSV Splitter")
    st.caption("Splitst een groot CSV-bestand in losse bestanden per waarde in een kolom.")
    file_section()

    ds: Dataset | None = st.session_state.get("dataset")
    if ds is None:
        return
    st.subheader(ds.path.name)
    st.write(f"{fmt(ds.n_rows)} rijen, {len(ds.columns)} kolommen")
    header_key = f"header_{ds.workdir.name}"
    st.checkbox(
        "Eerste regel bevat kolomnamen",
        value=ds.has_header,
        key=header_key,
        on_change=lambda: open_dataset(str(ds.path), st.session_state[header_key]),
        help="Zet dit uit als de eerste regel al gegevens bevat.",
    )
    left, right = st.columns([2, 3], gap="large")
    with left:
        column = choose_column(ds)
    with right:
        if column:
            split_section(ds, column)
        else:
            st.info("Klik links op een kolom om de waarden te zien.")


main()
