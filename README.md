# Konzumace alkoholu v EU

Semestrální práce pro Unicorn University, Interpretace a prezentace dat (MDIP).  
Matěj Žemlička, Oliver Cavallo a Mikuláš Kopecký

## Spuštění

V PowerShellu v kořeni projektu spusťte:

```powershell
.\.venv\Scripts\python.exe app.py
```

Otevřete [http://127.0.0.1:8050](http://127.0.0.1:8050). Server ukončíte pomocí Ctrl+C. CSV i podklad mapy se načítají z projektu, takže prezentace může proběhnout offline.

Na jiném počítači s Pythonem 3.12 vytvořte vlastní virtuální prostředí:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## Jak fungují filtry

| Panel | Filtry |
|---|---|
| Čtyři karty | Rok, pohlaví a věk určují populaci. Poslední dvě karty používají vybranou zemi. První karta ukazuje agregát EU-27 a druhá nejvyšší zveřejněný denní podíl mezi členskými státy. |
| Mapa | Rok, pohlaví a věk určují barvy. Filtr země mění zvýrazněný obrys. |
| Srovnání zemí | Rok, pohlaví a věk určují hodnoty. Graf zahrnuje Portugalsko, Španělsko, Itálii, Francii, Německo, EU-27 a vybranou zemi. |
| Muži a ženy | Země, rok a věk. Srovnání vždy ukazuje muže i ženy v EU-27 a vybrané zemi. |
| Věkové skupiny | Země, rok a pohlaví. Srovnání vždy ukazuje všech sedm nepřekrývajících se věkových intervalů v EU-27 a vybrané zemi. |
| Tabulka četnosti | Země, rok, pohlaví a věk. Sloupce vždy patří EU-27 a vybrané zemi. |

Výchozí výběr je Česko, 2019, obě pohlaví a věk 15+. Pevné intervaly legendy umožňují porovnávat barvy mapy mezi výběry. Podklad v nízkém rozlišení poskytuje hranice států podle kódů ISO-3. Malta je kvůli měřítku podkladu označena bodem. Mapa zobrazuje evropskou část členských států. [Místní podklad Plotly / Natural Earth](https://cdn.plot.ly/world_110m.json)

## Zdroj a zpracování dat

Zdroj tvoří jediná tabulka Eurostatu `hlth_ehis_al1e` z průzkumu EHIS. Ukazatel vyjadřuje procentuální podíl osob v dané skupině podle četnosti konzumace v posledních 12 měsících. Základní populace má 15 a více let. Agregát EU-27 používá složení 27 států od roku 2020 i při zobrazení let 2014 a 2019. Jde o publikovaný agregát Eurostatu. [Tabulka Eurostatu](https://ec.europa.eu/eurostat/databrowser/view/hlth_ehis_al1e/default/table?lang=en) · [Metodika EHIS](https://webgate.ec.europa.eu/eurostat/cache/metadata/en/hlth_det_esms.htm)

- **Období a jednotka.** Zdroj obsahuje vlny 2014 a 2019. `freq=A` označuje roční časové rozlišení a `unit=PC` procenta.
- **Vzdělání, pohlaví a věk.** Používáme `isced11=TOTAL`, tedy všechny úrovně vzdělání dohromady. V datech jsou obě pohlaví (`T`), muži (`M`), ženy (`F`) a 20 věkových výběrů včetně celku (`TOTAL`). Ve věkovém grafu jsou pouze intervaly 15-24, 25-34, 35-44, 45-54, 55-64, 65-74 a 75+.
- **Území.** Zdroj obsahuje 27 členských států, Island, Norsko, Spojené království, Srbsko, Turecko a agregáty EU-27 a EU-28. Dashboard pracuje s členskými státy a EU-27. EU-28 má hodnoty v roce 2014. V rámci EU-27 chybí Francie a Nizozemsko v roce 2014 a Finsko v roce 2019.
- **Četnost.** Zdroj nabízí sedm kódů. Tabulka používá `DAY`, `WEEK` (týdně bez denní konzumace), `MTH` (měsíčně bez týdenní konzumace), `LT1M` a přímo zveřejněnou souhrnnou kategorii `NVR_NM12`. Samostatné `NVR` a `NM12` se s ní překrývají a zůstávají pouze v CSV. Součet pěti zveřejněných podílů se může od 100 % lišit zaokrouhlením.
- **Chybějící údaje a příznaky.** V roce 2019 chybí v používaném řezu i věkové výběry 18-44 a 25-64 let. Nabídka je zachovává kvůli roku 2014. Prázdné pole CSV se zobrazuje jako pomlčka, text „Bez údajů“ nebo šedá barva mapy podle panelu. Zveřejněná nula zůstává 0,0 %. Příznaky jsou `d` (odlišná definice), `e` (odhad) a `u` (nízká spolehlivost).

Obnova dat přes internet:

```powershell
.\.venv\Scripts\python.exe prepare_data.py
```

Skript projde kombinace dimenzí v pořadí JSON-stat, vybere `A / PC / TOTAL` a uloží jeden řádek na zemi, rok, pohlaví, věk a četnost. Zachová původní hodnoty i příznaky. Přiložený CSV obsahuje 28 560 kombinací, z toho 24 738 zveřejněných hodnot a 3 822 prázdných polí. API uvádí poslední aktualizaci tabulky 3. 1. 2024. Při obnově z dříve staženého souboru lze použít `prepare_data.py --json cesta.json`. [Datové API Eurostatu](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/hlth_ehis_al1e?lang=en)

## Uspořádání kódu

`app.py` má po vzoru školního Dash12 oddíly pro data, grafy, rozvržení a callback. Jeden callback podle čtveřice vstupů vrací nové karty, figury a tabulku. Rozvržení vychází z odevzdaného papírového návrhu. Používá sloupce se společnou nulovou osou, sekvenční škálu mapy a popisky vedle barev. [Školní příklady MDIP](https://github.com/karelsafr/MDIP_public)

Po aktualizaci CSV ukončete server pomocí Ctrl+C a spusťte app.py znovu. Výsledky ověření jsou v referenčním manuálu.
