"""Wspólne elementy projektu WAD lab 1: ścieżki, nazwy kolumn, okresy, przedziały, styl rysunków, format liczb."""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DANE = ROOT / "dane"
SUROWE = DANE / "surowe"
WYNIKI = ROOT / "wyniki"
PODGLAD = WYNIKI / "podglad"
SPRAWOZDANIE = ROOT / "sprawozdanie"
RYS = SPRAWOZDANIE / "rysunki"
QC = ROOT / "qc"

for _k in (SUROWE, WYNIKI, PODGLAD, RYS, QC):
    _k.mkdir(parents=True, exist_ok=True)

# --- źródła
URL_CSV = "https://www.sidc.be/SILSO/INFO/snmstotcsv.php"
URL_TXT = "https://www.sidc.be/SILSO/DATA/SN_ms_tot_V2.0.txt"
URL_INFO = "https://www.sidc.be/SILSO/infosnmstot"
URL_CYKLE = "https://www.sidc.be/SILSO/cyclesminmax"
URL_DANE = "https://www.sidc.be/SILSO/datafiles"
DOI = "https://doi.org/10.24414/qnza-ac80"
ATRYBUCJA = "Source: WDC-SILSO, Royal Observatory of Belgium, Brussels"
LICENCJA = "CC BY-NC 4.0"

PLIK_CSV = SUROWE / "SN_ms_tot_V2.0.csv"
PLIK_TXT = SUROWE / "SN_ms_tot_V2.0.txt"
PLIK_CYKLE_HTML = SUROWE / "cyclesminmax.html"
PLIK_POBRANIE = SUROWE / "pobranie.json"
PLIK_NAGL_CSV = DANE / "SN_ms_tot_z_naglowkami.csv"
PLIK_NAGL_XLSX = DANE / "SN_ms_tot_z_naglowkami.xlsx"
PLIK_LEGENDA = DANE / "legenda_kolumn.csv"
PLIK_PRZETW = DANE / "SN_ms_tot_przetworzone.csv"

# --- kolumny: kod ASCII, nagłówek w plikach, opis do legendy, jednostka
KOLUMNY = [
    ("rok", "Rok", "Rok kalendarzowy (kalendarz gregoriański).", "–"),
    ("miesiac", "Miesiąc", "Numer miesiąca w roku, od 1 do 12.", "–"),
    ("data_ulamkowa", "Data (ułamek roku)", "Środek danego miesiąca zapisany jako ułamek roku.", "rok"),
    ("sn", "Wygładzona całkowita liczba plam słonecznych (13 mies.)",
     "Całkowita liczba plam słonecznych (wersja 2.0) po wygładzeniu 13-miesięczną średnią kroczącą; "
     "−1 oznacza brak wartości.", "– (wskaźnik bezwymiarowy)"),
    ("odch_std", "Odchylenie standardowe",
     "Wygładzona średnia z odchyleń standardowych wartości miesięcznych; −1 oznacza brak wartości.", "–"),
    ("liczba_obs", "Liczba obserwacji",
     "Liczba obserwacji, z których policzono średnią miesięczną miesiąca środkowego; −1 oznacza brak wartości.", "–"),
    ("status", "Status (1 – ostateczna, 0 – tymczasowa)",
     "Znacznik SILSO: 1 – wartość ostateczna, 0 – wartość tymczasowa, która może jeszcze zostać poprawiona.", "–"),
]
KODY = [k[0] for k in KOLUMNY]
NAGLOWKI = {k[0]: k[1] for k in KOLUMNY}

# --- okresy: grupy po 5 cykli (uzasadnienie: DECYZJE.md, 04_okresy.py)
OKRESY = [("I", 1, 5), ("II", 6, 10), ("III", 11, 15), ("IV", 16, 20), ("V", 21, 25)]
KOLORY_OKRESOW = ["#4477AA", "#EE6677", "#228833", "#CCBB44", "#AA3377"]

# --- progi i parametry analizy
PROG_NISKI = 20.0     # SN < 20: miesiące niskiej aktywności
PROG_WYSOKI = 150.0   # SN > 150: miesiące wysokiej aktywności
SZEROKOSC_PRZEDZIALU = 25       # patrz 07_histogramy.py i DECYZJE.md
SZEROKOSC_DOMINANTY = SZEROKOSC_PRZEDZIALU
MIN_LICZNOSC = 5
KANDYDACI_SZEROKOSCI = [10, 20, 25]
MAKS_ODCHYLENIE_PROC = 15.0    # kryterium 2 wyboru okresów
ODSTEP_MINIMOW_MIES = 96        # minimalny odstęp minimów cykli (ok. 8 lat)
PROMINENCJA_MINIMOW = 20.0      # minimalna wybitność minimum (SN)

TOL = ["#4477AA", "#EE6677", "#228833", "#CCBB44", "#66CCEE", "#AA3377", "#BBBBBB"]
ZRODLO_RYS = "Źródło danych: WDC-SILSO, Royal Observatory of Belgium, Brussels"


