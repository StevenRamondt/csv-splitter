# CSV Splitter

Splitst een CSV-bestand dat te groot is voor Excel in losse bestanden, één per waarde in een kolom. Bijvoorbeeld één bestand per peiljaar.

## Installeren (Windows)

Open PowerShell (gewoon, niet als administrator) en voer deze stappen één voor één uit.

1. Sta scripts toe voor je eigen account (eenmalig):

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

2. Installeer [Scoop](https://scoop.sh) (sla over als je Scoop al hebt):

```powershell
Invoke-RestMethod -Uri https://get.scoop.sh | Invoke-Expression
```

3. Installeer Git (sla over als je Git al hebt):

```powershell
scoop install git
```

4. Voeg de bron van CSV Splitter toe:

```powershell
scoop bucket add csv-splitter https://github.com/StevenRamondt/csv-splitter
```

5. Installeer CSV Splitter:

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
