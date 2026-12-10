# CSV Splitter

Splitst een CSV-bestand dat te groot is voor Excel in losse bestanden, één per waarde in een kolom. Bijvoorbeeld één bestand per peiljaar.

## Installeren (Windows)

Je hebt [Scoop](https://scoop.sh) nodig. Typ daarna in PowerShell:

```powershell
scoop bucket add csv-splitter https://github.com/StevenRamondt/csv-splitter
```

```powershell
scoop install csv-splitter
```

## Gebruiken

1. Start **CSV Splitter** via het Startmenu, of typ `csv-splitter` in PowerShell. De app opent in je browser.
2. Klik op **Kies CSV-bestand**.
3. Klik op een kolom. Je ziet de waarden en hoeveel rijen elke waarde heeft.
4. Vink de waarden aan die je wilt hebben en klik op **Splitsen**.

De bestanden komen in een map naast het originele bestand. Ze openen direct goed in Excel.

## Bijwerken

```powershell
scoop update csv-splitter
```
