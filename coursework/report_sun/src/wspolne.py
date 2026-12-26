"""Wspólne elementy projektu WAD (część laboratoryjna – Słońce): ścieżki, stałe analizy, styl rysunków, format liczb."""
import csv
import hashlib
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
MATERIALY = ROOT / "materialy"

for _k in (WYNIKI, RYS):
    _k.mkdir(parents=True, exist_ok=True)

# --- źródła (pliki pobrane 5.11.2026 na laboratorium 1 – NIE pobierać ponownie)
URL_CSV = "https://www.sidc.be/SILSO/INFO/snmstotcsv.php"
URL_INFO = "https://www.sidc.be/SILSO/infosnmstot"
URL_CYKLE = "https://www.sidc.be/SILSO/cyclesminmax"
DOI = "https://doi.org/10.24414/qnza-ac80"
ATRYBUCJA = "WDC-SILSO, Royal Observatory of Belgium, Brussels"
LICENCJA = "CC BY-NC 4.0"

PLIK_CSV = SUROWE / "SN_ms_tot_V2.0.csv"
PLIK_TXT = SUROWE / "SN_ms_tot_V2.0.txt"
PLIK_CYKLE_HTML = SUROWE / "cyclesminmax.html"
PLIK_POBRANIE = SUROWE / "pobranie.json"
PLIK_SN = DANE / "sn.csv"
PLIK_CYKLE = DANE / "cykle.csv"
PLIK_KONTROLA = WYNIKI / "kontrola_danych.json"
PLIK_DANE_RAPORTU = SPRAWOZDANIE / "dane.json"

# --- decyzje analizy (uzasadnienie: DECYZJE.md)
WYBRANE = [6, 10, 14, 19, 24]          # 5 nienastępujących po sobie okresów aktywności = pełne cykle SILSO
DWA_OKRESY = [19, 24]                  # dwa okresy pokazane osobno (zadanie 1)
KANDYDACI_SZEROKOSCI = [5, 10, 15, 20, 25, 30, 40, 50]   # szerokości przedziałów histogramu (jednostki SN)
MAKS_W_RZADKIM = 3                     # przedział z ≤ 3 wartościami
ACF_MAKS_MIES = 840                    # przesunięcia ACF: 0…840 miesięcy (70 lat)
WIDMO_NFFT = 2 ** 15                   # dopełnienie zerami (tylko gładszy wykres, rozdzielczość się nie zmienia)
WIDMO_ZAKRES_LAT = (2.0, 200.0)        # okresy brane pod uwagę przy szukaniu szczytów widma

# --- kolory (paleta Paul Tol „bright”)
TOL = ["#4477AA", "#EE6677", "#228833", "#CCBB44", "#66CCEE", "#AA3377", "#BBBBBB"]
KOLOR_CYKLU = {6: "#4477AA", 10: "#228833", 14: "#CCBB44", 19: "#EE6677", 24: "#AA3377"}
KOLOR_CALOSC = "#BBBBBB"
ZRODLO_RYS = "Źródło danych: WDC-SILSO, Royal Observatory of Belgium, Brussels"


def styl_rysunkow():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
        "mathtext.fontset": "stix", "font.size": 10, "axes.titleweight": "bold", "axes.titlesize": 11,
        "axes.edgecolor": "black", "axes.linewidth": 0.6, "figure.facecolor": "white", "savefig.dpi": 300,
        "axes.formatter.use_locale": False, "legend.fontsize": 8, "axes.unicode_minus": True,
    })
    return plt


