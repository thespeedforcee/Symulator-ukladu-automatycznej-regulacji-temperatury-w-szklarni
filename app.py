"""
Symulator regulacji temperatury w szklarni - interfejs Plotly Dash.

Uruchomienie:
    pip install -r requirements.txt
    python app.py
    -> otworzyć http://127.0.0.1:8050 w przeglądarce
"""

from dataclasses import replace

from dash import Dash, dcc, html, Input, Output, State
import plotly.graph_objects as go

from model_szklarni import (
    SZKLARNIE, MIESIACE, STEROWANIE_MINIMALNE, STEROWANIE_MAKSYMALNE, WarunkiZewnetrzne,
    parametry_miesiaca, symuluj,
)

# ---------------------------------------------------------------------------
# Kolory - każda wielkość ma zawsze ten sam kolor
# ---------------------------------------------------------------------------
KOLOR_TEMPERATURA_WEWNETRZNA = "#2a78d6"
KOLOR_BEZ_REGULACJI = "#eb6834"
KOLOR_TEMPERATURA_ZEWNETRZNA = "#1baf7a"
KOLOR_WARTOSC_ZADANA = "#52514e"
KOLOR_SLONCE = "#eda100"
KOLOR_GRZALKA = "#e34948"
KOLOR_PRZENIKANIE = "#008300"
KOLOR_OKNO = "#6250d6"
KOLOR_STEROWANIE = "#2a78d6"
KOLOR_SIATKI = "#e6e5e1"

# ---------------------------------------------------------------------------
# Elementy interfejsu. Suwaki mają stałe minimum i maksimum, więc
# użytkownik nie ustawi wartości bez sensu fizycznego.
# ---------------------------------------------------------------------------
def suwak(identyfikator, etykieta, jednostka, minimum, maksimum, krok, wartosc):
    return html.Div(className="suwak", children=[
        html.Label(f"{etykieta} [{jednostka}]", htmlFor=identyfikator),
        dcc.Slider(id=identyfikator, min=minimum, max=maksimum, step=krok, value=wartosc,
                   marks={minimum: str(minimum), maksimum: str(maksimum)},
                   tooltip={"placement": "bottom", "always_visible": True}),
    ])


def sekcja(tytul, *elementy):
    return html.Fieldset(className="sekcja", children=[html.Legend(tytul), *elementy])


szklarnia_domyslna = SZKLARNIE["ogrodnicza"]

panel_sterowania = html.Div(className="panel-sterowania", children=[
    sekcja("obiekt i warunki",
           html.Label("szklarnia", htmlFor="wybor_szklarni"),
           dcc.Dropdown(id="wybor_szklarni", clearable=False, value="ogrodnicza",
                        options=[{"label": szklarnia.nazwa, "value": klucz}
                                 for klucz, szklarnia in SZKLARNIE.items()]),
           html.P(id="opis_szklarni", className="opis"),
           suwak("powierzchnia_okna", "powierzchnia okna do wietrzenia A_okna", "m²", 0, 80, 0.5,
                 szklarnia_domyslna.powierzchnia_okna),
           html.Label("miesiąc – dane klimatyczne Poznania 1991–2020 (ustawia suwaki warunków)",
                      htmlFor="wybor_miesiaca"),
           dcc.Dropdown(id="wybor_miesiaca", clearable=False, value=4,
                        options=[{"label": MIESIACE[numer][0], "value": numer} for numer in MIESIACE]),
           html.P(id="opis_miesiaca", className="opis")),

    sekcja("cel regulacji",
           suwak("temperatura_zadana", "temperatura zadana", "°C", 10, 35, 0.5, 22),
           suwak("temperatura_poczatkowa", "temperatura początkowa", "°C", -10, 40, 0.5, 10)),

    sekcja("regulator PI",
           dcc.Checklist(id="regulacja_wlaczona", value=["wlaczona"],
                         options=[{"label": " regulacja włączona", "value": "wlaczona"}]),
           suwak("wzmocnienie", "wzmocnienie Kp", "1/°C", 0.5, 20, 0.5, szklarnia_domyslna.dobrane_wzmocnienie),
           suwak("czas_zdwojenia", "czas zdwojenia Ti", "s", 60, 1800, 30, szklarnia_domyslna.dobrany_czas_zdwojenia),
           html.P("Po wybraniu szklarni suwaki ustawiają się na nastawy z doboru (dobor_nastaw.py).",
                  className="opis")),

    sekcja("warunki zewnętrzne (sinusoida dzień/noc)",
           suwak("srednia_temperatura", "średnia temperatura zewnętrzna", "°C", -15, 30, 0.05, 9.5),
           suwak("amplituda_temperatury", "amplituda temperatury (dzień/noc)", "°C", 0, 12, 0.05, 5.5),
           suwak("maksymalne_naslonecznienie", "nasłonecznienie w południe", "W/m²", 0, 1000, 10, 730),
           suwak("dlugosc_dnia", "długość dnia (wschód–zachód)", "h", 6, 18, 0.1, 13.7),
           html.P("T_zew = T_śr + A·cos(2π(h − 15)/24), słońce od 12 − L/2 do 12 + L/2. "
                  "Symulacja startuje o północy.", className="opis")),

    sekcja("symulacja",
           suwak("czas_symulacji", "czas symulacji", "h", 1, 72, 1, 24),
           suwak("okres_probkowania", "okres próbkowania Tp", "s", 1, 60, 1, 10)),

    html.Button("wykonaj obliczenia", id="przycisk_obliczen", n_clicks=0, className="przycisk"),
])


