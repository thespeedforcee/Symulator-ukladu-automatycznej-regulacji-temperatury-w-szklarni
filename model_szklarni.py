"""
Model matematyczny szklarni i układu automatycznej regulacji temperatury.

Proces: szklarnię nagrzewa słońce i grzałka, ciepło ucieka przez szkło
(przenikanie) i przez otwarte okno do wietrzenia. Temperatura powietrza
w całej szklarni jest taka sama, wilgotność pomijamy.

Równanie różniczkowe (bilans energii):

    C * dT(t)/dt = P_sl(t) + P_grz(t) - P_ob(t) - P_okno(t)

    P_sl   = tau * A_p * E(t)                          ciepło od słońca
    P_ob   = U * A_ob * (T(t) - T_zew(t))              przenikanie przez szkło
    P_okno = rho * c_p * Q_okno(t) * (T(t) - T_zew(t)) ciepło uciekające przez okno
    Q_okno = alfa(t) / alfa_max * Q_okno_max,  Q_okno_max = w * A_okna

Warunki rzeczywiste (bez losowości) - sinusoidy dzień/noc z danych klimatycznych
Poznania 1991-2020 (średnia najniższa i najwyższa temperatura dobowa w danym miesiącu):

    T_sr = (T_max + T_min) / 2,   A_T = (T_max - T_min) / 2
    T_zew(t) = T_sr + A_T * cos(2*pi*(h - 15) / 24)     najcieplej o 15:00, najzimniej o 3:00
    E(t)     = E_max * sin(pi*(h - h_w) / L)  od wschodu h_w = 12 - L/2 przez L godzin, w nocy 0

Równanie różnicowe -> rekurencja (krok Tp):

    T(n+1) = T(n) + Tp/C * [P_sl(n) + P_grz(n) - (U*A_ob + rho*c_p*Q_okno(n)) * (T(n) - T_zew(n))]

Urządzenie pomiarowe (czujnik z inercją I rzędu):

    T_m(n+1) = T_m(n) + Tp/T_cz * (T(n) - T_m(n))

Regulator PI:

    e(n) = T_zad - T_m(n)
    u(n) = Kp * (e(n) + Tp/Ti * suma e(k) dla k = 0..n),  u w [-10, 10]
    u > 0 -> grzałka:  P_grz = u/10 * P_grz_max
    u < 0 -> okno:     alfa  = |u|/10 * alfa_max
"""

from dataclasses import dataclass
import math


# ---------------------------------------------------------------------------
# Stałe
# ---------------------------------------------------------------------------
GESTOSC_POWIETRZA = 1.2               # rho [kg/m^3]
CIEPLO_WLASCIWE_POWIETRZA = 1005.0    # c_p [J/(kg*K)]
SEKUND_W_GODZINIE = 3600.0

STALA_CZASOWA_CZUJNIKA = 90.0         # T_cz [s]
PREDKOSC_WYMIANY_PRZEZ_OKNO = 0.5     # w [m/s] - średnia prędkość powietrza w całkiem otwartym oknie
MAKSYMALNY_KAT_OKNA = 90.0            # alfa_max [stopnie]

STEROWANIE_MINIMALNE = -10.0          # u_min
STEROWANIE_MAKSYMALNE = 10.0          # u_max


