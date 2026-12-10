"""Streamlit-scherm: bestand kiezen, kolom kiezen, waarden aanvinken en samenvoegen, splitsen."""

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


def display(value: Value) -> str:
    return f"({EMPTY_LABEL})" if value.value is None else value.value


def merge(values: list[Value], merged_key: str, pick_key: str, name_key: str) -> None:
    picked = [values[i] for i in sorted(st.session_state[pick_key])]
    name = st.session_state[name_key].strip() or "-".join(
        dict.fromkeys((picked[0].label, picked[-1].label))
    )
    for v in picked:
        st.session_state[merged_key][v.value] = name
    st.session_state[pick_key] = []
    st.session_state[name_key] = ""


def unmerge(merged_key: str, name: str) -> None:
    merged = st.session_state[merged_key]
    for value in [v for v, n in merged.items() if n == name]:
        del merged[value]


def merge_section(values: list[Value], merged_key: str) -> None:
    """Waarden samenvoegen tot één bestand, los van de tabel."""
    merged = st.session_state[merged_key]
    pick_key, name_key = f"{merged_key}_pick", f"{merged_key}_name"
    with st.container(border=True):
        st.markdown("**Minder bestanden maken**")
        st.caption(
            "Elke waarde wordt een eigen bestand. Wil je waarden samen in één bestand, "
            "kies ze hieronder en klik op Samenvoegen. Herhaal dit voor elk bestand."
        )
        free = [i for i, v in enumerate(values) if v.value not in merged]
        picked = st.multiselect(
            "Waarden die samen in één bestand komen",
            free,
            format_func=lambda i: display(values[i]),
            placeholder="Kies waarden",
            key=pick_key,
        )
        st.text_input(
            "Naam van het bestand (mag leeg blijven)",
            key=name_key,
            placeholder="Leeg laten geeft bijvoorbeeld 2013-2016",
        )
        st.button(
            "Samenvoegen",
            on_click=merge,
            args=(values, merged_key, pick_key, name_key),
            disabled=not picked,
        )
        for name in dict.fromkeys(merged.values()):
            members = [display(v) for v in values if merged.get(v.value) == name]
            left, right = st.columns([3, 1], vertical_alignment="center")
            left.markdown(f"**{name}**: {', '.join(members)}")
            right.button(
                "Ongedaan maken",
                key=f"{merged_key}_undo_{name}",
                on_click=unmerge,
                args=(merged_key, name),
            )


def split_section(ds: Dataset, column: str) -> None:
    values = cached_values(ds, column)
    if values is None:
        st.info(
            f"De kolom **{column}** heeft meer dan {fmt(MAX_VALUES)} verschillende waarden. "
            "Kies een kolom met minder waarden."
        )
        return

    st.markdown(f"**Waarden in {column}**")
    version_key = f"version_{column}"
    a, b, _ = st.columns([1, 1, 4])
    for container, label, state in ((a, "Alles aan", True), (b, "Alles uit", False)):
        if container.button(label, key=f"{label}_{column}"):
            st.session_state[f"all_{column}"] = state
            st.session_state[version_key] = st.session_state.get(version_key, 0) + 1
    default = st.session_state.get(f"all_{column}", True)

    merged_key = f"merged_{ds.workdir.name}_{column}"
    merged: dict[str | None, str] = st.session_state.setdefault(merged_key, {})
    labels = [merged.get(v.value, v.label) for v in values]
    table = pd.DataFrame(
        {
            "Splitsen": [default] * len(values),
            "Waarde": [display(v) for v in values],
            "Rijen": [fmt(v.rows) for v in values],
            "Komt in bestand": labels,
        }
    )
    edited = st.data_editor(
        table,
        hide_index=True,
        disabled=["Waarde", "Rijen", "Komt in bestand"],
        width="stretch",
        key=f"values_{ds.workdir.name}_{column}_{st.session_state.get(version_key, 0)}",
    )
    merge_section(values, merged_key)

    kept = [i for i, keep in enumerate(edited["Splitsen"]) if keep]
    groups = group_by_label([values[i] for i in kept], [labels[i] for i in kept])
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
