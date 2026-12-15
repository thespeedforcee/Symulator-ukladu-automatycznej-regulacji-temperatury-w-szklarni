# Wnioski z symulacji – regulacja temperatury w szklarni

*Autorki: Sara Rachmańczuk, Maria Linkowska – Podstawy Automatyki, Politechnika Poznańska*

Regulator PI z dobranymi nastawami utrzymuje temperaturę w szklarni z dokładnością ok. ±0,7 °C wiosną i zimą. Latem nie daje rady w południe, bo okno otwarte na 90° nie odprowadza całego ciepła od słońca – to ograniczenie urządzenia, a nie błąd regulatora. Wszystkie wyniki: krok T<sub>p</sub> = 10 s, symulacja 48 h, warunki zewnętrzne z norm klimatycznych Poznania 1991–2020.

## Sytuacja 1 – kwiecień, szklarnia ogrodnicza

Regulator działa tu tak, jak powinien: w nocy grzeje, w dzień uchyla okno, a temperatura stoi na 22 °C.

| Wielkość | Wynik |
| --- | --- |
| temperatura zewnętrzna | od 4 do 15 °C |
| dojście do T<sub>zad</sub> = 22 °C (z 11 °C) | 11 min |
| największa odchyłka po dojściu | 0,6 °C |
| okno | otwarte ok. 22 h z 48, najwyżej na 39° |
| grzałka | pracuje ok. 26 h z 48 (noce), średnio 9,9 kW, 473 kWh |
| bez regulacji | od 4 do 52 °C |

Wnioski:

- Każde z urządzeń ma swój czas: w nocy brakuje ciepła i pracuje grzałka (u > 0), w dzień słońce daje za dużo i regulator otwiera okno (u < 0). Na wykresie c) widać, jak sygnał sterujący przechodzi przez zero rano i wieczorem.
- Okno otwiera się tylko do 39°, więc ma zapas – wiosną szklarnia ogrodnicza z oknem 20 m² jest dobrze dobrana.
- Bez regulacji temperatura wahałaby się od 4 do 52 °C, czyli rośliny zamarzałyby w nocy i przegrzewały się w dzień.

![sytuacja 1: kwiecień, szklarnia ogrodnicza – wykresy a, b, c](../wykresy/sytuacja_1_kwiecien.png)

## Sytuacja 2 – lipiec, szklarnia ogrodnicza

W lipcowe popołudnie okno otwarte na 90° nie wystarcza: temperatura rośnie do 29,2 °C przy zadanej 25 °C. Regulator robi wszystko, co może – sygnał sterujący stoi na u = −10.

| Wielkość | Wynik |
| --- | --- |
| temperatura zewnętrzna | od 14,1 do 25,2 °C |
| temperatura zadana | 25 °C |
| najwyższa temperatura w szklarni | 29,2 °C, ok. 14:00 |
| powyżej 25,5 °C | ok. 15,6 h z 48 (po ok. 8 h dziennie) |
| okno otwarte na 90° (nasycenie) | ok. 16,7 h z 48 |
| grzałka | tylko w nocy, 200 kWh |
| bez regulacji | do 69 °C |

Wnioski:

- To jest **nasycenie elementu wykonawczego** – odpowiednik zaworu, którego nie da się bardziej otworzyć. Regulator nie może dać więcej niż u = −10, więc uchyb przez kilka godzin jest ujemny i regulator tylko czeka.
- Oknem nie da się zejść poniżej temperatury zewnętrznej, a w lipcu o 15:00 na zewnątrz jest ponad 25 °C. Im bliżej T<sub>zew</sub> jest T<sub>zad</sub>, tym słabiej okno chłodzi, bo strata P<sub>okno</sub> zależy od różnicy T − T<sub>zew</sub>.
- Mimo nasycenia regulacja i tak bardzo pomaga: zamiast 69 °C jest najwyżej 29 °C.
- Żeby utrzymać 25 °C latem, trzeba by większego okna (patrz wpływ wielkości okna niżej) albo innego urządzenia, np. cieniowania – tego nie ma w modelu.

![sytuacja 2: lipiec, szklarnia ogrodnicza – wykresy a, b, c](../wykresy/sytuacja_2_lipiec.png)

## Sytuacja 3 – styczeń, mała szklarnia

