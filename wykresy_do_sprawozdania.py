"""
Wykresy PNG do sprawozdania (matplotlib, bez Dasha).
Uruchomienie: python wykresy_do_sprawozdania.py  -> pliki w katalogu wykresy/
"""

from dataclasses import replace
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from model_szklarni import (
    SZKLARNIE, STEROWANIE_MINIMALNE, STEROWANIE_MAKSYMALNE,
    WarunkiZewnetrzne, parametry_miesiaca, warunki_miesiaca, symuluj,
)

KATALOG_WYKRESOW = Path(__file__).parent / "wykresy"
BEZ_POLSKICH_ZNAKOW = str.maketrans("ąćęłńóśźż", "acelnoszz")


def wyglad_osi(os_wykresu, tytul, opis_y):
    os_wykresu.set_title(tytul, loc="left", fontsize=11)
    os_wykresu.set_ylabel(opis_y)
    os_wykresu.grid(color="#e6e5e1")
    for krawedz in ("top", "right"):
        os_wykresu.spines[krawedz].set_visible(False)
    os_wykresu.legend(fontsize=8.5, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False)


def narysuj_sytuacje(klucz_szklarni, warunki, temperatura_zadana, temperatura_poczatkowa,
                     czas_symulacji_godziny, tytul, nazwa_pliku):
    szklarnia = SZKLARNIE[klucz_szklarni]
    wyniki = symuluj(szklarnia, warunki, temperatura_zadana, temperatura_poczatkowa,
                     szklarnia.dobrane_wzmocnienie, szklarnia.dobrany_czas_zdwojenia,
                     okres_probkowania=10.0, czas_symulacji_godziny=czas_symulacji_godziny)
    czas = wyniki["czas_godziny"]

    figura, (os_a, os_b, os_c) = plt.subplots(3, 1, figsize=(13, 10), sharex=True)

    os_a.plot(czas, wyniki["temperatura_zadana"], "--", color="#52514e", lw=2, label="temperatura zadana")
    os_a.plot(czas, wyniki["temperatura_wewnetrzna"], color="#2a78d6", lw=2, label="temperatura w szklarni")
    os_a.plot(czas, wyniki["temperatura_bez_regulacji"], ":", color="#eb6834", lw=2, label="bez regulacji")
    os_a.plot(czas, wyniki["temperatura_zewnetrzna"], color="#1baf7a", lw=2, label="temperatura zewnętrzna")
    wyglad_osi(os_a, "a) temperatura w szklarni dąży do temperatury zadanej", "temperatura [°C]")

    os_b.plot(czas, wyniki["moc_slonca_kW"], color="#eda100", lw=2, label="dopływ: słońce")
    os_b.plot(czas, wyniki["moc_grzalki_kW"], color="#e34948", lw=2, label="dopływ: grzałka")
    os_b.plot(czas, [-m for m in wyniki["straty_przenikanie_kW"]], color="#008300", lw=2,
              label="odpływ: przenikanie przez szkło")
    os_b.plot(czas, [-m for m in wyniki["straty_okno_kW"]], color="#6250d6", lw=2, label="odpływ: wietrzenie oknem")
    os_b.axhline(0, color="#9a9994", lw=1)
    wyglad_osi(os_b, "b) bilans energii: dopływy ciepła (+) i odpływy (−)", "moc [kW]")

    os_c.plot(czas, wyniki["sterowanie"], color="#2a78d6", lw=2, label="sygnał sterujący u(n)")
    os_c.axhline(0, color="#9a9994", lw=1)
    os_c.set_ylim(STEROWANIE_MINIMALNE - 0.5, STEROWANIE_MAKSYMALNE + 0.5)
    os_c.text(0.005, 0.97, "u > 0: grzałka", transform=os_c.transAxes, va="top", color="#e34948", fontsize=9)
    os_c.text(0.005, 0.03, "u < 0: okno (u = −10 → α = 90°)", transform=os_c.transAxes, va="bottom",
              color="#6250d6", fontsize=9)
    wyglad_osi(os_c, "c) sygnał sterujący regulatora PI", "u [–]")
    os_c.set_xlabel("czas [h]")

    figura.suptitle(f"{tytul} – {szklarnia.nazwa}", fontsize=13, fontweight="bold")
    figura.tight_layout()
    figura.savefig(KATALOG_WYKRESOW / nazwa_pliku, dpi=150)
    plt.close(figura)
    return wyniki["wskazniki_jakosci"]


