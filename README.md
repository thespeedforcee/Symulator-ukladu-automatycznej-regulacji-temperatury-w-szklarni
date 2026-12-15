# Symulator regulacji temperatury w szklarni

Projekt z przedmiotu **Podstawy Automatyki** (Politechnika Poznańska).  
**Autorki:** Sara Rachmańczuk (167898), Maria Linkowska (167906)

Symulator układu automatycznej regulacji temperatury w szklarni z interfejsem webowym w **Plotly Dash**.

---

## Uruchomienie

### Windows (PowerShell)
```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py                      # http://127.0.0.1:8050
.venv\Scripts\python.exe dobor_nastaw.py             # tabele doboru nastaw Kp, Ti
.venv\Scripts\python.exe wykresy_do_sprawozdania.py  # wykresy PNG do katalogu wykresy/
```

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
python dobor_nastaw.py
python wykresy_do_sprawozdania.py
```

---

## Struktura repozytorium

| Plik / Katalog | Zawartość |
|---|---|
| `app.py` | interfejs Plotly Dash: listy rozwijane, suwaki, przycisk „wykonaj obliczenia”, kafelki wskaźników jakości, wykresy a/b/c |
| `model_szklarni.py` | model matematyczny, czujnik z inercją I rzędu, regulator PI z anti-windup, 3 szklarnie, warunki zewnętrzne z danych klimatycznych Poznania (sinusoidy), symulacja |
| `dobor_nastaw.py` | dobór nastaw $K_p$ i $T_i$ dla każdej szklarni |
| `wykresy_do_sprawozdania.py` | generator wykresów PNG do sprawozdania (`matplotlib`) |
| `assets/styl.css` | arkusz stylów dla aplikacji Dash |
| `wykresy/` | wygenerowane wykresy PNG do sprawozdania |
| `docs/` | szkic projektu (Word) |
| `requirements.txt` | wymagane pakiety Pythona |

---

## Model matematyczny

Założenia: temperatura powietrza w całej szklarni jest taka sama, wilgotność pomijamy,
warunki zewnętrzne nie są losowe – zmieniają się jak sinusoida dzień/noc.

- **wielkość regulowana:** temperatura w szklarni $T(t)$
- **wielkość sterująca:** sygnał $u(n)$ z regulatora PI ($u > 0$ → moc grzałki, $u < 0$ → kąt otwarcia okna $\alpha$)
- **zakłócenia:** nasłonecznienie $E(t)$ i temperatura zewnętrzna $T_{zew}(t)$

### Równanie różniczkowe (bilans energii – dostarczone ciepło minus straty)

```math
C\,\frac{dT(t)}{dt} = \tau A_p E(t) + P_{grz}(t) - U A_{ob}\big(T(t) - T_{zew}(t)\big) - \rho c_p Q_{okno}(t)\big(T(t) - T_{zew}(t)\big)
```

```math
Q_{okno}(t) = \frac{\alpha(t)}{\alpha_{max}}\, w\, A_{okna}
```

### Warunki zewnętrzne

Sinusoidy zbudowane z danych klimatycznych Poznania (normy 1991–2020); najcieplej o 15:00, najzimniej o 3:00,
słońce świeci od wschodu $h_w$ przez $L$ godzin, w nocy $E = 0$:

```math
T_{\text{śr}} = \frac{T_{max} + T_{min}}{2} \qquad A_T = \frac{T_{max} - T_{min}}{2} \qquad T_{zew}(t) = T_{\text{śr}} + A_T \cos\frac{2\pi(h - 15)}{24}
```

```math
E(t) = E_{max} \sin\frac{\pi(h - h_w)}{L} \qquad h_w = 12 - \frac{L}{2}
```

### Przekształcenie do równania różnicowego i rekurencja (krok $T_p$)

```math
t = n\,T_p \qquad \frac{dT(t)}{dt} \approx \frac{T(n+1) - T(n)}{T_p}
```

```math
\begin{cases}
T(0) = T_0 \\
T(n+1) = T(n) + \dfrac{T_p}{C}\Big[\tau A_p E(n) + P_{grz}(n) - \big(U A_{ob} + \rho c_p Q_{okno}(n)\big)\big(T(n) - T_{zew}(n)\big)\Big]
\end{cases}
```

### Urządzenie pomiarowe (czujnik z inercją I rzędu, $T_{cz} = 90\ \mathrm{s}$)

```math
T_m(n+1) = T_m(n) + \frac{T_p}{T_{cz}}\big(T(n) - T_m(n)\big)
```

### Regulator PI

$u$ ograniczone do $-10 \ldots 10$, całkowanie zatrzymane w nasyceniu:

```math
e(n) = T_{zad} - T_m(n) \qquad u(n) = K_p\Big(e(n) + \frac{T_p}{T_i}\sum_{k=0}^{n} e(k)\Big)
```

```math
P_{grz}(n) = \frac{u(n)}{10}\,P_{grz,max} \quad \text{dla } u > 0 \qquad\qquad \alpha(n) = \frac{|u(n)|}{10}\,\alpha_{max} \quad \text{dla } u < 0
```

## Trzy szklarnie (lista rozwijana)

| Szklarnia | Podłoga | U [W/(m²·K)] | τ | Grzałka | Okno | Kp | Ti |
|---|---|---|---|---|---|---|---|
| mała przydomowa (szkło) | 3 × 4 m, h = 2,2 m | 6 | 0,75 | 9 kW | 3 m² | 3 | 300 s |
| ogrodnicza (szkło) | 10 × 10 m, h = 3 m | 6 | 0,7 | 45 kW | 20 m² | 8 | 300 s |
| tunel foliowy (folia podwójna) | 8 × 30 m, h = 3,5 m | 4 | 0,8 | 70 kW | 60 m² | 5 | 300 s |

Całkiem otwarte okno wymienia w = 0,5 m³ powietrza na sekundę na każdy m² okna. Wielkość okna można zmienić
suwakiem w aplikacji (0–80 m²); po wybraniu szklarni suwak ustawia się na jej domyślne okno.

## Miesiące (lista rozwijana ustawia suwaki)

Źródło T_min i T_max: średnia najniższa i najwyższa temperatura dobowa, Poznań-Ławica, normy 1991–2020,
[climatestotravel.com](https://climatestotravel.com/climate/poland/poznan); średnie miesięczne zgodne z danymi
IMGW w [Roczniku Statystycznym Poznania 2023 (GUS)](https://poznan.stat.gov.pl/download/gfx/poznan/en/defaultstronaopisowa/776/1/1/rocz_poznan_2023_dzial_01_geografia.pdf).
Długość dnia L i nasłonecznienie w południe E_max (bezchmurne niebo, 1000 W/m²·sin wysokości Słońca)
policzone dla 15. dnia miesiąca i szerokości 52,4°N.

| Miesiąc | T_min | T_max | T_śr | A_T | L | E_max | T_zad |
|---|---|---|---|---|---|---|---|
| styczeń | −2,9 | 2,1 | −0,4 | 2,5 | 8,0 h | 280 | 18 |
| luty | −2,4 | 3,7 | 0,65 | 3,05 | 9,6 h | 410 | 18 |
| marzec | 0,0 | 8,1 | 4,05 | 4,05 | 11,5 h | 570 | 20 |
| kwiecień | 4,0 | 15,0 | 9,5 | 5,5 | 13,7 h | 730 | 22 |
| maj | 8,4 | 19,8 | 14,1 | 5,7 | 15,5 h | 830 | 22 |
| czerwiec | 11,9 | 23,1 | 17,5 | 5,6 | 16,5 h | 870 | 25 |
| lipiec | 14,1 | 25,2 | 19,65 | 5,55 | 16,1 h | 860 | 25 |
| sierpień | 13,7 | 24,9 | 19,3 | 5,6 | 14,5 h | 780 | 25 |
| wrzesień | 9,6 | 19,5 | 14,55 | 4,95 | 12,4 h | 640 | 22 |
| październik | 5,4 | 13,3 | 9,35 | 3,95 | 10,3 h | 470 | 20 |
| listopad | 1,8 | 7,1 | 4,45 | 2,65 | 8,4 h | 320 | 18 |
| grudzień | −1,4 | 3,2 | 0,9 | 2,3 | 7,5 h | 250 | 18 |

Temperatury w °C, E_max w W/m².

## Dobór nastaw

Przegląd siatki Kp × Ti na dwóch próbach: skok wartości zadanej 15 → 22 °C w nocy oraz doba
kwietniowa. Odrzucamy nastawy z przeregulowaniem > 0,5 °C, liczymy sumę całek z modułu uchybu (IAE),
a spośród nastaw najwyżej 10 % gorszych od najlepszej wybieramy najłagodniejsze (najmniejsze Kp).

## Sytuacje w sprawozdaniu (48 h, dane dla Poznania)

1. Kwiecień, szklarnia ogrodnicza: nocą grzałka, w dzień okno uchyla się do ok. 39°;
   temperatura trzyma się 22 °C z odchyłką do 0,6 °C.
2. Lipiec, szklarnia ogrodnicza: w dzień okno otwarte na 90° (nasycenie) i to nie wystarcza –
   temperatura rośnie do ok. 29 °C przy zadanej 25 °C. Bez regulacji byłoby ok. 69 °C.
3. Styczeń, mała szklarnia: grzałka pracuje cały czas, okno zamknięte; temperatura 18 °C utrzymana
   z odchyłką do 0,7 °C.

Dodatkowe wykresy do wniosków (`wykresy/`):

- `wplyw_wielkosci_okna.png` – lipiec, okno 10 / 20 / 40 m²: większe okno to mniejsze przegrzanie,
  ale przy 40 m² i Kp = 8 pojawiają się oscylacje,
- `wplyw_okresu_probkowania.png` – kwiecień, Tp = 10 / 30 / 60 s: przy Tp ≥ 30 s układ oscyluje,
- `dobor_nastaw_szklarnia_ogrodnicza.png` – odpowiedź na skok dla różnych Kp i Ti.
