## Brainstorm: csv-splitter

### Beslissingen (locked)

- Python met DuckDB voor lezen en splitsen. Het bestand gaat nooit in zijn geheel in het geheugen.
- Browser-UI met Streamlit. Bestand kiezen via het Windows-kiesvenster, geen upload.
- Alleen Windows. Installatie via Scoop: het manifest hangt af van `uv`, `uv` installeert de app. De gebruiker installeert verder niets.
- Eén openbare repo `StevenRamondt/csv-splitter`. Het Scoop-manifest staat in `bucket/` van dezelfde repo.
- Splitsen op één kolom: één CSV per gekozen waarde. Lege waarden in een eigen bestand `..._leeg.csv`.
- Invoer: CSV in elke codering (UTF-8 met/zonder BOM, UTF-16, Windows-1252), met komma, puntkomma of tab.
- Waarden worden letterlijk overgenomen, geen omzetting naar getal of datum.

### Schermverloop

1. "Kies CSV-bestand" opent het Windows-kiesvenster.
2. Overzicht: bestandsnaam, aantal rijen, alle kolommen met aantal verschillende waarden.
3. Klik op een kolom: waarden met aantal rijen en een vinkje (standaard alles aan). Waarde met meer dan 1.048.576 rijen krijgt "te groot voor Excel". Kolom met meer dan 1000 waarden staat grijs.
4. "Splitsen" schrijft per aangevinkte waarde een CSV naar `<bestandsnaam>_gesplitst/` naast het origineel. Voortgang, daarna knop "Open map".

### Aannames (met confidence)

- Uitvoer UTF-8 met BOM en puntkomma als scheidingsteken, zodat Excel NL het direct goed opent. *Waarschijnlijk.*
- Grens voor "te veel waarden": 1000. *Waarschijnlijk.*
- Bestandsnamen `<origineel>_<kolom>_<waarde>.csv`, tekens die Windows niet toestaat vervangen. *Zeker.*

### Deferred

- Filteren op meerdere kolommen, splitsen op bereiken, Parquet als uitvoer, Mac-versie.
