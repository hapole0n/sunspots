"""Etap 3: rysunki do sprawozdania (sprawozdanie/rysunki/r1…r7). Liczby na rysunkach – z sprawozdanie/dane.json i dane/*.csv.

r1_szereg.png           – cały dostępny zakres danych, numery cykli, zaznaczone wybrane okresy (zadanie 1)
r2_dwa_okresy.png       – dwa wybrane okresy aktywności osobno (zadanie 1)
r3_pudelkowe.png        – zestawienie wykresów pudełkowych 5 okresów + cały zakres (zadanie 3)
r4_histogramy_okresy.png – histogramy 5 okresów, wspólne przedziały (zadanie 4)
r5_histogram_calosc.png – histogram całego zakresu (zadanie 4)
r6_acf.png              – funkcja autokorelacji (zadanie 5)
r7_widmo.png            – periodogram (zadanie 6)
"""
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FixedLocator, FuncFormatter, MultipleLocator

from wspolne import (KOLOR_CALOSC, KOLOR_CYKLU, PLIK_DANE_RAPORTU, RYS, TOL, WYNIKI, czytaj_cykle, czytaj_json, czytaj_sn, pr,
                     przecinek_osi, styl_rysunkow, zapisz_rys)

plt = styl_rysunkow()
SZER = 7.4


def lata(mies):
    return pr(mies / 12, 1)


def r1_szereg(d, cy, D):
    ost, tym = d[d.tymczasowa == 0], d[d.tymczasowa == 1]
    fig, ax = plt.subplots(figsize=(SZER, 3.4))
    for nr in D["wybrane"]:
        c = cy[cy.nr == nr].iloc[0]
        a = float(d.data_ulamkowa[d.data == c.od].iloc[0]) - 1 / 24
        b = float(d.data_ulamkowa[d.data == c.do].iloc[0]) + 1 / 24
        ax.axvspan(a, b, color=KOLOR_CYKLU[nr], alpha=0.22, lw=0)
    ax.plot(ost.data_ulamkowa, ost.sn, color=TOL[0], lw=0.75)
    ax.plot(tym.data_ulamkowa, tym.sn, color=TOL[1], lw=1.8)
    for c in cy.itertuples():
        xm = float(d.data_ulamkowa[d.data == c.max_data].iloc[0])
        ax.text(xm, c.sn_max + 5, str(c.nr), ha="center", va="bottom", fontsize=7,
                fontweight="bold" if c.wybrany else "normal")
    s = D["stat_calosc"]
    xm = float(d.data_ulamkowa[d.data == s["data_max"][0]].iloc[0])
    ax.annotate(f"maksimum całego zakresu: {pr(s['max'])} ({s['data_max'][0]})", xy=(xm, s["max"]), xytext=(xm - 9, s["max"] + 16),
                fontsize=8, ha="right", va="center", arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.set_title("Cały dostępny zakres danych – 13-miesięczna wygładzona liczba plam słonecznych")
    ax.set_xlabel("Rok")
    ax.set_ylabel("Liczba plam słonecznych SN")
    ax.set_xlim(1745, 2030)
    ax.set_ylim(0, 370)
    ax.xaxis.set_major_locator(MultipleLocator(25))
    ax.legend(handles=[
        Line2D([], [], color=TOL[0], lw=0.8, label=f"wartości ostateczne ({ost.data.iloc[0]} – {ost.data.iloc[-1]})"),
        Line2D([], [], color=TOL[1], lw=1.8, label=f"wartości tymczasowe ({tym.data.iloc[0]} – {tym.data.iloc[-1]})"),
        Patch(color="#999999", alpha=0.35, label="wybrane okresy: cykle " + ", ".join(map(str, D["wybrane"]))),
        Line2D([], [], lw=0, label="liczby nad szczytami – numery cykli wg SILSO")],
        loc="upper left", ncols=2, frameon=False, columnspacing=1.2, fontsize=7.5)
    zapisz_rys(fig, RYS / "r1_szereg.png")


def r2_dwa_okresy(d, cy, D):
    fig, osie = plt.subplots(2, 1, figsize=(SZER, 5.6), sharey=True)
    sr = D["stat_calosc"]["srednia"]
    for ax, nr in zip(osie, D["dwa_okresy"]):
        c = cy[cy.nr == nr].iloc[0]
        m = (d.data >= c.od) & (d.data <= c.do)
        x, y = d.data_ulamkowa[m].values, d.sn[m].values
        kol = KOLOR_CYKLU[nr]
        ax.fill_between(x, 0, y, color=kol, alpha=0.12, lw=0)
        ax.plot(x, y, color=kol, lw=1.4, label=f"cykl {nr} – SN (średnia 13-mies.)")
        ax.axhline(sr, color="black", lw=0.7, ls="--", label=f"średnia całego zakresu ({pr(sr)})")
        xm = float(d.data_ulamkowa[d.data == c.max_data].iloc[0])
        ax.plot([x[0], xm], [y[0], c.sn_max], "o", ms=4, color="black", zorder=5)
        ax.annotate(f"maksimum {pr(c.sn_max)} ({c.max_data})", xy=(xm, c.sn_max), xytext=(xm + 1.2, c.sn_max + 18),
                    fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.6), va="center")
        ax.annotate(f"minimum {pr(c.sn_min)}\n({c.od})", xy=(x[0], y[0]), xytext=(x[0] + 0.1, y[0] + 125), fontsize=8,
                    arrowprops=dict(arrowstyle="-", lw=0.6), va="center")
        lm = D["fakty"]["lokalne_maksima"][str(nr)]
        if len(lm) > 1 and (lm[0]["data"] != c.max_data) and (c.sn_max - lm[0]["sn"]) > 5:
            x1 = float(d.data_ulamkowa[d.data == lm[0]["data"]].iloc[0])
            ax.annotate(f"pierwszy szczyt {pr(lm[0]['sn'])} ({lm[0]['data']})", xy=(x1, lm[0]["sn"]),
                        xytext=(x1 - 0.3, lm[0]["sn"] + 75), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.6),
                        va="center", ha="right")
        ax.text(0.99, 0.95, f"wznoszenie: {lata(c.wznoszenie_mies)} roku\nopadanie: {lata(c.opadanie_mies)} roku",
                transform=ax.transAxes, ha="right", va="top", fontsize=8.5,
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#999999", lw=0.5))
        ax.set_title(f"Cykl {nr}: {c.od} – {c.do} ({c.liczba_mies} miesięcy)")
        ax.set_xlim(x[0] - 0.4, x[-1] + 0.4)
        ax.set_ylim(0, 320)
        ax.set_ylabel("Liczba plam SN")
        ax.legend(loc="upper left", frameon=False, fontsize=7.5)
        ax.xaxis.set_major_locator(MultipleLocator(1))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}"))
    osie[-1].set_xlabel("Rok")
    fig.tight_layout(h_pad=1.2)
    zapisz_rys(fig, RYS / "r2_dwa_okresy.png")