# ---------------------------------------------------------------------------
# Obiekt regulacji: trzy szklarnie do wyboru z listy rozwijanej
# ---------------------------------------------------------------------------
@dataclass
class Szklarnia:
    nazwa: str
    dlugosc: float                               # [m]
    szerokosc: float                             # [m]
    wysokosc: float                              # [m]
    wspolczynnik_przenikania_ciepla: float       # U [W/(m^2*K)]
    przepuszczalnosc_promieniowania: float       # tau [-]
    pojemnosc_cieplna_na_metr_kwadratowy: float  # rośliny, gleba, konstrukcja [J/(K*m^2)]
    maksymalna_moc_grzalki: float                # P_grz_max [W]
    powierzchnia_okna: float                     # A_okna [m^2]
    dobrane_wzmocnienie: float                   # Kp z doboru nastaw [1/°C]
    dobrany_czas_zdwojenia: float                # Ti z doboru nastaw [s]

    @property
    def powierzchnia_podlogi(self):
        return self.dlugosc * self.szerokosc

    @property
    def powierzchnia_obudowy(self):
        """Dach + cztery ściany (dach uproszczony do płaskiego)."""
        return self.powierzchnia_podlogi + 2 * (self.dlugosc + self.szerokosc) * self.wysokosc

    @property
    def objetosc_powietrza(self):
        return self.powierzchnia_podlogi * self.wysokosc

    @property
    def pojemnosc_cieplna(self):
        """C [J/K] = powietrze + wnętrze."""
        pojemnosc_powietrza = self.objetosc_powietrza * GESTOSC_POWIETRZA * CIEPLO_WLASCIWE_POWIETRZA
        return pojemnosc_powietrza + self.pojemnosc_cieplna_na_metr_kwadratowy * self.powierzchnia_podlogi

    @property
    def maksymalny_przeplyw_przez_okno(self):
        """Q_okno_max = w * A_okna [m^3/s]"""
        return PREDKOSC_WYMIANY_PRZEZ_OKNO * self.powierzchnia_okna


SZKLARNIE = {
    "mala": Szklarnia(
        nazwa="mała szklarnia przydomowa (szkło, 3 × 4 m)",
        dlugosc=4.0, szerokosc=3.0, wysokosc=2.2,
        wspolczynnik_przenikania_ciepla=6.0, przepuszczalnosc_promieniowania=0.75,
        pojemnosc_cieplna_na_metr_kwadratowy=15_000.0,
        maksymalna_moc_grzalki=9_000.0, powierzchnia_okna=3.0,
        dobrane_wzmocnienie=3.0, dobrany_czas_zdwojenia=300.0,
    ),
    "ogrodnicza": Szklarnia(
        nazwa="szklarnia ogrodnicza (szkło, 10 × 10 m)",
        dlugosc=10.0, szerokosc=10.0, wysokosc=3.0,
        wspolczynnik_przenikania_ciepla=6.0, przepuszczalnosc_promieniowania=0.7,
        pojemnosc_cieplna_na_metr_kwadratowy=15_000.0,
        maksymalna_moc_grzalki=45_000.0, powierzchnia_okna=20.0,
        dobrane_wzmocnienie=8.0, dobrany_czas_zdwojenia=300.0,
    ),
    "tunel": Szklarnia(
        nazwa="tunel foliowy (folia podwójna, 8 × 30 m)",
        dlugosc=30.0, szerokosc=8.0, wysokosc=3.5,
        wspolczynnik_przenikania_ciepla=4.0, przepuszczalnosc_promieniowania=0.8,
        pojemnosc_cieplna_na_metr_kwadratowy=15_000.0,
        maksymalna_moc_grzalki=70_000.0, powierzchnia_okna=60.0,
        dobrane_wzmocnienie=5.0, dobrany_czas_zdwojenia=300.0,
    ),
}


# ---------------------------------------------------------------------------
# Warunki zewnętrzne - sinusoidy dzień/noc (bez losowości)
# ---------------------------------------------------------------------------
@dataclass
class WarunkiZewnetrzne:
    srednia_temperatura_zewnetrzna: float    # T_sr [°C]
    amplituda_temperatury: float             # A_T [°C]
    maksymalne_naslonecznienie: float        # E_max [W/m^2], w południe
    dlugosc_dnia: float = 12.0               # L [h] - od wschodu do zachodu słońca
    godzina_startu: float = 0.0              # o której godzinie zaczyna się symulacja

    def godzina(self, czas):
        return (self.godzina_startu + czas / SEKUND_W_GODZINIE) % 24.0

    def temperatura_zewnetrzna(self, czas):
        """T_zew = T_sr + A_T * cos(2*pi*(h - 15)/24): najcieplej o 15:00, najzimniej o 3:00."""
        return (self.srednia_temperatura_zewnetrzna
                + self.amplituda_temperatury * math.cos(2 * math.pi * (self.godzina(czas) - 15.0) / 24.0))

    def naslonecznienie(self, czas):
        """E = E_max * sin(pi*(h - h_w)/L) od wschodu h_w = 12 - L/2 do zachodu h_w + L, w nocy 0."""
        godzina = self.godzina(czas)
        wschod = 12.0 - self.dlugosc_dnia / 2.0
        if wschod <= godzina <= wschod + self.dlugosc_dnia:
            return self.maksymalne_naslonecznienie * math.sin(math.pi * (godzina - wschod) / self.dlugosc_dnia)
        return 0.0