Zimą regulator steruje tylko grzałką: okno ani razu się nie otwiera, a temperatura trzyma się 18 °C.

| Wielkość | Wynik |
| --- | --- |
| temperatura zewnętrzna | od −2,9 do 2,1 °C |
| dojście do T<sub>zad</sub> = 18 °C (z 4 °C) | 9 min |
| największa odchyłka po dojściu | 0,7 °C |
| okno | zamknięte przez całe 48 h |
| grzałka | pracuje bez przerwy, średnio 4,2 kW z 9 kW (ok. 47 %), 202 kWh |
| bez regulacji | od −2,9 do 11,2 °C |

Wnioski:

- Słońce w styczniu świeci tylko ok. 8 h i nisko (do 280 W/m²), więc nawet w południe nie przegrzewa szklarni – sygnał sterujący jest zawsze dodatni.
- Grzałka ma zapas mocy (pracuje średnio na połowę), więc regulator nie wchodzi w nasycenie i utrzymuje temperaturę dokładnie.
- W dzień, gdy grzeje słońce, regulator sam zmniejsza moc grzałki – widać to na wykresie bilansu b): dopływ od słońca rośnie, a dopływ z grzałki maleje.
- Bez ogrzewania szklarnia w nocy wychłodziłaby się prawie do temperatury zewnętrznej, czyli poniżej zera.

![sytuacja 3: styczeń, mała szklarnia – wykresy a, b, c](../wykresy/sytuacja_3_styczen.png)

## Wpływ wielkości okna

Większe okno zmniejsza letnie przegrzanie, ale przy tych samych nastawach regulatora zbyt duże okno powoduje oscylacje. Szklarnia ogrodnicza, lipiec, T<sub>zad</sub> = 25 °C, K<sub>p</sub> = 8, T<sub>i</sub> = 300 s:

| Powierzchnia okna | Najwyższa temperatura | Powyżej 25,5 °C (z 48 h) | Okno na 90° (z 48 h) |
| --- | --- | --- | --- |
| 5 m² | 38,1 °C | 23,5 h | 24,2 h |
| 10 m² | 32,6 °C | 19,8 h | 20,7 h |
| 20 m² (domyślne) | 29,2 °C | 15,6 h | 16,7 h |
| 40 m² | 27,2 °C | 11,3 h | 12,8 h |
| 60 m² | 26,6 °C | 10,3 h | 10,9 h |

Wnioski:

- Podwojenie okna z 20 do 40 m² obniża szczyt temperatury o 2 °C, ale dalej z 40 do 60 m² już tylko o 0,6 °C. Okno nie zejdzie poniżej temperatury zewnętrznej, więc każdy kolejny metr daje coraz mniej.
- Za małe okno nie wystarcza nawet wiosną: przy 5 m² w kwietniu temperatura dochodzi do 25,7 °C przy zadanej 22 °C, a przy 10 m² okno musi otwierać się aż do 77°.
- Większe okno to większe wzmocnienie obiektu po stronie chłodzenia. Przy 40 m² i K<sub>p</sub> = 8 temperatura rano, przy przełączaniu z grzania na okno, oscyluje o ±0,4 °C, a przy 60 m² o ±0,9 °C. Po zmniejszeniu K<sub>p</sub> do 3 oscylacje znikają – **nastawy trzeba dobierać do obiektu**, a zmiana okna zmienia obiekt.

![wpływ wielkości okna – lipiec, okno 10, 20 i 40 m²](../wykresy/wplyw_wielkosci_okna.png)

## Dobór nastaw regulatora

Nastawy K<sub>p</sub> = 8 i T<sub>i</sub> = 300 s dla szklarni ogrodniczej dają najmniejszy uchyb bez dużego przeregulowania i bez oscylacji. Próba: nagrzewanie w nocy z 15 do 22 °C, na zewnątrz 5 °C, brak słońca:

| K<sub>p</sub> | T<sub>i</sub> | Przeregulowanie | Całka modułu uchybu (IAE) | Zachowanie |
| --- | --- | --- | --- | --- |
| 1 | 300 s | 1,65 °C | 0,90 °C·h | za słaby – przestrzela i wolno wraca |
| **8** | **300 s** | **0,39 °C** | **0,50 °C·h** | **wybrane – szybko i bez oscylacji** |
| 20 | 300 s | 0,81 °C | 0,57 °C·h | za mocny – sygnał sterujący skacze |
| 8 | 60 s | 0,91 °C | 2,50 °C·h | za małe T<sub>i</sub> – ciągłe oscylacje |
| 8 | 1800 s | 0,29 °C | 0,74 °C·h | za duże T<sub>i</sub> – wolno usuwa uchyb |