def kafelek(identyfikator, tytul):
    return html.Div(className="kafelek", children=[
        html.Div(tytul, className="kafelek-tytul"),
        html.Div(id=identyfikator, className="kafelek-wartosc"),
    ])


def wykres(identyfikator):
    return dcc.Graph(id=identyfikator, config={"displaylogo": False}, className="wykres")


panel_wynikow = html.Div(className="panel-wynikow", children=[
    html.Div(className="kafelki", children=[
        kafelek("wskaznik_czas_regulacji", "czas dojścia do T_zad (±0,5 °C)"),
        kafelek("wskaznik_odchylka", "maks. odchyłka po dojściu"),
        kafelek("wskaznik_calka_uchybu", "całka |uchybu| (IAE)"),
        kafelek("wskaznik_energia", "energia grzania"),
    ]),
    dcc.Loading(type="dot", children=[
        wykres("wykres_temperatury"),
        wykres("wykres_bilansu"),
        wykres("wykres_sterowania"),
    ]),
])

aplikacja = Dash(__name__, title="symulator szklarni")
aplikacja.layout = html.Div(className="strona", children=[
    html.Header(children=[
        html.H1("regulacja temperatury w szklarni"),
        html.P("Regulator PI liczy sygnał sterujący u(n) z zakresu −10…10: dla u > 0 pracuje grzałka, "
               "dla u < 0 otwiera się okno do wietrzenia (kąt α od 0 do 90°). "
               "Ustaw parametry i kliknij „wykonaj obliczenia”."),
    ]),
    html.Main(className="uklad", children=[panel_sterowania, panel_wynikow]),
])


# ---------------------------------------------------------------------------
# Callback 1: wybór szklarni -> nastawy z doboru
# ---------------------------------------------------------------------------
@aplikacja.callback(
    Output("wzmocnienie", "value"),
    Output("czas_zdwojenia", "value"),
    Output("powierzchnia_okna", "value"),
    Output("opis_szklarni", "children"),
    Input("wybor_szklarni", "value"),
)
def ustaw_nastawy_dla_szklarni(klucz_szklarni):
    szklarnia = SZKLARNIE[klucz_szklarni]
    opis = (f"{szklarnia.powierzchnia_podlogi:.0f} m² podłogi, U = {szklarnia.wspolczynnik_przenikania_ciepla} W/(m²·K), "
            f"grzałka {szklarnia.maksymalna_moc_grzalki / 1000:.0f} kW, "
            f"okno domyślnie {szklarnia.powierzchnia_okna:g} m² (można zmienić suwakiem)")
    return (szklarnia.dobrane_wzmocnienie, szklarnia.dobrany_czas_zdwojenia,
            szklarnia.powierzchnia_okna, opis)


