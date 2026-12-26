[English](README.md) | **Polski**

![Narysowane Słońce ma tyle plam, ile wynika z liczby plam, a obok krzywa od 1749 do 2026 roku przesuwa się pod pisakiem](docs/assets/banner.webp)

[![CI](https://github.com/hapole0n/sunspots/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/sunspots/actions/workflows/ci.yml)
[![Kod: MIT](https://img.shields.io/badge/kod-MIT-000080)](LICENSE)
[![Dane: CC BY-NC 4.0](https://img.shields.io/badge/dane-CC%20BY--NC%204.0-f2b233)](src/sunspots/data/NOTICE.md)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-008080)](pyproject.toml)

# Plamy na Słońcu od 1749 roku

Miesięczna liczba plam słonecznych z ośrodka SILSO w Brukseli sięga 1749 roku. Rośnie i maleje mniej więcej co jedenaście lat.
To repozytorium znajduje w niej 25 cykli, sprawdza, które okresy są prawdziwe, i prognozuje następne pięć lat.

W teście prognoza myli się **średnio o 24,6**. Startuje z 269 miesięcy od 1954 do 2021 roku, a te prognozy zachodzą na siebie
i obejmują tylko siedem cykli. Metoda z 1949 roku (McNish i Lincoln) jest równie dobra: 24,8. Powtórzenie średniego cyklu myli się
o 33,2, a powtórzenie ostatniego cyklu o 42,9. Przewaga nad średnim cyklem jest duża w pierwszych dwóch latach, a po 31
miesiącach nie da się jej już wykazać.

*Słońce w filmie jest rysunkiem. Ma tyle grup i plam, ile wynika z liczby dla danego miesiąca: dziesięć za grupę i jeden za plamę,
a poniżej 11 żadnej. Położenie plam jest losowe, tylko szerokość na tarczy zmienia się tak, jak zwykle w cyklu.*

![Trzy narysowane Słońca w tej samej odległości od minimum: cykl 6, najsłabszy, cykl 19, najsilniejszy, i cykl 25](docs/assets/three_suns.webp)

## Pięć lat naprzód

![Kolejne prognozy od 1954 roku z przedziałem 80% i wartościami, które przyszły później](docs/assets/rolling.webp)

*Czerwona linia to prognoza z danych do czarnej kreski, szara pokazuje, co było potem. Film pokazuje też nietrafione prognozy.*

Porównanie obejmuje sześć metod i cztery proste reguły. Co trzeci miesiąc metoda dostaje szereg do tego miesiąca i podaje następne
60 miesięcy. O wyborze metody zdecydowały miesiące startu od 1850 do 1949 roku (cykle od 9 do 18), a test obejmuje cykle od 19
do 25.

| Metoda | Przed 1954, 397 startów | Test, 269 startów | 1 rok | 2 lata | 3 lata | 5 lat |
|---|---|---|---|---|---|---|
| Nic się nie zmienia | 57,0 | 69,2 | 33,3 | 61,9 | 86,3 | 109,1 |
| Średnia wszystkich miesięcy do tej pory | 48,4 | 58,9 | 60,3 | 60,3 | 59,2 | 54,6 |
| Jeszcze raz ostatni cykl | 31,3 | 42,9 | 41,3 | 43,2 | 45,1 | 43,4 |
| Średni cykl | 30,9 | 33,2 | 32,8 | 34,5 | 34,4 | 31,8 |
| Średni cykl z poprawką (McNish i Lincoln, 1949) | 25,4 | 24,8 | 16,7 | 25,5 | 30,3 | 32,0 |
| Autoregresja, 2 lata pamięci | 28,0 | 30,6 | 19,2 | 31,3 | 38,7 | 40,2 |
| Autoregresja, 5 lat | 26,1 | 27,3 | 19,2 | 31,3 | 34,7 | 30,2 |
| **Autoregresja, 11 lat (wybrana)** | **24,4** | **24,6** | 18,1 | 27,3 | 29,9 | 29,4 |
| Model w przestrzeni stanów, jedna fala | 27,6 | 33,7 | 19,3 | 32,3 | 43,0 | 45,0 |
| Model w przestrzeni stanów, dwie fale | 27,8 | 35,6 | 20,2 | 35,7 | 47,2 | 43,3 |

*Średni błąd bezwzględny wygładzonej liczby plam. Średnia prawdziwych wartości w teście to 90,9. Cztery ostatnie kolumny dotyczą
testu.*

![Błędy w kolejnych miesiącach prognozy i różnica względem średniego cyklu w każdym cyklu](docs/assets/errors.png)

- Wybrana metoda jest lepsza od średniego cyklu o 8,6, z przedziałem 95% od 2,6 do 13,5. Wygrywa w sześciu z siedmiu cykli,
  przegrywa w cyklu 20.
- Na dwa lata naprzód nadal jest lepsza, o 7,3 (przedział od 1,4 do 13,6). Od 32. miesiąca przedział zawiera zero.
- Metoda z 1949 roku jest równie dobra. Błąd wybranej metody minus jej błąd to -0,2, przedział od -3,0 do 3,2, więc test nie
  rozstrzyga, która z nich jest lepsza.
- Oba modele w przestrzeni stanów wyprzedzały średni cykl o około 3 przed 1954 rokiem. W teście są za nim.
- Przedział 80% pochodzi z błędów sprzed 1954 roku. W teście objął prawdziwą wartość w 79,1% przypadków.

### Następne pięć lat

![Prognoza od kwietnia 2026 do kwietnia 2031 z przedziałem](docs/assets/next_years.png)

Ostatnia wygładzona wartość to 88,6, z kwietnia 2026. Na kwiecień 2027 prognoza podaje 50 (przedział 80% od 25 do 79), na kwiecień
2028 podaje 22 (od 0 do 65). Dla kwietnia 2031 przedział sięga od 0 do 87, więc o następnym maksimum mówi mało, a o jego dacie nic.

## Co prognoza może wiedzieć

Dwie rzeczy sprawiają, że takie prognozy wyglądają lepiej, niż są.

1. **Szereg jest wygładzony po 13 miesiącach.** Wartość z kwietnia 2026 wymaga obserwacji do października 2026. Ostatnia znana
   wartość ma więc zawsze pół roku, a "12 miesięcy naprzód" to około sześciu miesięcy od dziś.
2. **Minimum widać dopiero po fakcie.** Program uznaje minimum wtedy, gdy krzywa dostatecznie wzrośnie, a to trwa od 3 do 23
   miesięcy. Przy maksimum trwa to od 8 do 37. Każda prognoza dostaje tylko te minima, które były pewne w miesiącu startu. Gdy
   średni cykl dowiaduje się o każdym minimum od razu, jego błąd spada z 33,2 do 31,8, ale to byłoby oszustwo.

Jeden z testów podmienia przyszłość szeregu i sprawdza, że żadna prognoza się nie zmienia. Drugi ucina szereg w 31 miejscach
i sprawdza, że program znajduje dokładnie to, co było do tej pory pewne.

## Które okresy są prawdziwe

![Periodogram, gdy szereg rośnie z 31 do 277 lat, a szczyt w pobliżu 11 lat robi się ostry](docs/assets/spectrum.webp)

Same powolne zmiany losowe, czyli szum czerwony, też rysują fale. Program symuluje 4000 takich szeregów z pamięcią prawdziwego
szeregu i sprawdza, jak wysokie szczyty daje sam przypadek. Szczyt się wyróżnia, gdy jest 8,6 razy wyższy od spodziewanego szumu.

| Okres | Ile razy ponad szum | Szansa w szumie czerwonym |
|---|---|---|
| 10,97 roku | 32,6 | poniżej 0,001 |
| 10,03 roku | 17,5 | poniżej 0,001 |
| 11,72 roku | 9,8 | 0,016 |
| 100,7 roku | 1,3 | nic nie widać |

Trzy szczyty wokół 11 lat należą do jednego cyklu o zmiennej długości: 24 pełne cykle trwały od 9,0 do 13,6 roku, średnio 11,03,
z błędem standardowym 0,24. Fala o okresie około 100 lat wygląda w zwykłym periodogramie na silną, ma 30% mocy najwyższego
szczytu. Ten test jej nie potwierdza. W danych mieszczą się niecałe trzy takie fale, więc nie może jej też wykluczyć.

![Wszystkie cykle na jednej tarczy, obrót to 11,03 roku, a odległość od środka to liczba plam](docs/assets/clock.webp)

## Które cykle są silne

![Wysokość cykli w zależności od czasu wznoszenia i od długości poprzedniego cyklu](docs/assets/rise.png)

Silne cykle rosną szybko, co jest znane jako efekt Waldmeiera: r = -0,74 dla 25 cykli, przedział 95% od -0,87 do -0,56. Po długim
cyklu zwykle przychodzi słabszy: r = -0,69, przedział od -0,86 do -0,42. Takich par sprawdzono pięć. W trzeciej niskie minimum
poprzedza niskie maksimum (r = 0,55), a dwóch pozostałych nie da się odróżnić od przypadku: długość i własna wysokość, wysokość
i następna wysokość.

## Co poszło nie tak i co zmieniłem

| Co było źle | Jak to wyszło | Zmiana |
|---|---|---|
| Analiza z listopada podaje szczyty periodogramu bez testu, a druga w kolejności jest fala 97,5 roku. | jest 1,3 raza ponad szumem czerwonym, potrzeba 8,6 | symulacja szumu czerwonego, jedna wartość p dla całego zakresu |
| Granice na wykresie autokorelacji z listopada (0,034) są dla miesięcy niezależnych. | wartości to średnie z 13 miesięcy, sąsiednie mają 12 wspólnych | test bierze jedną wartość na rok |
| Pierwsza wersja programu umieściła minimum z 1810 roku w grudniu, a SILSO w lipcu. | dziesięć miesięcy z rzędu nie ma ani jednej plamy | liczy się środek równych miesięcy |
| Skrypty z listopada potrzebują zapisanej strony internetowej z tabelą cykli. | po sklonowaniu nie działały | tabela jest małym plikiem, a program sprawdza sumę kontrolną szeregu |
| Wpływ opóźnienia był najpierw policzony z dwoma różnymi zestawami minimów: 31,0 zamiast 31,8. | powtórzenie testu z jednym zestawem dało inną liczbę | te same minima po obu stronach, a daty SILSO jako osobne sprawdzenie |
| Testy nie zauważały zepsutych modeli: połowy poprawki w metodzie z 1949 roku albo nauki bez 300 miesięcy. | modele zepsute celowo | testy liczą od nowa osiem metod dla wszystkich 269 miesięcy startu i porównują je z `results.json` |

Po tych zmianach wszystkie 25 maksimów i 22 z 25 minimów zgadzają się z tabelą SILSO co do miesiąca. W trzech pozostałych kilka
miesięcy ma tę samą najniższą wartość, a SILSO wybiera inny z nich, najwyżej o trzy miesiące dalej. SILSO zrobiło tabelę z tego
samego szeregu, więc to porównanie sprawdza program i nie mówi nic nowego o Słońcu.

## Jak uruchomić

```bash
git clone https://github.com/hapole0n/sunspots.git
cd sunspots
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
sunspots reproduce                                     # tabela z testu, około minuty
sunspots forecast                                      # od ostatniego miesiąca w pliku
sunspots cycles && sunspots spectrum
python -m pytest
```

`sunspots --file nowy.csv forecast` przyjmuje nowszy plik SILSO ([wygładzone liczby miesięczne](https://www.sidc.be/SILSO/datafiles)).
`sunspots experiments` liczy wszystko od nowa i zapisuje [`results.json`](results.json). `python tools/make_assets.py` rysuje obrazy
(potrzebuje `.[pictures]`). Krótki przegląd z wynikami jest w [`notebooks/tour.ipynb`](notebooks/tour.ipynb). Filmy w pełnym
rozmiarze są w [wydaniu](https://github.com/hapole0n/sunspots/releases/tag/v1.0.0).

## Struktura

| Folder | Zawartość |
|---|---|
| `src/sunspots/` | dane z sumą kontrolną, szukanie cykli, widmo, prognozy, ocena, wiersz poleceń |
| `tests/` | daty znanych cykli, brak zaglądania w przyszłość, tabela z testu policzona od nowa, liczby z tej strony |
| `tools/` | obrazy i filmy, narysowane Słońce jest w `sun.py` |
| `coursework/` | skrypty, tabele i wykresy z listopada |

## Ograniczenia

- Jest tu tylko szereg wygładzony. Z niewygładzonymi liczbami miesięcznymi prognoza mogłaby startować pół roku później.
- Siedem cykli w teście to mało. Przedziały powstały z losowania całych cykli i są przybliżone.
- Wynik średniego cyklu zależy od jednej daty. W 1996 roku najniższa wartość wypada w maju i w sierpniu: program bierze maj, a SILSO
  sierpień. Z datami SILSO średni cykl myli się o 32,3, a metoda z 1949 roku o 24,1. Przewaga wybranej metody nad średnim cyklem
  wynosi wtedy 7,7 (przedział od 1,9 do 12,9) i da się ją wykazać przez 29 miesięcy.
- Dane kończą się na pliku z 5 listopada 2026. Cztery ostatnie wartości były wtedy jeszcze tymczasowe.
- Przed 1818 rokiem SILSO nie podaje liczby obserwacji, a wczesne wartości są mniej pewne. Tutaj wszystkie lata liczą się tak samo.
- Prognoza korzysta tylko z samego szeregu. Pola magnetycznego przy biegunach Słońca, którego inni używają do prognozy następnego
  cyklu, tu nie ma.

Pomysły na później: niewygładzone liczby miesięczne, średnia dwóch najlepszych metod wybrana przed testem, liczby plam dla obu półkul.

## O projekcie

Wielowymiarowa analiza danych, studia magisterskie, Politechnika Lubelska, jesień 2026. Pliki w `coursework/` trafiły do gita
w grudniu 2026, a każdy commit ma datę swojego pliku. Wszystko inne ma datę dnia, w którym powstało. Z dwóch skryptów
w `report_sun`, `01_dane.py` i `wspolne.py`, usunięto po jednej notatce, dlatego mają datę z grudnia. Oddanego sprawozdania tu
nie ma.

Dane: WDC-SILSO, Royal Observatory of Belgium, Brussels, [doi.org/10.24414/qnza-ac80](https://doi.org/10.24414/qnza-ac80),
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Danych ani zrobionych z nich tabel i obrazów nie wolno używać
komercyjnie. Kod ma [licencję MIT](LICENSE).

Kontakt: mail@kropyva.com