def r3_pudelkowe(d, cy, D):
    x = d.sn.values
    serie, etyk, kol = [], [], []
    for nr in D["wybrane"]:
        c = cy[cy.nr == nr].iloc[0]
        m = (d.data >= c.od) & (d.data <= c.do)
        serie.append(d.sn[m].values)
        etyk.append(f"Cykl {nr}\n{c.od[:4]}–{c.do[:4]}\nn = {m.sum()}")
        kol.append(KOLOR_CYKLU[nr])
    serie.append(x)
    etyk.append(f"Cały zakres\n{d.data.iloc[0][:4]}–{d.data.iloc[-1][:4]}\nn = {len(x)}")
    kol.append(KOLOR_CALOSC)
    poz = list(range(1, len(D["wybrane"]) + 1)) + [len(D["wybrane"]) + 1.6]
    fig, ax = plt.subplots(figsize=(SZER, 3.9))
    b = ax.boxplot(serie, positions=poz, widths=0.55, whis=1.5, patch_artist=True, showmeans=True,
                   medianprops=dict(color="black", lw=1.3),
                   meanprops=dict(marker="D", markerfacecolor="white", markeredgecolor="black", markersize=4.5),
                   flierprops=dict(marker="o", markersize=3, markerfacecolor="none", markeredgecolor="black", markeredgewidth=0.6))
    for p, k in zip(b["boxes"], kol):
        p.set_facecolor(k)
        p.set_alpha(0.6)
    ax.axvline(len(D["wybrane"]) + 0.8, color="#777777", lw=0.6, ls=":")
    ax.set_xticks(poz)
    ax.set_xticklabels(etyk, fontsize=8.5)
    ax.set_ylabel("Liczba plam słonecznych SN")
    ax.set_ylim(-5, 350)
    ax.yaxis.set_major_locator(MultipleLocator(50))
    ax.set_title("Zestawienie wykresów pudełkowych pięciu okresów aktywności i całego zakresu")
    ax.legend(handles=[Line2D([], [], color="black", lw=1.3, label="mediana"),
                       Line2D([], [], marker="D", ls="", markerfacecolor="white", markeredgecolor="black", label="średnia"),
                       Patch(facecolor="#DDDDDD", edgecolor="black", label="pudełko: Q1–Q3 (50% wartości)"),
                       Line2D([], [], color="black", lw=0.8, label="wąsy: do 1,5·IQR od pudełka"),
                       Line2D([], [], marker="o", ls="", markerfacecolor="none", markeredgecolor="black", ms=3,
                              label="wartości odstające")],
              loc="upper left", fontsize=7.5, frameon=False, ncols=3, columnspacing=1.0)
    zapisz_rys(fig, RYS / "r3_pudelkowe.png")