Wnioski:

- We wszystkich próbach temperatura dochodzi do zadanej w ok. 8 min, bo na początku grzałka i tak pracuje na 100 %. Nastawy decydują o tym, co dzieje się potem: jak bardzo temperatura przestrzeli i czy się uspokoi.
- Za małe K<sub>p</sub> sprawia, że część P reaguje słabo, a część całkująca nadrabia za późno i przestrzela. Za duże K<sub>p</sub> sprawia, że mała zmiana temperatury powoduje duży skok sterowania.
- Za małe T<sub>i</sub> sprawia, że suma uchybów rośnie za szybko i regulator na zmianę grzeje i wietrzy. Za duże T<sub>i</sub> sprawia, że regulator długo pamięta stary uchyb i powoli wraca do zadanej.
- Dla małej szklarni najlepsze wyszło K<sub>p</sub> = 3, a dla tunelu K<sub>p</sub> = 5 (T<sub>i</sub> = 300 s w obu). Każdy obiekt potrzebuje własnych nastaw.

![dobór nastaw – odpowiedź na skok 15 → 22 °C dla różnych Kp i Ti](../wykresy/dobor_nastaw_szklarnia_ogrodnicza.png)

## Wpływ okresu próbkowania

Okres próbkowania musi być mały w porównaniu z szybkością zmian w obiekcie, inaczej regulator reaguje za późno i układ zaczyna oscylować. Szklarnia ogrodnicza, kwiecień, K<sub>p</sub> = 8, T<sub>i</sub> = 300 s:

| T<sub>p</sub> | Największa odchyłka po dojściu | Całka modułu uchybu (IAE) | Zachowanie |
| --- | --- | --- | --- |
| 1 s | 0,50 °C | 1,40 °C·h | stabilnie |
| 10 s (domyślne) | 0,62 °C | 1,42 °C·h | stabilnie |
| 30 s | 4,13 °C | 33,8 °C·h | oscyluje w dzień, gdy pracuje okno |
| 60 s | 9,75 °C | 112 °C·h | oscyluje cały czas |

Wnioski:

- Między 1 s a 10 s różnica jest niewielka, więc T<sub>p</sub> = 10 s wystarcza, a obliczenia idą 10 razy szybciej.
- Przy T<sub>p</sub> = 30 s układ jest stabilny w nocy (grzałka), a oscyluje w dzień (okno). Otwarte okno szybciej zmienia temperaturę niż grzałka, więc wymaga częstszego próbkowania.
- Przy T<sub>p</sub> = 60 s regulator przez całą minutę trzyma to samo sterowanie, a temperatura w tym czasie mocno się zmienia. Kolejna decyzja przychodzi za późno i przesadza w drugą stronę.

![wpływ okresu próbkowania – Tp = 10, 30 i 60 s](../wykresy/wplyw_okresu_probkowania.png)

## Podsumowanie

1. Model z bilansu energii (dostarczone ciepło minus straty) i regulator PI odtwarzają to, co dzieje się w prawdziwej szklarni: w nocy trzeba grzać, w dzień wietrzyć, a bez regulacji temperatura waha się od mrozu do ponad 50 °C.
2. Gdy urządzenia mają zapas mocy (kwiecień, styczeń), regulator PI trzyma temperaturę zadaną z dokładnością ok. ±0,7 °C, a część całkująca usuwa uchyb ustalony.
3. Gdy urządzenie jest w nasyceniu (lipiec, okno otwarte na 90°), żadne nastawy nie pomogą – trzeba zmienić obiekt, np. powiększyć okno.
4. Nastawy K<sub>p</sub> i T<sub>i</sub> trzeba dobrać do każdego obiektu osobno. Te same nastawy przy większym oknie dają oscylacje.
5. Okres próbkowania musi być mały w porównaniu z tym, jak szybko zmienia się temperatura: T<sub>p</sub> = 10 s działa dobrze, a T<sub>p</sub> ≥ 30 s prowadzi do oscylacji.
