# CSV Splitter

Splitst een CSV-bestand dat te groot is voor Excel in losse bestanden, één per waarde in een kolom. Bijvoorbeeld één bestand per peiljaar.

## Installeren (Windows)

Je doet dit één keer. Het duurt een paar minuten.

1. Open **PowerShell**: klik op Start, typ `PowerShell` en druk op Enter. Er opent een blauw of zwart venster.
2. Kopieer hieronder steeds één regel, plak die in het venster (rechtermuisknop) en druk op Enter. Wacht tot het venster klaar is voor je de volgende plakt.

Scripts toestaan voor je eigen account:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Scoop installeren, het programma dat CSV Splitter installeert (sla over als je Scoop al hebt):

```powershell
Invoke-RestMethod -Uri https://get.scoop.sh | Invoke-Expression
```

Git installeren (sla over als je Git al hebt):

```powershell
scoop install git
```

De bron van CSV Splitter toevoegen:

```powershell
scoop bucket add csv-splitter https://github.com/StevenRamondt/csv-splitter
```

CSV Splitter installeren:

```powershell
scoop install csv-splitter
```

Je ziet `'csv-splitter' (...) was installed successfully!`. Je kunt PowerShell nu sluiten.

## Starten

1. Klik op Start en typ `CSV Splitter`. Klik op de app.
2. Er opent een zwart venster en daarna de app in je browser. Laat het zwarte venster open zolang je de app gebruikt. Sluit het als je klaar bent.

Of via PowerShell: open PowerShell, plak deze regel en druk op Enter. Laat het venster open zolang je de app gebruikt.

```powershell
csv-splitter
```

## Gebruiken

1. Klik op **Kies CSV-bestand**.
2. Klik links op een kolom. Rechts zie je de waarden en hoeveel rijen elke waarde heeft.
3. Vink uit wat je niet wilt hebben.
4. Klik op **Splitsen**.

De bestanden komen in een map naast het originele bestand. Ze openen direct goed in Excel.

**Kolommen heten kolom 1, kolom 2, ...?** Het bestand heeft dan geen regel met kolomnamen. Herken de kolom aan de voorbeelden ernaast. Staat er toch een regel met kolomnamen boven, zet dan het vinkje **Eerste regel bevat kolomnamen** aan.

**Minder bestanden?** Kies in het blok **Minder bestanden maken** de waarden die samen in één bestand moeten, bijvoorbeeld 2013 tot en met 2016, en klik op **Samenvoegen**. Herhaal dit voor elk bestand dat je wilt.

## Bijwerken

Open PowerShell en plak deze twee regels één voor één:

```powershell
scoop update
```

```powershell
scoop update csv-splitter
```
