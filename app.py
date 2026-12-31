"""Konzumace alkoholu v EU | Unicorn University, MDIP."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html, no_update


# pandas zachová prázdné podíly jako NaN, takže při porovnání nezaměníme chybějící údaj za nulu.
# Plotly propojuje interaktivní mapu a grafy. Dash předává hodnoty filtrů Pythonu bez vlastního JavaScriptu.
# 1. Data, české názvy a společné nastavení
KOREN = Path(__file__).resolve().parent
DATA = pd.read_csv(KOREN / "data" / "hlth_ehis_al1e.csv", keep_default_na=False,
                   na_values={"procento": [""]})
EU = "EU27_2020"
ZEME = {
    "AT": ("Rakousko", "AUT"), "BE": ("Belgie", "BEL"), "BG": ("Bulharsko", "BGR"),
    "CY": ("Kypr", "CYP"), "CZ": ("Česko", "CZE"), "DE": ("Německo", "DEU"),
    "DK": ("Dánsko", "DNK"), "EE": ("Estonsko", "EST"), "EL": ("Řecko", "GRC"),
    "ES": ("Španělsko", "ESP"), "FI": ("Finsko", "FIN"), "FR": ("Francie", "FRA"),
    "HR": ("Chorvatsko", "HRV"), "HU": ("Maďarsko", "HUN"), "IE": ("Irsko", "IRL"),
    "IT": ("Itálie", "ITA"), "LT": ("Litva", "LTU"), "LU": ("Lucembursko", "LUX"),
    "LV": ("Lotyšsko", "LVA"), "MT": ("Malta", "MLT"), "NL": ("Nizozemsko", "NLD"),
    "PL": ("Polsko", "POL"), "PT": ("Portugalsko", "PRT"), "RO": ("Rumunsko", "ROU"),
    "SE": ("Švédsko", "SWE"), "SI": ("Slovinsko", "SVN"), "SK": ("Slovensko", "SVK"),
}
NAZVY = {kod: zeme[0] for kod, zeme in ZEME.items()} | {EU: "EU-27"}
VEK = {
    "TOTAL": "15+", "Y15-19": "15-19", "Y15-24": "15-24", "Y15-29": "15-29",
    "Y15-64": "15-64", "Y18-24": "18-24", "Y18-44": "18-44", "Y18-64": "18-64",
    "Y_GE18": "18+", "Y20-24": "20-24", "Y25-29": "25-29", "Y25-34": "25-34",
    "Y25-64": "25-64", "Y35-44": "35-44", "Y45-54": "45-54", "Y45-64": "45-64",
    "Y55-64": "55-64", "Y65-74": "65-74", "Y_GE65": "65+", "Y_GE75": "75+",
}
INTERVALY = ["Y15-24", "Y25-34", "Y35-44", "Y45-54", "Y55-64", "Y65-74", "Y_GE75"]
POHLAVI = {"T": "Vše", "M": "Muži", "F": "Ženy"}
CETNOST = {
    "DAY": "Denně", "WEEK": "Týdně", "MTH": "Měsíčně",
    "LT1M": "Méně než jednou měsíčně", "NVR_NM12": "Nikdy / nepili posledních 12 měsíců",
}
PRIZNAKY = {"d": "odlišná definice", "e": "odhad", "u": "nízká spolehlivost"}
MODRA, RUZOVA, TMAVA, SEDA = "#2852a3", "#ac3159", "#172b45", "#53667d"
BARVY_MAPY = ["#d9e7fa", "#aac7ef", "#759dd7", "#4472b9", "#24497f"]
TRIDY_MAPY = ["< 3 %", "3 až < 6 %", "6 až < 9 %", "9 až < 12 %", "≥ 12 %"]
BEZ_UDAJU = "#c5cbd3"
MIMO_EU = "#f0f3f6"
VYCHOZI_ROK = 2019


def procenta(hodnota):
    """Vrátí český procentní popisek nebo pomlčku pro chybějící údaj."""
    if pd.isna(hodnota):
        return "-"
    return f"{hodnota:.1f}".replace(".", ",") + " %"


def nazev_priznaku(kod):
    """Vrátí čitelný popis příznaku Eurostatu pro tooltip či kartu."""
    return ", ".join(PRIZNAKY.get(znak, znak) for znak in kod)


def tooltip(nazev, hodnota, priznak):
    """Vrátí text tooltipu s názvem, podílem a případným příznakem."""
    podil = "Bez údajů" if pd.isna(hodnota) else procenta(hodnota)
    poznamka = f"<br>{nazev_priznaku(priznak)}" if priznak else ""
    return f"<b>{nazev}</b><br>{podil}{poznamka}"


def vyber_data(rok, pohlavi, vek, cetnost=None):
    """Vrátí výběr pro rok, pohlaví a věk. Hodnota None ponechá danou dimenzi celou."""
    vyber = DATA.loc[DATA["rok"] == rok]
    for sloupec, kod in [("pohlavi", pohlavi), ("vek", vek), ("cetnost", cetnost)]:
        if kod is not None:
            vyber = vyber.loc[vyber[sloupec] == kod]
    return vyber


def rada_zemi(vyber, kody):
    """Seřadí řádky podle zadaných kódů zemí a zachová chybějící hodnoty."""
    rada = vyber.set_index("zeme").reindex(kody)
    rada["priznak"] = rada["priznak"].fillna("")
    return rada


# 2. Grafy
def uprav_graf(fig, okraje):
    """Nastaví společný vzhled figury s okraji pro konkrétní graf."""
    fig.update_layout(
        template="plotly_white", margin=okraje, separators=", ",
        font=dict(family="Segoe UI, Arial, sans-serif", size=12, color=TMAVA),
        hoverlabel=dict(bgcolor=TMAVA, font_color="white"),
        legend=dict(orientation="h", x=0, y=1.03, yanchor="bottom"),
    )
    return fig


def prazdny_graf():
    """Vrátí graf se stavovou zprávou místo hodnot z předchozího výběru."""
    fig = go.Figure()
    fig.add_annotation(text="Pro tento výběr nejsou údaje.", x=0.5, y=0.5,
                       xref="paper", yref="paper", showarrow=False, font_color=SEDA)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return uprav_graf(fig, dict(l=8, r=8, t=8, b=8))


def graf_mapy(denni, zeme):
    """Vrátí mapu států EU podle denního podílu, s obrysem vybrané země."""
    mapa = rada_zemi(denni, list(ZEME))
    if mapa["procento"].isna().all():
        return prazdny_graf()
    # Pevné intervaly z návrhu dovolují srovnávat barvy při změně filtrů.
    mapa["trida"] = pd.cut(mapa["procento"], [0, 3, 6, 9, 12, 101],
                           right=False, labels=False).fillna(5).astype(int)
    barvy = BARVY_MAPY + [BEZ_UDAJU]
    skala = [(i / 5, barva) for i, barva in enumerate(barvy)]
    fig = go.Figure()
    for vybrana in (False, True):
        # Malta chybí v nízkém rozlišení podkladu, proto má vlastní bod.
        cast = mapa.loc[(mapa.index != "MT") & ((mapa.index == zeme) == vybrana)]
        if not cast.empty:
            fig.add_choropleth(
                locations=[ZEME[kod][1] for kod in cast.index], customdata=cast.index.tolist(),
                z=cast["trida"], zmin=0, zmax=5, colorscale=skala, showscale=False,
                marker_line_color=RUZOVA if vybrana else "white",
                marker_line_width=3 if vybrana else 0.8,
                text=[tooltip(NAZVY[kod], radek.procento, radek.priznak)
                      for kod, radek in cast.iterrows()],
                hovertemplate="%{text}<extra></extra>", showlegend=False,
            )
    malta = mapa.loc["MT"]
    fig.add_scattergeo(
        lon=[14.4], lat=[35.9], mode="markers", customdata=["MT"],
        marker=dict(size=8, color=barvy[malta["trida"]],
                    line=dict(color=RUZOVA if zeme == "MT" else TMAVA,
                              width=2.5 if zeme == "MT" else 0.8)),
        text=[tooltip("Malta", malta["procento"], malta["priznak"])],
        hovertemplate="%{text}<extra></extra>", showlegend=False,
    )
    fig.update_geos(
        projection_type="equirectangular", lonaxis_range=[-17, 38], lataxis_range=[33, 72],
        showframe=False, showcountries=True, countrycolor="#d9e0e8",
        showland=True, landcolor=MIMO_EU, showocean=True, oceancolor="#f8fafc",
        showcoastlines=True, coastlinecolor="#d9e0e8", bgcolor="#f8fafc",
    )
    return uprav_graf(fig, dict(l=0, r=0, t=0, b=0))


def graf_zemi(denni, zeme):
    """Vrátí seřazené denní podíly včetně vybrané země a EU-27."""
    # Vybraná země může být mezi pevnými státy. Slovník odstraní duplicitu a zachová pořadí.
    kody = list(dict.fromkeys(["PT", "ES", "IT", "FR", "DE", EU, zeme]))
    srovnani = rada_zemi(denni, kody).sort_values("procento", ascending=False)
    maximum = srovnani["procento"].max()
    if pd.isna(maximum):
        return prazdny_graf()
    nazvy = [NAZVY[kod] for kod in srovnani.index]
    fig = go.Figure(go.Bar(
        x=srovnani["procento"], y=nazvy, orientation="h",
        marker_color=[MODRA if kod == EU else RUZOVA if kod == zeme else "#8da6c9"
                      for kod in srovnani.index],
        text=[procenta(x) for x in srovnani["procento"]], textposition="outside", cliponaxis=False,
        customdata=[tooltip(NAZVY[kod], radek.procento, radek.priznak)
                    for kod, radek in srovnani.iterrows()],
        hovertemplate="%{customdata}<extra></extra>",
    ))
    for kod in srovnani.index[srovnani["procento"].isna()]:
        fig.add_annotation(x=0, y=NAZVY[kod], text="Bez údajů", showarrow=False,
                           xanchor="left", xshift=4, font_color=SEDA)
    fig.update_yaxes(categoryorder="array", categoryarray=nazvy, autorange="reversed")
    fig.update_xaxes(range=[0, max(1, maximum * 1.24)], ticksuffix=" %", gridcolor="#e8edf4")
    return uprav_graf(fig, dict(l=105, r=12, t=4, b=30))


def graf_pohlavi(rok, vek, zeme):
    """Porovná muže a ženy v EU-27 a vybrané zemi pro daný rok a věk."""
    nazvy = [NAZVY[EU], NAZVY[zeme]]
    # Pohlaví záměrně nefiltrujeme, aby zůstalo vidět srovnání obou skupin.
    denni = vyber_data(rok, None, vek, "DAY")
    fig = go.Figure()
    maximum = 0
    for kod, barva in [("M", "#365f9a"), ("F", "#bd5075")]:
        rada = rada_zemi(denni.loc[denni["pohlavi"] == kod], [EU, zeme])
        maximum = max(maximum, rada["procento"].max())
        popisky = [procenta(x) for x in rada["procento"]]
        fig.add_bar(
            x=rada["procento"], y=nazvy, orientation="h",
            name=POHLAVI[kod], marker_color=barva, text=popisky,
            textposition="outside", cliponaxis=False,
            customdata=[tooltip(f"{NAZVY[z]} · {POHLAVI[kod]}", r.procento, r.priznak)
                        for z, r in rada.iterrows()],
            hovertemplate="%{customdata}<extra></extra>",
        )
    if all(all(t == "-" for t in serie.text) for serie in fig.data):
        return prazdny_graf()
    fig.update_layout(barmode="group", bargap=0.35)
    fig.update_xaxes(range=[0, max(1, maximum * 1.38)], ticksuffix=" %", gridcolor="#e8edf4")
    fig.update_yaxes(categoryorder="array", categoryarray=nazvy, autorange="reversed", automargin=True)
    return uprav_graf(fig, dict(l=53, r=8, t=30, b=28))


def graf_veku(rok, pohlavi, zeme):
    """Porovná věkové intervaly v EU-27 a vybrané zemi pro daný rok a pohlaví."""
    # Sedm intervalů se nepřekrývá. Filtr věku by srovnání omezil na jediný sloupec.
    denni = vyber_data(rok, pohlavi, None, "DAY")
    fig = go.Figure()
    for kod, barva in [(EU, MODRA), (zeme, RUZOVA)]:
        rada = denni.loc[denni["zeme"] == kod].set_index("vek").reindex(INTERVALY)
        fig.add_bar(
            x=[VEK[vek] for vek in INTERVALY], y=rada["procento"], name=NAZVY[kod],
            marker_color=barva, width=0.34,
            customdata=[tooltip(f"{NAZVY[kod]} · {VEK[vek]} let", r.procento, r.priznak)
                        for vek, r in rada.fillna({"priznak": ""}).iterrows()],
            hovertemplate="%{customdata}<extra></extra>",
        )
    if all(pd.isna(serie.y).all() for serie in fig.data):
        return prazdny_graf()
    fig.update_layout(barmode="group")
    fig.update_yaxes(rangemode="tozero", ticksuffix=" %", gridcolor="#e8edf4")
    fig.update_xaxes(tickangle=-35, tickfont_size=11)
    return uprav_graf(fig, dict(l=43, r=5, t=30, b=48))


# 3. Komponenty a rozvržení stránky
def karta(nazev, hodnota, kategorie, populace, styl, priznak=""):
    """Vrátí kartu s názvem oblasti, podílem, kategorií a popisem populace."""
    poznamka = nazev_priznaku(priznak) if priznak else ""
    if pd.isna(hodnota):
        poznamka = "Bez údajů"
    return html.Div([
        html.H2(nazev, className="kpi-nazev"),
        html.P(procenta(hodnota), className="kpi-cislo"),
        html.P(kategorie, className="kpi-kategorie"),
        html.P(populace, className="kpi-detail"),
        html.P(poznamka, className="kpi-detail") if poznamka else None,
    ], className=f"kpi {styl}")


def tabulka_cetnosti(vyber, zeme):
    """Vrátí pět kategorií četnosti pro EU-27 a vybranou zemi."""
    radky = []
    for kod, nazev in CETNOST.items():
        rada = rada_zemi(vyber.loc[vyber["cetnost"] == kod], [EU, zeme])
        bunky = []
        for oblast in (EU, zeme):
            r = rada.loc[oblast]
            bunky.append(html.Td([
                procenta(r["procento"]),
                html.Sup(r["priznak"], title=nazev_priznaku(r["priznak"])) if r["priznak"] else None,
            ], title="Bez údajů" if pd.isna(r["procento"]) else None))
        radky.append(html.Tr([html.Th(nazev, scope="row"), *bunky]))
    return html.Table([
        html.Thead(html.Tr([
            html.Th("Četnost", scope="col"), html.Th("EU-27", scope="col", className="eu"),
            html.Th(NAZVY[zeme], scope="col", className="cesko"),
        ])),
        html.Tbody(radky),
    ])


def filtr(nazev, identifikator, moznosti, vychozi):
    """Vrátí popsanou výběrovou nabídku s výchozí hodnotou."""
    return html.Div([
        html.Label(nazev, id=f"{identifikator}-label", htmlFor=identifikator),
        dcc.Dropdown(id=identifikator, options=moznosti, value=vychozi, clearable=False,
                     labels={"search": "Hledat", "clear_search": "Vymazat hledání",
                             "no_options_found": "Žádné možnosti"},
                     searchable=identifikator in ("zeme", "vek")),
    ], className="filtr")


def panel(nazev, popis, obsah, trida=""):
    """Vrátí panel se záhlavím, popisem filtrů a grafem nebo tabulkou."""
    return html.Section([
        html.H2(nazev), html.P(popis, className="popis"), obsah,
    ], className=f"panel {trida}")


def graf(identifikator, trida="", **nastaveni):
    """Vrátí responzivní komponentu Plotly s místní konfigurací."""
    return dcc.Graph(id=identifikator, className=f"graf {trida}", responsive=True,
                     style={"height": "var(--vyska-grafu)"},
                     config={"displayModeBar": False, "displaylogo": False, **nastaveni})


def legenda_mapy():
    """Vrátí legendu intervalů, vybrané země a chybějících údajů."""
    polozky = []
    for barva, nazev in zip(BARVY_MAPY + [BEZ_UDAJU, MIMO_EU, "white"],
                           TRIDY_MAPY + ["Bez údajů", "Mimo EU-27", "Vybraná země"]):
        okraj = RUZOVA if nazev == "Vybraná země" else "#c2ccd9"
        polozky.append(html.Span([
            html.Span(className="vzorek", style={"backgroundColor": barva, "borderColor": okraj}),
            nazev,
        ]))
    return html.Div(polozky, className="legenda")


app = Dash(__name__, meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}])
app.title = "Konzumace alkoholu v EU"
app.index_string = app.index_string.replace("<html>", '<html lang="cs">')
app.layout = html.Main([
    html.Header([
        html.Div([
            html.H1(app.title),
            html.P("Četnost konzumace v posledních 12 měsících", className="podtitulek"),
        ]),
        html.Div([
            filtr("Země", "zeme", [
                {"label": NAZVY[kod], "value": kod}
                for kod in ("BE", "BG", "CZ", "DK", "EE", "FI", "FR", "HR", "IE", "IT",
                            "CY", "LT", "LV", "LU", "HU", "MT", "DE", "NL", "PL", "PT",
                            "AT", "RO", "EL", "SK", "SI", "ES", "SE")
            ], "CZ"),
            filtr("Rok", "rok", sorted(DATA["rok"].unique().tolist(), reverse=True), VYCHOZI_ROK),
            filtr("Pohlaví", "pohlavi", [{"label": v, "value": k} for k, v in POHLAVI.items()], "T"),
            filtr("Věk", "vek", [{"label": f"{v} let", "value": k} for k, v in VEK.items()
                                if k in DATA["vek"].values], "TOTAL"),
        ], className="filtry"),
    ], className="hlavicka"),
    html.Div(id="karty", className="karty"),
    html.P(id="stav", role="status", className="stav"),
    html.Div([
        panel("Každodenní konzumace v EU", "Kliknutím na stát vyberete zemi pro celý dashboard.",
              html.Div([graf("mapa", "graf-velky", topojsonURL="/assets/"), legenda_mapy()])),
        panel("Srovnání vybraných zemí", "Každodenní konzumace · včetně země z filtru",
              graf("zebricek", "graf-velky")),
    ], className="hlavni-panely"),
    html.Div([
        panel("Muži a ženy", "Denně · filtry země, rok a věk",
              graf("graf-pohlavi")),
        panel("Věkové skupiny", "Denně · filtry země, rok a pohlaví",
              graf("graf-veku")),
        panel("Jak často lidé pijí", "EU-27 a vybraná země · všechny filtry",
              html.Div(id="cetnost", className="tabulka")),
    ], className="spodni-panely"),
    html.Footer([
        html.P([
            "Zdroj: ", html.A("Eurostat / EHIS · hlth_ehis_al1e",
                              href="https://ec.europa.eu/eurostat/databrowser/view/hlth_ehis_al1e/default/table?lang=en"),
            ". EU-27 je agregát Eurostatu. Mapa: Plotly / Natural Earth. "
            "Pomlčka označuje chybějící údaj.",
        ]),
        html.P("Unicorn University · MDIP · Matěj Žemlička, Oliver Cavallo, Mikuláš Kopecký"),
    ]),
], className="dashboard")


# 4. Výstupy vznikají vždy z právě zvolených filtrů.
@app.callback(Output("zeme", "value"), Input("mapa", "clickData"), prevent_initial_call=True)
def vyber_zemi(klik):
    """Z kliknutí na stát nebo bod Malty předá kód země do společného filtru."""
    if not klik or not klik.get("points"):
        return no_update
    # Obrysy i bod Malty nesou kód Eurostatu. U polygonů lze využít také ISO-3.
    bod = klik["points"][0]
    kod = bod.get("customdata")
    if kod in ZEME:
        return kod
    for kod, (_, iso3) in ZEME.items():
        if bod.get("location") == iso3:
            return kod
    return no_update


@app.callback(
    Output("karty", "children"), Output("stav", "children"),
    Output("mapa", "figure"), Output("zebricek", "figure"),
    Output("graf-pohlavi", "figure"), Output("graf-veku", "figure"),
    Output("cetnost", "children"),
    Input("zeme", "value"), Input("rok", "value"),
    Input("pohlavi", "value"), Input("vek", "value"),
)
def aktualizuj_dashboard(zeme, rok, pohlavi, vek):
    """Ze čtyř filtrů vytvoří karty, stav výběru, nové figury a tabulku."""
    # Kliknutí na mapu mění pouze filtr země. Všechny panely proto dostanou stejnou čtveřici filtrů.
    vyber = vyber_data(rok, pohlavi, vek)
    denni = vyber.loc[vyber["cetnost"] == "DAY"]
    denni_karty = rada_zemi(denni, [EU, zeme])
    nepili = rada_zemi(vyber.loc[vyber["cetnost"] == "NVR_NM12"], [zeme]).loc[zeme]
    staty = denni.loc[denni["zeme"].isin(ZEME)]
    maximum = staty["procento"].max()
    vedouci = staty.loc[staty["procento"] == maximum]
    vedouci_zeme = " / ".join(vedouci["zeme"].map(NAZVY)) or "Členské státy EU"
    priznaky = "".join(sorted(set("".join(vedouci["priznak"]))))
    populace = f"{rok} · {VEK[vek]} let · " + ("obě pohlaví" if pohlavi == "T" else POHLAVI[pohlavi].lower())
    # U referenčních karet ukážeme rozdíl vybrané země v procentních bodech.
    podil = denni_karty.loc[zeme, "procento"]
    def srovnani(reference):
        if pd.isna(podil) or pd.isna(reference):
            return f"{NAZVY[zeme]} · bez srovnání"
        rozdil = f"{podil - reference:+.1f}".replace(".", ",")
        return f"{NAZVY[zeme]} {rozdil} p. b."

    karty = [
        karta(NAZVY[EU], denni_karty.loc[EU, "procento"],
              "Pijí denně · " + srovnani(denni_karty.loc[EU, "procento"]), populace,
              "kpi-eu", denni_karty.loc[EU, "priznak"]),
        karta(vedouci_zeme, maximum, "Denní maximum v EU* · " + srovnani(maximum), populace,
              "kpi-maximum", priznaky),
        karta(NAZVY[zeme], denni_karty.loc[zeme, "procento"], "Pijí denně", populace,
              "kpi-vyber", denni_karty.loc[zeme, "priznak"]),
        karta(NAZVY[zeme], nepili["procento"], "Nepili v posledních 12 měsících", populace,
              "kpi-vyber", nepili["priznak"]),
    ]
    pokryti = staty["procento"].count()
    stav = f"* Nejvyšší zveřejněná hodnota. Denní podíl je dostupný pro {pokryti} z 27 států EU."
    if pd.isna(denni_karty.loc[zeme, "procento"]):
        stav += f" {NAZVY[zeme]} v tomto výběru nemá denní údaj."
    if pd.isna(nepili["procento"]):
        stav += " U vybrané země chybí údaj za osoby, které nepily."
    return (karty, stav, graf_mapy(denni, zeme), graf_zemi(denni, zeme),
            graf_pohlavi(rok, vek, zeme), graf_veku(rok, pohlavi, zeme), tabulka_cetnosti(vyber, zeme))


# 5. Místní server
if __name__ == "__main__":
    app.run(debug=False)