def _slupki(ax, kraw, licz, kolor, etykiety=True):
    sz = kraw[1] - kraw[0]
    ax.bar(kraw[:-1], licz, width=sz, align="edge", color=kolor, alpha=0.75, edgecolor="black", lw=0.5)
    if etykiety:
        for xl, c in zip(kraw[:-1], licz):
            if c > 0:
                ax.text(xl + sz / 2, c, str(c), ha="center", va="bottom", fontsize=7)


def r4_histogramy_okresy(d, cy, D):
    H = D["histogram"]
    kraw = np.array(H["krawedzie"])
    n_ok = len(D["wybrane"])
    ymax = max(max(H["liczebnosci"][str(nr)]) for nr in D["wybrane"])
    fig, osie = plt.subplots(n_ok, 1, figsize=(SZER, 8.6), sharex=True, sharey=True)
    for ax, nr in zip(osie, D["wybrane"]):
        c = cy[cy.nr == nr].iloc[0]
        licz = H["liczebnosci"][str(nr)]
        _slupki(ax, kraw, licz, KOLOR_CYKLU[nr])
        ax.text(0.99, 0.88, f"Cykl {nr}: {c.od} – {c.do}, n = {sum(licz)}", transform=ax.transAxes, ha="right",
                va="top", fontsize=9, fontweight="bold")
        ax.set_ylim(0, ymax * 1.22)
        ax.set_ylabel("Liczba mies.")
    osie[-1].set_xlim(kraw[0], kraw[-1])
    osie[-1].xaxis.set_major_locator(FixedLocator(kraw))
    osie[-1].set_xlabel(f"Liczba plam słonecznych SN (przedziały co {H['szerokosc']}, wspólne dla wszystkich okresów)")
    fig.suptitle("Histogramy pięciu wybranych okresów aktywności", fontweight="bold", fontsize=11, y=0.995)
    fig.tight_layout(h_pad=0.4)
    zapisz_rys(fig, RYS / "r4_histogramy_okresy.png")


def r5_histogram_calosc(d, cy, D):
    H = D["histogram"]
    kraw = np.array(H["krawedzie"])
    licz = H["liczebnosci"]["calosc"]
    s = D["stat_calosc"]
    fig, ax = plt.subplots(figsize=(SZER, 3.2))
    _slupki(ax, kraw, licz, TOL[0])
    ax.axvline(s["srednia"], color="black", lw=1.0, ls="--", label=f"średnia {pr(s['srednia'])}")
    ax.axvline(s["mediana"], color="black", lw=1.0, ls=":", label=f"mediana {pr(s['mediana'])}")
    ax.set_xlim(kraw[0], kraw[-1])
    ax.xaxis.set_major_locator(FixedLocator(kraw))
    ax.set_ylim(0, max(licz) * 1.15)
    ax.set_xlabel(f"Liczba plam słonecznych SN (przedziały co {H['szerokosc']}, jak na rysunku 4)")
    ax.set_ylabel("Liczba miesięcy")
    ax.set_title(f"Histogram całego dostępnego zakresu ({d.data.iloc[0]} – {d.data.iloc[-1]}, n = {s['n']})")
    ax.legend(loc="upper right", frameon=False, fontsize=8)
    zapisz_rys(fig, RYS / "r5_histogram_calosc.png")