# ---------------------------------------------------------------------------
# Callback 2: miesiąc -> suwaki warunków zewnętrznych i temperatura zadana
# ---------------------------------------------------------------------------
@aplikacja.callback(
    Output("srednia_temperatura", "value"),
    Output("amplituda_temperatury", "value"),
    Output("maksymalne_naslonecznienie", "value"),
    Output("dlugosc_dnia", "value"),
    Output("temperatura_zadana", "value"),
    Output("temperatura_poczatkowa", "value"),
    Output("opis_miesiaca", "children"),
    Input("wybor_miesiaca", "value"),
)
def ustaw_suwaki_dla_miesiaca(numer_miesiaca):
    p = parametry_miesiaca(numer_miesiaca)
    _, t_min, t_max, _, _, _ = MIESIACE[numer_miesiaca]
    temperatura_o_polnocy = WarunkiZewnetrzne(p["srednia"], p["amplituda"], 0.0).temperatura_zewnetrzna(0.0)
    opis = (f"średnio najniższa {t_min} °C, najwyższa {t_max} °C → T_śr = {p['srednia']:g} °C, "
            f"A = {p['amplituda']:g} °C; dzień {p['dlugosc_dnia']} h")
    return (p["srednia"], p["amplituda"], p["slonce"], p["dlugosc_dnia"], p["zadana"],
            round(temperatura_o_polnocy + 5.0), opis)


# ---------------------------------------------------------------------------
# Callback 3: przycisk "wykonaj obliczenia" -> symulacja i wykresy
# ---------------------------------------------------------------------------
@aplikacja.callback(
    Output("wykres_temperatury", "figure"),
    Output("wykres_bilansu", "figure"),
    Output("wykres_sterowania", "figure"),
    Output("wskaznik_czas_regulacji", "children"),
    Output("wskaznik_odchylka", "children"),
    Output("wskaznik_calka_uchybu", "children"),
    Output("wskaznik_energia", "children"),
    Input("przycisk_obliczen", "n_clicks"),
    State("wybor_szklarni", "value"),
    State("temperatura_zadana", "value"),
    State("temperatura_poczatkowa", "value"),
    State("regulacja_wlaczona", "value"),
    State("wzmocnienie", "value"),
    State("czas_zdwojenia", "value"),
    State("srednia_temperatura", "value"),
    State("amplituda_temperatury", "value"),
    State("maksymalne_naslonecznienie", "value"),
    State("dlugosc_dnia", "value"),
    State("czas_symulacji", "value"),
    State("okres_probkowania", "value"),
    State("powierzchnia_okna", "value"),
)
def wykonaj_obliczenia(liczba_klikniec, klucz_szklarni, temperatura_zadana,
                       temperatura_poczatkowa, regulacja_wlaczona, wzmocnienie, czas_zdwojenia,
                       srednia_temperatura, amplituda_temperatury, maksymalne_naslonecznienie, dlugosc_dnia,
                       czas_symulacji, okres_probkowania, powierzchnia_okna):
    # wybrana szklarnia, ale z wielkością okna z suwaka
    szklarnia = replace(SZKLARNIE[klucz_szklarni], powierzchnia_okna=powierzchnia_okna)
    warunki = WarunkiZewnetrzne(srednia_temperatura, amplituda_temperatury, maksymalne_naslonecznienie,
                                dlugosc_dnia)
    wyniki = symuluj(
        szklarnia, warunki,
        temperatura_zadana=temperatura_zadana,
        temperatura_poczatkowa=temperatura_poczatkowa,
        wzmocnienie=wzmocnienie,
        czas_zdwojenia=czas_zdwojenia,
        okres_probkowania=okres_probkowania,
        czas_symulacji_godziny=czas_symulacji,
        regulacja_wlaczona="wlaczona" in (regulacja_wlaczona or []),
    )
    wskazniki = wyniki["wskazniki_jakosci"]
    return (
        wykres_temperatury(wyniki),
        wykres_bilansu(wyniki),
        wykres_sterowania(wyniki),
        "nie doszła" if wskazniki["czas_regulacji_minuty"] != wskazniki["czas_regulacji_minuty"]
        else f"{wskazniki['czas_regulacji_minuty']:.0f} min",
        "–" if wskazniki["maksymalny_uchyb_po_ustaleniu"] != wskazniki["maksymalny_uchyb_po_ustaleniu"]
        else f"{wskazniki['maksymalny_uchyb_po_ustaleniu']:.2f} °C",
        f"{wskazniki['calka_modulu_uchybu']:.2f} °C·h",
        f"{wskazniki['energia_grzania_kWh']:.1f} kWh",
    )