# Dane klimatyczne Poznania (stacja Poznań-Ławica, normy 1991-2020):
# średnia najniższa i najwyższa temperatura dobowa w miesiącu - climatestotravel.com/climate/poland/poznan
# (średnie miesięczne zgodne z danymi IMGW w Roczniku Statystycznym Poznania, GUS 2023).
# Długość dnia i nasłonecznienie w południe przy bezchmurnym niebie policzone dla 15. dnia miesiąca
# i szerokości 52,4°N: E_max = 1000 W/m^2 * sin(wysokość Słońca w południe).
MIESIACE = {
    #  klucz: (nazwa, T_min, T_max, L [h], E_max [W/m^2], zalecana T_zad [°C])
    1: ("styczeń", -2.9, 2.1, 8.0, 280, 18.0),
    2: ("luty", -2.4, 3.7, 9.6, 410, 18.0),
    3: ("marzec", 0.0, 8.1, 11.5, 570, 20.0),
    4: ("kwiecień", 4.0, 15.0, 13.7, 730, 22.0),
    5: ("maj", 8.4, 19.8, 15.5, 830, 22.0),
    6: ("czerwiec", 11.9, 23.1, 16.5, 870, 25.0),
    7: ("lipiec", 14.1, 25.2, 16.1, 860, 25.0),
    8: ("sierpień", 13.7, 24.9, 14.5, 780, 25.0),
    9: ("wrzesień", 9.6, 19.5, 12.4, 640, 22.0),
    10: ("październik", 5.4, 13.3, 10.3, 470, 20.0),
    11: ("listopad", 1.8, 7.1, 8.4, 320, 18.0),
    12: ("grudzień", -1.4, 3.2, 7.5, 250, 18.0),
}


def parametry_miesiaca(numer):
    """Zwraca słownik: nazwa, T_sr, A_T, L, E_max, zalecana T_zad."""
    nazwa, t_min, t_max, dlugosc_dnia, slonce, zadana = MIESIACE[numer]
    return {
        "nazwa": nazwa,
        "srednia": round((t_max + t_min) / 2.0, 2),
        "amplituda": round((t_max - t_min) / 2.0, 2),
        "dlugosc_dnia": dlugosc_dnia,
        "slonce": slonce,
        "zadana": zadana,
    }


def warunki_miesiaca(numer, godzina_startu=0.0):
    p = parametry_miesiaca(numer)
    return WarunkiZewnetrzne(p["srednia"], p["amplituda"], p["slonce"], p["dlugosc_dnia"], godzina_startu)


# ---------------------------------------------------------------------------
# Regulator PI
# ---------------------------------------------------------------------------
class RegulatorPI:
    """u(n) = Kp * (e(n) + Tp/Ti * suma e(k)), ograniczone do [u_min, u_max].
    Gdy u jest w nasyceniu, suma uchybów nie rośnie dalej (anti-windup)."""

    def __init__(self, wzmocnienie, czas_zdwojenia, okres_probkowania):
        self.wzmocnienie = wzmocnienie
        self.czas_zdwojenia = czas_zdwojenia
        self.okres_probkowania = okres_probkowania
        self.suma_uchybow = 0.0

    def oblicz_sterowanie(self, uchyb):
        suma_z_biezacym = self.suma_uchybow + uchyb
        sterowanie = self.wzmocnienie * (uchyb + self.okres_probkowania / self.czas_zdwojenia * suma_z_biezacym)
        sterowanie_ograniczone = min(max(sterowanie, STEROWANIE_MINIMALNE), STEROWANIE_MAKSYMALNE)
        if sterowanie == sterowanie_ograniczone:
            self.suma_uchybow = suma_z_biezacym
        return sterowanie_ograniczone