def narysuj_wplyw_nastaw(klucz_szklarni, nazwa_pliku):
    """Odpowiedź na skok wartości zadanej (noc, 15 -> 22 °C) dla różnych Kp i Ti."""
    szklarnia = SZKLARNIE[klucz_szklarni]
    warunki = WarunkiZewnetrzne(5.0, 0.0, 0.0)
    figura, (os_kp, os_ti) = plt.subplots(1, 2, figsize=(14, 4.5), sharey=True)
    kolory = ["#86b6ef", "#2a78d6", "#104281"]

    for kolor, wzmocnienie in zip(kolory, [1.0, szklarnia.dobrane_wzmocnienie, 20.0]):
        wyniki = symuluj(szklarnia, warunki, 22.0, 15.0, wzmocnienie, szklarnia.dobrany_czas_zdwojenia, 10.0, 1.5)
        os_kp.plot(wyniki["czas_godziny"], wyniki["temperatura_wewnetrzna"], color=kolor, lw=2,
                   label=f"Kp = {wzmocnienie:g}")
    for kolor, czas_zdwojenia in zip(kolory, [60, szklarnia.dobrany_czas_zdwojenia, 1800]):
        wyniki = symuluj(szklarnia, warunki, 22.0, 15.0, szklarnia.dobrane_wzmocnienie, czas_zdwojenia, 10.0, 1.5)
        os_ti.plot(wyniki["czas_godziny"], wyniki["temperatura_wewnetrzna"], color=kolor, lw=2,
                   label=f"Ti = {czas_zdwojenia:g} s")

    for os_wykresu, tytul in ((os_kp, f"wpływ Kp (Ti = {szklarnia.dobrany_czas_zdwojenia:g} s)"),
                              (os_ti, f"wpływ Ti (Kp = {szklarnia.dobrane_wzmocnienie:g})")):
        os_wykresu.axhline(22.0, color="#52514e", ls="--", lw=1.5, label="temperatura zadana")
        os_wykresu.set_xlabel("czas [h]")
        wyglad_osi(os_wykresu, tytul, "temperatura [°C]")
    figura.suptitle(f"dobór nastaw – odpowiedź na skok 15 → 22 °C, {szklarnia.nazwa}", fontsize=12, fontweight="bold")
    figura.tight_layout()
    figura.savefig(KATALOG_WYKRESOW / nazwa_pliku, dpi=150)
    plt.close(figura)



def narysuj_wplyw_okna(nazwa_pliku):
    """Lipiec, szklarnia ogrodnicza: temperatura dla różnych wielkości okna."""
    szklarnia_bazowa = SZKLARNIE["ogrodnicza"]
    warunki = warunki_miesiaca(7)
    figura, os_wykresu = plt.subplots(figsize=(13, 4.8))
    kolory = ["#86b6ef", "#2a78d6", "#104281"]
    for kolor, powierzchnia_okna in zip(kolory, [10, 20, 40]):
        szklarnia = replace(szklarnia_bazowa, powierzchnia_okna=powierzchnia_okna)
        wyniki = symuluj(szklarnia, warunki, 25.0, 20.0, szklarnia.dobrane_wzmocnienie,
                         szklarnia.dobrany_czas_zdwojenia, 10.0, 48.0)
        os_wykresu.plot(wyniki["czas_godziny"], wyniki["temperatura_wewnetrzna"], color=kolor, lw=2,
                        label=f"okno {powierzchnia_okna} m²")
    os_wykresu.axhline(25.0, color="#52514e", ls="--", lw=1.5, label="temperatura zadana")
    os_wykresu.plot(wyniki["czas_godziny"], wyniki["temperatura_zewnetrzna"], color="#1baf7a", lw=1.5,
                    label="temperatura zewnętrzna")
    os_wykresu.set_xlabel("czas [h]")
    wyglad_osi(os_wykresu, "większe okno – mniejsze przegrzanie po południu; przy 40 m² i Kp = 8 rano pojawiają się "
               "oscylacje", "temperatura [°C]")
    figura.suptitle("wpływ wielkości okna – szklarnia ogrodnicza, lipiec", fontsize=12, fontweight="bold")
    figura.tight_layout()
    figura.savefig(KATALOG_WYKRESOW / nazwa_pliku, dpi=150)
    plt.close(figura)


