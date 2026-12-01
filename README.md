# Zadanie 2 – Python | CNC Analýza & Náklady (Rostyslav Makhlai)

Desktopová aplikácia v jazyku Python (`Tkinter` + `Matplotlib` + `NumPy`) s tmavým priemyselným dizajnom, vytvorená podľa požiadaviek zadania **Zadanie 2 – Python** a inžinierskych vzorcov z aplikácie Mendix pre **Rostyslavy Makhlai**.

## Implementované vzorce z Mendixu

1. **Rezná sila pri obrábaní ($F_c$)**
   - Vzorec z Mendixu: `$Vypocet1/SirkaZaberu * $Vypocet1/HrubkaTriesky * $Vypocet1/ReznyOdpor`
   - Matematický zápis: `Fc = b · h · kc [N]`
   - Generované pole: náhodná šírka záberu `SirkaZaberu` `[mm]` (predvolene `1.0 – 12.0 mm`) pri zvolenej hrúbke triesky `h` `[mm]` (predvolene `0.25 mm`) a mernom reznom odpore `kc` `[N/mm²]` (predvolene `1800 N/mm²` alebo výber z predvolieb materiálov).

2. **Náklady na prevádzku stroja s DPH**
   - Vzorec z Mendixu: `$Vypocet2/VykonStroja * $Vypocet2/CasPrevadzky * $Vypocet2/CenaZaKwh * 1.20`
   - Matematický zápis: `Náklady = P · t · cena · 1.20 [€]`
   - Generované pole: náhodný čas prevádzky `CasPrevadzky` `[h]` (predvolene `0.5 – 24.0 h`) pri zvolenom príkone stroja `P` `[kW]` (predvolene `15.0 kW` alebo výber z predvolieb strojov) a cene za kWh `[€/kWh]` (predvolene `0.22 €/kWh`) vrátane 20 % DPH.

## Splnenie požiadaviek zadania (body 1–5)

1. **Pole vstupných hodnôt** – Generátor vytvára pole s minimálne 50 náhodnými hodnotami (predvolene `60`, používateľ môže zadať ľubovoľný počet `>= 50` aj vlastný interval `Min` a `Max`).
2. **Práca s poľom hodnôt** – Aplikácia ponúka viacero operácií nad poľom:
   - zoradenie vzostupne (`Zoradiť ↑`) a zostupne (`Zoradiť ↓`),
   - otočenie poradia (`Otočiť poradie`),
   - náhodné premiešanie (`Premiešať`),
   - filtrovanie tabuľky (`Všetky`, `Nad priemerom`, `Pod priemerom`, `Top 10 max`, `Top 10 min`),
   - štatistický KPI prehľad (`Počet`, `Minimum`, `Maximum`, `Priemer`, `Medián`, `Rozpätie`, `Súčet`).
3. **Výpočet** – Nad celým poľom vstupných hodnôt sa vypočíta vybraný vzorec z Mendixu s možnosťou okamžitého prepočtu po zmene parametrov alebo predvoľby materiálu/stroja.
4. **Graf a GUI** – Porovnávací graf v `Matplotlib` vykresľuje súčasne pôvodné aj vypočítané hodnoty v jednom grafe (3 režimy: `Čiara + plocha`, `Stĺpce + čiara`, `Body + trend` s lineárnym trendom cez `NumPy`, prepínateľné dve osi Y / spoločná os Y, priemerné čiary). Rozhranie v `Tkinter` obsahuje ovládacie tlačidlá, vstupné polia, popisy, rýchlu kalkulačku pre ľubovoľné číslo aj samostatnú 3-premennú kalkulačku s históriou výpočtov.
5. **Kompilácia** – Aplikácia sa kompiluje cez `PyInstaller` do samostatného spustiteľného súboru `dist\Rostyslav_Makhlai_Zadanie2.exe`, ktorý funguje aj na počítači bez nainštalovaného Pythonu.

## Rozšírená funkcionalita navyše

- Predvoľby materiálov (`Oceľ konštrukčná`, `Nerezová oceľ`, `Sivá liatina`, `Hliníková zliatina`, `Mosadz / bronz`) a CNC strojov (`CNC sústruh`, `5-osová CNC frézka`, `Stojanová vŕtačka`, `Laserová rezačka`, `Rovinná brúska`).
- Export kompletných dát a štatistiky do `.csv` (`Export CSV`) a uloženie aktuálneho grafu do `.png` (`Uložiť graf PNG`).
- História ručných výpočtov s časovou značkou.

## Rýchle stiahnutie a spustenie

### 1) Spustiteľná verzia `.exe` (bez Pythonu)

1. Otvorte stránku **Releases** repozitára: `https://github.com/Makhlai-R/Rostyslav_Makhlai_Zadanie2/releases/latest`
2. Stiahnite súbor **`Rostyslav_Makhlai_Zadanie2.exe`**.
3. Dvakrát naň kliknite (`.exe` je samostatný súbor, Python nie je potrebný).

> Poznámka: pri prvom spustení môže Windows Defender zobraziť upozornenie
> „Windows protected your PC“. Kliknite na **More info → Run anyway** — ide
> o normálne správanie nesignovaných PyInstaller aplikácií.

### 2) Zdrojový kód (potrebný Python 3.10+)

```powershell
git clone https://github.com/Makhlai-R/Rostyslav_Makhlai_Zadanie2.git
cd Rostyslav_Makhlai_Zadanie2
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

## Štruktúra priečinka

- `app.py` – hlavné grafické rozhranie (`Tkinter` + `Matplotlib`)
- `calculations.py` – výpočtový modul (vzorce z Mendixu, predvoľby, generovanie poľa, operácie s poľom, štatistika, CSV export)
- `test_app.py` – jednotkové a integračné GUI testy (`unittest`)
- `requirements.txt` – zoznam závislostí (`numpy`, `matplotlib`, `pyinstaller`)
- `build_exe.py` – zostavovací skript pre PyInstaller (vrátane opravy `bpo-45711` pre Python 3.10.0)
- `build_exe.bat` – dávkový skript na zostavenie `.exe` súboru
- `.github/workflows/release.yml` – automatické zostavenie `.exe` a vytvorenie GitHub Release pri každom taga `v*`

## Spustenie zo zdrojového kódu

```powershell
.\.venv\Scripts\python.exe app.py
```

## Spustenie testov

```powershell
.\.venv\Scripts\python.exe -m unittest test_app.py -v
```

## Kompilácia `.exe` súboru

```powershell
.\build_exe.bat
```

Výsledný spustiteľný súbor sa vytvorí v `dist\Rostyslav_Makhlai_Zadanie2.exe`.