def zapisz_rys(fig, sciezka):
    import matplotlib.pyplot as plt
    fig.savefig(sciezka, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def przecinek_osi(ax, os="y", miejsca=None):
    """Polski zapis liczb na osi (przecinek dziesiętny, minus typograficzny)."""
    from matplotlib.ticker import FuncFormatter

    def f(v, _):
        s = f"{v:.{miejsca}f}" if miejsca is not None else f"{v:g}"
        return s.replace(".", ",").replace("-", "−")
    (ax.yaxis if os == "y" else ax.xaxis).set_major_formatter(FuncFormatter(f))


# --- format liczb (zapis polski)
def n(x):
    """Liczba całkowita z odstępem tysięcy."""
    return f"{int(round(float(x))):,}".replace(",", " ")


def pr(x, miejsca=1):
    """Liczba rzeczywista z przecinkiem dziesiętnym i minusem typograficznym (zaokrąglenie „połówki w górę”)."""
    from decimal import ROUND_HALF_UP, Decimal
    q = Decimal(f"{float(x):.9f}").quantize(Decimal(1).scaleb(-miejsca), rounding=ROUND_HALF_UP)  # 24.549999… → 24,6
    s = f"{q:,.{miejsca}f}".replace(",", " ").replace(".", ",")
    return s.replace("-", "−")


# --- statystyki opisowe (jedna definicja dla całego projektu)
def statystyki(x):
    """Miary opisowe. Kwartyle: interpolacja liniowa (pandas/numpy domyślnie); odchylenie i wariancja z próby (n − 1);
    skośność i kurtoza nadwyżkowa – skorygowane estymatory G1, G2 (jak pandas .skew(), .kurt())."""
    import pandas as pd
    s = pd.Series(np.asarray(x, dtype=float))
    q1, q3 = float(s.quantile(0.25)), float(s.quantile(0.75))
    sr, odch = float(s.mean()), float(s.std(ddof=1))
    return {
        "n": int(s.size), "srednia": sr, "mediana": float(s.median()), "odch_std": odch, "wariancja": float(s.var(ddof=1)),
        "wsp_zmiennosci": odch / sr, "min": float(s.min()), "max": float(s.max()), "rozstep": float(s.max() - s.min()),
        "q1": q1, "q3": q3, "iqr": q3 - q1, "p10": float(s.quantile(0.10)), "p90": float(s.quantile(0.90)),
        "skosnosc": float(s.skew()), "kurtoza": float(s.kurt()),
    }


def pudelko(x):
    """Elementy wykresu pudełkowego (reguła 1,5·IQR) – tak jak rysuje je matplotlib (whis=1.5)."""
    x = np.asarray(x, dtype=float)
    q1, med, q3 = np.percentile(x, [25, 50, 75])
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    w = x[(x >= lo) & (x <= hi)]
    return {"q1": float(q1), "mediana": float(med), "q3": float(q3), "iqr": float(iqr), "granica_dol": float(lo),
            "granica_gora": float(hi), "was_dol": float(w.min()), "was_gora": float(w.max()),
            "odstajace": int(((x < lo) | (x > hi)).sum()), "srednia": float(x.mean())}


def krawedzie(szerokosc, maks):
    """Przedziały [0, h), [h, 2h), … aż do pokrycia maksimum (ostatni przedział domknięty jak w numpy)."""
    gora = float(np.ceil((maks + 1e-9) / szerokosc) * szerokosc)
    return np.arange(0.0, gora + szerokosc / 2, szerokosc)


def rzadkie(liczebnosci):
    """Liczba przedziałów z ≤ MAKS_W_RZADKIM wartościami – od pierwszego do ostatniego niepustego przedziału."""
    c = np.asarray(liczebnosci)
    nz = np.nonzero(c)[0]
    return int((c[nz[0]:nz[-1] + 1] <= MAKS_W_RZADKIM).sum())


def dobierz_szerokosc(serie):
    """Najmniejsza „okrągła” szerokość h, przy której w żadnym histogramie nie ma przedziału z ≤ 3 wartościami."""
    tabela = []
    for h in KANDYDACI_SZEROKOSCI:
        wiersz = {"h": h}
        for nazwa, x in serie.items():
            c, _ = np.histogram(x, krawedzie(h, max(x)))
            wiersz[nazwa] = rzadkie(c)
        wiersz["dopuszczalna"] = int(sum(wiersz[k] for k in serie) == 0)
        tabela.append(wiersz)
    dobre = [w["h"] for w in tabela if w["dopuszczalna"]]
    return min(dobre), tabela


def acf(x, maks_przes):
    """Autokorelacja z próby: r_k = Σ (x_t − x̄)(x_{t+k} − x̄) / Σ (x_t − x̄)², k = 0…maks_przes."""
    x = np.asarray(x, dtype=float)
    xc = x - x.mean()                        # odchylenia od średniej m
    mian = float((xc ** 2).sum())            # mianownik: suma kwadratów odchyleń
    r = np.ones(maks_przes + 1)              # r(0) = 1
    for k in range(1, maks_przes + 1):
        r[k] = float((xc[:-k] * xc[k:]).sum()) / mian   # pary (x_t, x_t+k)
    return r


def periodogram(x, nfft, krok_lat=1 / 12):
    """Periodogram szeregu po odjęciu średniej, okno Hanna; zwraca częstotliwość [1/rok] i moc względną (maks. = 1)."""
    x = np.asarray(x, dtype=float)
    X = np.fft.rfft((x - x.mean()) * np.hanning(x.size), nfft)
    f = np.fft.rfftfreq(nfft, d=krok_lat)
    p = np.abs(X) ** 2
    return f, p


# --- pliki
def sha256(sciezka):
    return hashlib.sha256(Path(sciezka).read_bytes()).hexdigest()


def _natywne(o):
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return None if np.isnan(o) else float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def zapisz_json(sciezka, obiekt):
    Path(sciezka).write_text(json.dumps(obiekt, ensure_ascii=False, indent=1, default=_natywne, allow_nan=False),
                             encoding="utf-8")


def czytaj_json(sciezka):
    return json.loads(Path(sciezka).read_text(encoding="utf-8"))


def zapisz_csv(sciezka, wiersze, naglowek):
    """CSV: UTF-8 z BOM, separator ;, kropka dziesiętna."""
    with open(sciezka, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(naglowek)
        w.writerows(wiersze)


def czytaj_sn():
    import pandas as pd
    return pd.read_csv(PLIK_SN, sep=";", encoding="utf-8-sig", dtype={"data": str})


def czytaj_cykle():
    import pandas as pd
    return pd.read_csv(PLIK_CYKLE, sep=";", encoding="utf-8-sig", dtype={"od": str, "do": str, "min_data": str, "max_data": str})


def mies_miedzy(a, b):
    """Liczba miesięcy od 'RRRR-MM' a do 'RRRR-MM' b."""
    ya, ma = map(int, a.split("-"))
    yb, mb = map(int, b.split("-"))
    return (yb - ya) * 12 + (mb - ma)


def stop(komunikat):
    raise SystemExit(f"STOP: {komunikat}")