def r6_acf(D):
    import pandas as pd
    a = pd.read_csv(WYNIKI / "acf.csv", sep=";", encoding="utf-8-sig")
    A = D["acf"]
    fig, ax = plt.subplots(figsize=(SZER, 3.3))
    ax.axhline(0, color="black", lw=0.6)
    ax.axhspan(-A["granica"], A["granica"], color=TOL[6], alpha=0.5, lw=0,
               label=f"±1,96/√n = ±{pr(A['granica'], 3)} (dla danych niezależnych)")
    ax.plot(a.przesuniecie_lat, a.r, color=TOL[0], lw=1.2, label="r(k) – cały szereg")
    for p in A["maksima"]:
        ax.plot(p["lata"], p["r"], "o", color=TOL[1], ms=4)
        ax.annotate(f"{p['mies']} mies. ({pr(p['lata'], 1)} r.)\nr = {pr(p['r'], 2)}", xy=(p["lata"], p["r"]),
                    xytext=(p["lata"], p["r"] + 0.17), ha="center", fontsize=7.5)
    p = A["minima"][0]
    ax.plot(p["lata"], p["r"], "o", color=TOL[2], ms=4)
    ax.annotate(f"{p['mies']} mies. ({pr(p['lata'], 2)} r.)\nr = {pr(p['r'], 2)}", xy=(p["lata"], p["r"]),
                xytext=(p["lata"] + 1.2, p["r"] - 0.25), ha="center", fontsize=7.5)
    ax.set_xlim(0, A["maks_przes_mies"] / 12)
    ax.set_ylim(-0.8, 1.1)
    ax.yaxis.set_major_locator(MultipleLocator(0.2))
    ax.xaxis.set_major_locator(MultipleLocator(5))
    przecinek_osi(ax, "y", 1)
    ax.set_xlabel("Przesunięcie k [lata] (krok 1 miesiąc)")
    ax.set_ylabel("Współczynnik autokorelacji r(k)")
    ax.set_title("Funkcja autokorelacji całego dostępnego zakresu danych")
    ax.legend(loc="upper right", frameon=False, fontsize=7.5)
    zapisz_rys(fig, RYS / "r6_acf.png")


def r7_widmo(D):
    import pandas as pd
    w = pd.read_csv(WYNIKI / "widmo.csv", sep=";", encoding="utf-8-sig").sort_values("okres_lat")
    W = D["widmo"]
    fig, ax = plt.subplots(figsize=(SZER, 3.3))
    ax.plot(w.okres_lat, w.moc_wzgledna, color=TOL[0], lw=1.1)
    przes = [(0, 0.06), (-0.15, 0.10), (-0.32, 0.12)]
    for s, (dx, dy) in zip(W["szczyty"][:3], przes):
        ax.annotate(f"T ≈ {pr(s['okres_lat'], 1)} roku", xy=(s["okres_lat"], s["moc_wzgl"]),
                    xytext=(s["okres_lat"] * (1 + dx), s["moc_wzgl"] + dy), ha="center", fontsize=8,
                    arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.set_xscale("log")
    ax.set_xlim(*W["zakres_lat"])
    ax.xaxis.set_major_locator(FixedLocator([2, 3, 5, 8, 11, 20, 30, 50, 100, 200]))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.xaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
    ax.set_ylim(0, 1.12)
    ax.yaxis.set_major_locator(MultipleLocator(0.2))
    przecinek_osi(ax, "y", 1)
    ax.set_xlabel("Okres T [lata] (skala logarytmiczna)")
    ax.set_ylabel("Moc względna (maksimum = 1)")
    ax.set_title("Analiza widmowa – periodogram całego szeregu (okno Hanna)")
    zapisz_rys(fig, RYS / "r7_widmo.png")


def main():
    D = czytaj_json(PLIK_DANE_RAPORTU)
    df = czytaj_sn()
    d = df[df.sn.notna()].reset_index(drop=True)
    cy = czytaj_cykle()
    for f in (r1_szereg, r2_dwa_okresy, r3_pudelkowe, r4_histogramy_okresy, r5_histogram_calosc):
        f(d, cy, D)
        print(f"Zapisano {f.__name__}.png")
    for f in (r6_acf, r7_widmo):
        f(D)
        print(f"Zapisano {f.__name__}.png")


if __name__ == "__main__":
    main()