# ---------------------------------------------------------------------------
# Wykresy: a) temperatura, b) bilans energii, c) sygnał sterujący.
# Opisy małymi literami, tytuł mówi co widać (a nie "x vs czas").
# ---------------------------------------------------------------------------
def linia(figura, czas, wartosci, nazwa, kolor, jednostka, styl="solid"):
    figura.add_trace(go.Scatter(
        x=czas, y=wartosci, name=nazwa, mode="lines",
        line={"color": kolor, "width": 2, "dash": styl},
        hovertemplate=f"%{{y:.2f}} {jednostka}<extra>{nazwa}</extra>",
    ))


def wyglad(figura, tytul, opis_osi_y):
    figura.update_layout(
        title={"text": tytul, "x": 0, "xanchor": "left", "font": {"size": 15}},
        template="plotly_white", hovermode="x unified", height=330,
        margin={"l": 60, "r": 20, "t": 70, "b": 45},
        legend={"orientation": "h", "y": 1.13, "x": 0},
        font={"family": "system-ui, sans-serif", "size": 13, "color": "#0b0b0b"},
        xaxis_title="czas [h]", yaxis_title=opis_osi_y,
    )
    figura.update_xaxes(gridcolor=KOLOR_SIATKI)
    figura.update_yaxes(gridcolor=KOLOR_SIATKI, zeroline=False)
    return figura


def wykres_temperatury(wyniki):
    czas = wyniki["czas_godziny"]
    figura = go.Figure()
    linia(figura, czas, wyniki["temperatura_zadana"], "temperatura zadana", KOLOR_WARTOSC_ZADANA, "°C", "dash")
    linia(figura, czas, wyniki["temperatura_wewnetrzna"], "temperatura w szklarni", KOLOR_TEMPERATURA_WEWNETRZNA, "°C")
    linia(figura, czas, wyniki["temperatura_bez_regulacji"], "bez regulacji", KOLOR_BEZ_REGULACJI, "°C", "dot")
    linia(figura, czas, wyniki["temperatura_zewnetrzna"], "temperatura zewnętrzna", KOLOR_TEMPERATURA_ZEWNETRZNA, "°C")
    return wyglad(figura, "a) temperatura w szklarni dąży do temperatury zadanej", "temperatura [°C]")


def wykres_bilansu(wyniki):
    czas = wyniki["czas_godziny"]
    figura = go.Figure()
    linia(figura, czas, wyniki["moc_slonca_kW"], "dopływ: słońce", KOLOR_SLONCE, "kW")
    linia(figura, czas, wyniki["moc_grzalki_kW"], "dopływ: grzałka", KOLOR_GRZALKA, "kW")
    linia(figura, czas, [-moc for moc in wyniki["straty_przenikanie_kW"]], "odpływ: przenikanie przez szkło",
          KOLOR_PRZENIKANIE, "kW")
    linia(figura, czas, [-moc for moc in wyniki["straty_okno_kW"]], "odpływ: wietrzenie oknem", KOLOR_OKNO, "kW")
    figura.add_hline(y=0, line={"color": "#9a9994", "width": 1})
    return wyglad(figura, "b) bilans energii: dopływy ciepła (+) i odpływy (−)", "moc [kW]")


def wykres_sterowania(wyniki):
    czas = wyniki["czas_godziny"]
    figura = go.Figure()
    linia(figura, czas, wyniki["sterowanie"], "sygnał sterujący u(n)", KOLOR_STEROWANIE, "")
    figura.add_hline(y=0, line={"color": "#9a9994", "width": 1})
    figura.add_annotation(x=0, y=STEROWANIE_MAKSYMALNE, xref="paper", text="u > 0: grzałka",
                          showarrow=False, xanchor="left", yanchor="top", font={"color": KOLOR_GRZALKA, "size": 12})
    figura.add_annotation(x=0, y=STEROWANIE_MINIMALNE, xref="paper", text="u < 0: okno (u = −10 → α = 90°)",
                          showarrow=False, xanchor="left", yanchor="bottom", font={"color": KOLOR_OKNO, "size": 12})
    figura = wyglad(figura, "c) sygnał sterujący regulatora PI", "u [–]")
    figura.update_yaxes(range=[STEROWANIE_MINIMALNE - 0.5, STEROWANIE_MAKSYMALNE + 0.5])
    figura.update_layout(showlegend=False)
    return figura


if __name__ == "__main__":
    aplikacja.run(debug=True, use_reloader=False)