def narysuj_wplyw_okresu_probkowania(nazwa_pliku):
    """Kwiecień, szklarnia ogrodnicza: ta sama symulacja dla różnych Tp - osobny panel dla każdego Tp."""
    szklarnia = SZKLARNIE["ogrodnicza"]
    warunki = warunki_miesiaca(4)
    okresy = [10.0, 30.0, 60.0]
    figura, osie = plt.subplots(len(okresy), 1, figsize=(13, 8), sharex=True, sharey=True)
    for os_wykresu, kolor, okres in zip(osie, ["#2a78d6", "#eb6834", "#e34948"], okresy):
        wyniki = symuluj(szklarnia, warunki, 22.0, 11.0, szklarnia.dobrane_wzmocnienie,
                         szklarnia.dobrany_czas_zdwojenia, okres, 24.0)
        os_wykresu.plot(wyniki["czas_godziny"], wyniki["temperatura_wewnetrzna"], color=kolor, lw=1.2,
                        label="temperatura w szklarni")
        os_wykresu.axhline(22.0, color="#52514e", ls="--", lw=1.5, label="temperatura zadana")
        wyglad_osi(os_wykresu, f"Tp = {okres:g} s", "temperatura [°C]")
    osie[-1].set_xlabel("czas [h]")
    figura.suptitle("wpływ okresu próbkowania – szklarnia ogrodnicza, kwiecień, Kp = 8, Ti = 300 s: "
                    "przy dużym Tp regulator reaguje za rzadko i układ oscyluje", fontsize=12, fontweight="bold")
    figura.tight_layout()
    figura.savefig(KATALOG_WYKRESOW / nazwa_pliku, dpi=150)
    plt.close(figura)

if __name__ == "__main__":
    KATALOG_WYKRESOW.mkdir(exist_ok=True)
    for stary_plik in KATALOG_WYKRESOW.glob("*.png"):
        stary_plik.unlink()

    def sytuacja(klucz_szklarni, numer_miesiaca, numer):
        warunki = warunki_miesiaca(numer_miesiaca)
        p = parametry_miesiaca(numer_miesiaca)
        temperatura_poczatkowa = round(warunki.temperatura_zewnetrzna(0.0) + 5.0)
        return (klucz_szklarni, warunki, p["zadana"], temperatura_poczatkowa, 48.0,
                f"sytuacja {numer}: {p['nazwa']} (Poznań, normy 1991–2020)", f"sytuacja_{numer}_{p['nazwa'].translate(BEZ_POLSKICH_ZNAKOW)}.png")

    sytuacje = [sytuacja("ogrodnicza", 4, 1), sytuacja("ogrodnicza", 7, 2), sytuacja("mala", 1, 3)]
    for argumenty in sytuacje:
        wskazniki = narysuj_sytuacje(*argumenty)
        print(argumenty[-1], {klucz: round(wartosc, 2) for klucz, wartosc in wskazniki.items()})

    narysuj_wplyw_nastaw("ogrodnicza", "dobor_nastaw_szklarnia_ogrodnicza.png")
    print("dobor_nastaw_szklarnia_ogrodnicza.png")
    narysuj_wplyw_okna("wplyw_wielkosci_okna.png")
    narysuj_wplyw_okresu_probkowania("wplyw_okresu_probkowania.png")
    print("wplyw_wielkosci_okna.png, wplyw_okresu_probkowania.png")
