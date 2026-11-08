"""Wspólne elementy projektu WAD lab 1: ścieżki, nazwy kolumn, styl rysunków, format liczb."""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DANE = ROOT / "dane"
SUROWE = DANE / "surowe"
WYNIKI = ROOT / "wyniki"
SPRAWOZDANIE = ROOT / "sprawozdanie"
RYS = SPRAWOZDANIE / "rysunki"

for _k in (SUROWE, WYNIKI, RYS):
    _k.mkdir(parents=True, exist_ok=True)

# --- źródła
URL_CSV = "https://www.sidc.be/SILSO/INFO/snmstotcsv.php"
URL_TXT = "https://www.sidc.be/SILSO/DATA/SN_ms_tot_V2.0.txt"
URL_INFO = "https://www.sidc.be/SILSO/infosnmstot"
URL_DANE = "https://www.sidc.be/SILSO/datafiles"
DOI = "https://doi.org/10.24414/qnza-ac80"
ATRYBUCJA = "Source: WDC-SILSO, Royal Observatory of Belgium, Brussels"
LICENCJA = "CC BY-NC 4.0"

PLIK_CSV = SUROWE / "SN_ms_tot_V2.0.csv"
PLIK_TXT = SUROWE / "SN_ms_tot_V2.0.txt"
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
                       dtype={"data": str, "liczba_obs": "Int64"})


def ym(rok, miesiac):
    return f"{int(rok):04d}-{int(miesiac):02d}"
