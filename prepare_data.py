"""Stáhne data Eurostatu a uloží je jako lokální CSV pro dashboard."""

import argparse
from itertools import product
import json
from pathlib import Path
from urllib.request import urlopen

import pandas as pd


SOUBOR = Path(__file__).resolve().parent / "data" / "hlth_ehis_al1e.csv"
ZDROJ = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/hlth_ehis_al1e?lang=en"
DIMENZE = ["freq", "unit", "frequenc", "isced11", "sex", "age", "geo", "time"]


def priprav_tabulku(odpoved):
    """Z odpovědi JSON-stat vrátí tabulku procent za všechny úrovně vzdělání dohromady."""
    if odpoved["id"] != DIMENZE:
        raise ValueError("Eurostat změnil dimenze tabulky. Zkontrolujte strukturu zdroje.")

    kody = []
    for dimenze in DIMENZE:
        index = odpoved["dimension"][dimenze]["category"]["index"]
        kody.append(sorted(index, key=index.get))
    if [len(kategorie) for kategorie in kody] != odpoved["size"]:
        raise ValueError("Rozměry odpovědi Eurostatu nesouhlasí s počtem kategorií.")

    hodnoty = odpoved["value"]
    priznaky = odpoved.get("status", {})
    radky = []
    # JSON-stat čísluje kombinace v pořadí dimenzí. Rok se mění nejrychleji.
    for pozice, kombinace in enumerate(product(*kody)):
        obdobi, jednotka, cetnost, vzdelani, pohlavi, vek, zeme, rok = kombinace
        if (obdobi, jednotka, vzdelani) == ("A", "PC", "TOTAL"):
            klic = str(pozice)
            radky.append((zeme, int(rok), pohlavi, vek, cetnost,
                          hodnoty.get(klic), priznaky.get(klic, "")))

    tabulka = pd.DataFrame(radky, columns=[
        "zeme", "rok", "pohlavi", "vek", "cetnost", "procento", "priznak"
    ])
    cisla = tabulka["procento"].dropna()
    if cisla.empty or not cisla.between(0, 100).all():
        raise ValueError("Zdroj neobsahuje očekávané procentuální hodnoty.")
    if tabulka.duplicated(["zeme", "rok", "pohlavi", "vek", "cetnost"]).any():
        raise ValueError("Zdroj obsahuje duplicitní klíče.")
    return tabulka.sort_values(["zeme", "rok", "pohlavi", "vek", "cetnost"])


def main():
    """Stáhne zdroj nebo přečte archivní JSON a uloží ověřenou tabulku."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, help="Použije dříve staženou odpověď Eurostatu.")
    argumenty = parser.parse_args()
    if argumenty.json:
        odpoved = json.loads(argumenty.json.read_text(encoding="utf-8-sig"))
    else:
        with urlopen(ZDROJ, timeout=60) as spojeni:
            odpoved = json.load(spojeni)

    tabulka = priprav_tabulku(odpoved)
    SOUBOR.parent.mkdir(exist_ok=True)
    docasny = SOUBOR.with_suffix(".tmp")
    tabulka.to_csv(docasny, index=False, encoding="utf-8", lineterminator="\n")
    docasny.replace(SOUBOR)
    pocet = tabulka["procento"].count()
    print(f"Uloženo {pocet} hodnot do {SOUBOR}. Aktualizace zdroje: {odpoved.get('updated')}.")


if __name__ == "__main__":
    main()