def zamien_sterowanie_na_urzadzenia(sterowanie, szklarnia):
    """u > 0 -> grzałka, u < 0 -> okno (liniowo, prosta przez 2 punkty jak Qd(alfa) w zbiorniku).
    Zwraca (moc_grzalki [W], kat_otwarcia_okna [stopnie])."""
    if sterowanie >= 0:
        return szklarnia.maksymalna_moc_grzalki * sterowanie / STEROWANIE_MAKSYMALNE, 0.0
    return 0.0, MAKSYMALNY_KAT_OKNA * sterowanie / STEROWANIE_MINIMALNE


# ---------------------------------------------------------------------------
# Symulacja
# ---------------------------------------------------------------------------
def skladniki_bilansu(temperatura_wewnetrzna, temperatura_zewnetrzna, naslonecznienie,
                      moc_grzalki, kat_otwarcia_okna, szklarnia):
    """Zwraca moce [W]: (słońce, grzałka, przenikanie przez szkło, okno)."""
    roznica_temperatur = temperatura_wewnetrzna - temperatura_zewnetrzna
    przeplyw_przez_okno = kat_otwarcia_okna / MAKSYMALNY_KAT_OKNA * szklarnia.maksymalny_przeplyw_przez_okno
    moc_slonca = szklarnia.przepuszczalnosc_promieniowania * szklarnia.powierzchnia_podlogi * naslonecznienie
    straty_przenikanie = szklarnia.wspolczynnik_przenikania_ciepla * szklarnia.powierzchnia_obudowy * roznica_temperatur
    straty_okno = GESTOSC_POWIETRZA * CIEPLO_WLASCIWE_POWIETRZA * przeplyw_przez_okno * roznica_temperatur
    return moc_slonca, moc_grzalki, straty_przenikanie, straty_okno


def symuluj(szklarnia, warunki, temperatura_zadana, temperatura_poczatkowa,
            wzmocnienie, czas_zdwojenia, okres_probkowania, czas_symulacji_godziny,
            regulacja_wlaczona=True):
    liczba_krokow = int(czas_symulacji_godziny * SEKUND_W_GODZINIE / okres_probkowania)
    regulator = RegulatorPI(wzmocnienie, czas_zdwojenia, okres_probkowania)
    pojemnosc_cieplna = szklarnia.pojemnosc_cieplna

    wyniki = {klucz: [] for klucz in (
        "czas_godziny", "temperatura_wewnetrzna", "temperatura_bez_regulacji", "temperatura_zadana",
        "temperatura_zewnetrzna", "temperatura_zmierzona", "naslonecznienie", "uchyb", "sterowanie",
        "kat_otwarcia_okna", "moc_slonca_kW", "moc_grzalki_kW", "straty_przenikanie_kW", "straty_okno_kW")}

    temperatura_wewnetrzna = temperatura_poczatkowa
    temperatura_bez_regulacji = temperatura_poczatkowa
    temperatura_zmierzona = temperatura_poczatkowa

    for numer_kroku in range(liczba_krokow + 1):
        czas = numer_kroku * okres_probkowania
        naslonecznienie = warunki.naslonecznienie(czas)
        temperatura_zewnetrzna = warunki.temperatura_zewnetrzna(czas)

        uchyb = temperatura_zadana - temperatura_zmierzona
        sterowanie = regulator.oblicz_sterowanie(uchyb) if regulacja_wlaczona else 0.0
        moc_grzalki, kat_otwarcia_okna = zamien_sterowanie_na_urzadzenia(sterowanie, szklarnia)

        moc_slonca, moc_grzalki, straty_przenikanie, straty_okno = skladniki_bilansu(
            temperatura_wewnetrzna, temperatura_zewnetrzna, naslonecznienie,
            moc_grzalki, kat_otwarcia_okna, szklarnia)

        wyniki["czas_godziny"].append(czas / SEKUND_W_GODZINIE)
        wyniki["temperatura_wewnetrzna"].append(temperatura_wewnetrzna)
        wyniki["temperatura_bez_regulacji"].append(temperatura_bez_regulacji)
        wyniki["temperatura_zadana"].append(temperatura_zadana)
        wyniki["temperatura_zewnetrzna"].append(temperatura_zewnetrzna)
        wyniki["temperatura_zmierzona"].append(temperatura_zmierzona)
        wyniki["naslonecznienie"].append(naslonecznienie)
        wyniki["uchyb"].append(uchyb)
        wyniki["sterowanie"].append(sterowanie)
        wyniki["kat_otwarcia_okna"].append(kat_otwarcia_okna)
        wyniki["moc_slonca_kW"].append(moc_slonca / 1000.0)
        wyniki["moc_grzalki_kW"].append(moc_grzalki / 1000.0)
        wyniki["straty_przenikanie_kW"].append(straty_przenikanie / 1000.0)
        wyniki["straty_okno_kW"].append(straty_okno / 1000.0)

        # czujnik: T_m(n+1) = T_m(n) + Tp/T_cz * (T(n) - T_m(n))
        temperatura_zmierzona += okres_probkowania / STALA_CZASOWA_CZUJNIKA * (temperatura_wewnetrzna - temperatura_zmierzona)

        # rekurencja: T(n+1) = T(n) + Tp/C * [dopływy - odpływy]
        bilans_mocy = moc_slonca + moc_grzalki - straty_przenikanie - straty_okno
        temperatura_wewnetrzna += okres_probkowania / pojemnosc_cieplna * bilans_mocy

        # ta sama szklarnia bez regulacji (grzałka wyłączona, okno zamknięte) - do porównania
        slonce, _, przenikanie, _ = skladniki_bilansu(temperatura_bez_regulacji, temperatura_zewnetrzna,
                                                      naslonecznienie, 0.0, 0.0, szklarnia)
        temperatura_bez_regulacji += okres_probkowania / pojemnosc_cieplna * (slonce - przenikanie)

    wyniki["wskazniki_jakosci"] = oblicz_wskazniki_jakosci(wyniki, okres_probkowania)
    return wyniki