def styl_rysunkow():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "Times New Roman", "font.size": 10, "axes.titleweight": "bold", "axes.titlesize": 11,
        "axes.edgecolor": "black", "axes.linewidth": 0.6, "figure.facecolor": "white", "savefig.dpi": 300,
        "axes.spines.top": True, "axes.spines.right": True, "axes.formatter.use_locale": False,
    })
    return plt


def zapisz_rys(fig, sciezka):
    import matplotlib.pyplot as plt
    fig.savefig(sciezka, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def przecinek_osi(ax, os="y", miejsca=None):
    """Polski zapis liczb na osi (przecinek dziesiętny)."""
    from matplotlib.ticker import FuncFormatter

    def f(v, _):
        s = f"{v:.{miejsca}f}" if miejsca is not None else f"{v:g}"
        return s.replace(".", ",")
    (ax.yaxis if os == "y" else ax.xaxis).set_major_formatter(FuncFormatter(f))


# --- format liczb (zapis polski)
def n(x):
    """Liczba całkowita z odstępem tysięcy."""
    return f"{int(x):,}".replace(",", " ")


def pr(x, miejsca=1):
    """Liczba rzeczywista z przecinkiem dziesiętnym."""
    s = f"{float(x):,.{miejsca}f}".replace(",", " ").replace(".", ",")
    return s.replace("-", "−")


# --- zapis i odczyt
def _natywne(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if hasattr(o, "isoformat"):
        return o.isoformat()
    raise TypeError(type(o))


def zapisz_json(sciezka, obiekt):
    Path(sciezka).write_text(json.dumps(obiekt, ensure_ascii=False, indent=2, default=_natywne), encoding="utf-8")


def czytaj_json(sciezka):
    return json.loads(Path(sciezka).read_text(encoding="utf-8"))


def zapisz_csv(sciezka, wiersze, naglowek):
    """Prosty zapis CSV (UTF-8 z BOM, separator ;, kropka dziesiętna)."""
    with open(sciezka, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(naglowek)
        w.writerows(wiersze)


def czytaj_przetworzone():
    import pandas as pd
    return pd.read_csv(PLIK_PRZETW, sep=";", encoding="utf-8-sig",
                       dtype={"data": str, "okres": str, "nr_cyklu": "Int64", "liczba_obs": "Int64"})


def ym(rok, miesiac):
    return f"{int(rok):04d}-{int(miesiac):02d}"


def indeks_mies(data):
    """'RRRR-MM' → numer miesiąca liczony od roku 0 (do różnic w miesiącach)."""
    r, m = str(data).split("-")
    return int(r) * 12 + int(m) - 1


def zapisz_przetworzone(df):
    df.to_csv(PLIK_PRZETW, sep=";", index=False, encoding="utf-8-sig", lineterminator="\r\n")


def statystyki(d, szer_dominanty=None):
    """Miary opisowe SN dla ramki z kolumnami sn i data (NaN pomijane). Kwantyle: metoda liniowa (typ 7, numpy)."""
    from scipy import stats
    szer = szer_dominanty or SZEROKOSC_DOMINANTY
    d = d[d.sn.notna()]
    x = d.sn.to_numpy()
    q1, q3 = np.percentile(x, [25, 75])
    iqr = q3 - q1
    dolna, gorna = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    liczn, kraw = np.histogram(x, bins=np.arange(0, x.max() + szer + 1, szer))
    im = int(np.argmax(liczn))
    sd = float(np.std(x, ddof=1))
    d_min = d.data[d.sn == x.min()].tolist()
    d_max = d.data[d.sn == x.max()].tolist()
    return dict(
        n=len(x), srednia=float(x.mean()), mediana=float(np.median(x)),
        dominanta=float((kraw[im] + kraw[im + 1]) / 2), dominanta_szerokosc=szer, dominanta_licznosc=int(liczn[im]),
        odch_std=sd, wariancja=float(np.var(x, ddof=1)), wsp_zmiennosci_proc=100 * sd / float(x.mean()),
        min=float(x.min()), min_daty=d_min, min_liczba=len(d_min), max=float(x.max()), max_daty=d_max,
        rozstep=float(x.max() - x.min()), q1=float(q1), q3=float(q3), iqr=float(iqr),
        p10=float(np.percentile(x, 10)), p90=float(np.percentile(x, 90)),
        skosnosc=float(stats.skew(x, bias=False)), kurtoza=float(stats.kurtosis(x, fisher=True, bias=False)),
        granica_dolna=float(dolna), granica_gorna=float(gorna),
        odstajace=int(((x < dolna) | (x > gorna)).sum()),
        udzial_niski_proc=100 * float((x < PROG_NISKI).mean()), udzial_wysoki_proc=100 * float((x > PROG_WYSOKI).mean()),
        liczba_zer=int((x == 0).sum()))