def oblicz_wskazniki_jakosci(wyniki, okres_probkowania):
    uchyby = [zadana - rzeczywista for zadana, rzeczywista
              in zip(wyniki["temperatura_zadana"], wyniki["temperatura_wewnetrzna"])]
    czasy = wyniki["czas_godziny"]
    temperatura_zadana = wyniki["temperatura_zadana"][0]
    temperatura_poczatkowa = wyniki["temperatura_wewnetrzna"][0]

    if temperatura_zadana >= temperatura_poczatkowa:
        przeregulowanie = max(0.0, max(wyniki["temperatura_wewnetrzna"]) - temperatura_zadana)
    else:
        przeregulowanie = max(0.0, temperatura_zadana - min(wyniki["temperatura_wewnetrzna"]))

    # czas regulacji: od startu do chwili, gdy temperatura pierwszy raz wejdzie w pasmo ±0,5 °C
    tolerancja = 0.5
    w_pasmie = [czas for czas, uchyb in zip(czasy, uchyby) if abs(uchyb) <= tolerancja]
    czas_regulacji_minuty = w_pasmie[0] * 60.0 if w_pasmie else float("nan")

    return {
        "przeregulowanie": przeregulowanie,
        "czas_regulacji_minuty": czas_regulacji_minuty,
        "maksymalny_uchyb_po_ustaleniu": max((abs(u) for c, u in zip(czasy, uchyby)
                                             if w_pasmie and c >= w_pasmie[0]), default=float("nan")),
        "calka_modulu_uchybu": sum(abs(uchyb) for uchyb in uchyby) * okres_probkowania / SEKUND_W_GODZINIE,
        "energia_grzania_kWh": sum(wyniki["moc_grzalki_kW"]) * okres_probkowania / SEKUND_W_GODZINIE,
        "maksymalna_temperatura_bez_regulacji": max(wyniki["temperatura_bez_regulacji"]),
        "minimalna_temperatura_bez_regulacji": min(wyniki["temperatura_bez_regulacji"]),
    }
