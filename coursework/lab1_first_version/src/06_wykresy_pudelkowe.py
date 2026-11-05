"""Faza 4c: wykres pudełkowy pięciu okresów, punktowy wykres amplitud cykli, wstępne obserwacje."""
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from wspolne import (KOLORY_OKRESOW, OKRESY, PODGLAD, RYS, WYNIKI, czytaj_json, czytaj_przetworzone, pr, styl_rysunkow,
                     zapisz_json, zapisz_rys)

plt = styl_rysunkow()


def wykres_pudelkowy(df, t):
    nazwy = [o[0] for o in OKRESY]
    dane = [df[df.okres == o].sn.to_numpy() for o in nazwy]
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    b = ax.boxplot(dane, whis=1.5, showmeans=True, patch_artist=True, widths=0.55,
                   medianprops=dict(color="black", lw=1.4), whiskerprops=dict(lw=0.8), capprops=dict(lw=0.8),
                   boxprops=dict(lw=0.7),
                   meanprops=dict(marker="D", markerfacecolor="white", markeredgecolor="black", markersize=5),
                   flierprops=dict(marker="o", markersize=2.5, markerfacecolor="#555555", markeredgecolor="#555555"))
    for p, k in zip(b["boxes"], KOLORY_OKRESOW):
        p.set_facecolor(k)
        p.set_alpha(0.55)
    ax.set_xticks(range(1, 6), [f"{r.okres}\n{r.rok_od}–{r.rok_do}\nn = {r.n_miesiecy}" for r in t.itertuples()])
    ax.set_title("Rozkład SN w pięciu okresach (podgląd przed laboratorium 2)")
    ax.set_xlabel("Okres (grupa pięciu kolejnych cykli)")
    ax.set_ylabel("Liczba plam słonecznych SN (średnia 13-mies.)")
    ax.set_ylim(-8, 345)
    ax.legend(handles=[Line2D([], [], color="black", lw=1.4, label="mediana"),
                       Line2D([], [], marker="D", ls="", markerfacecolor="white", markeredgecolor="black", markersize=5,
                              label="średnia"),
                       Patch(fc="#BBBBBB", ec="black", lw=0.7, label="pudełko Q1–Q3"),
                       Line2D([], [], color="black", lw=0.8, label="wąsy 1,5·IQR"),
                       Line2D([], [], marker="o", ls="", color="#555555", markersize=2.5, label="wartości odstające")],
              fontsize=8, ncols=5, loc="upper center", frameon=False, columnspacing=1.0, handlelength=1.6)
    zapisz_rys(fig, RYS / "pudelkowy.png")


def wykres_amplitud(c, t):
    """Pięć maksimów na okres to za mało na pudełko – punkty."""
    fig, ax = plt.subplots(figsize=(7.4, 3.2))
    for i, ((nazwa, a, b), k) in enumerate(zip(OKRESY, KOLORY_OKRESOW), 1):
        x = c[c.nr.between(a, b)]
        ax.scatter(np.full(len(x), i), x.sn_max, color=k, s=26, zorder=3)
        ax.hlines(x.sn_max.mean(), i - 0.22, i + 0.22, color="black", lw=1.2)
        for r in x.itertuples():
            ax.text(i + 0.07, r.sn_max, str(r.nr), fontsize=7.5, va="center")
    ax.set_xticks(range(1, 6), [f"{r.okres}\n{r.rok_od}–{r.rok_do}" for r in t.itertuples()])
    ax.set_title("Amplitudy cykli w okresach (podgląd; liczby przy punktach to numery cykli)")
    ax.set_xlabel("Okres")
    ax.set_ylabel("Maksimum cyklu SN")
    ax.legend(handles=[Line2D([], [], marker="o", ls="", color="#555555", label="maksimum cyklu"),
                       Line2D([], [], color="black", lw=1.2, label="średnia w okresie")],
              fontsize=8, frameon=False, ncols=2, loc="upper center")
    ax.set_ylim(0, 340)
    zapisz_rys(fig, PODGLAD / "amplitudy_okresy.png")


def obserwacje(s):
    o = [x for x in s if x["zakres"] != "Cały szereg"]
    hi = max(o, key=lambda x: x["mediana"])
    lo = min(o, key=lambda x: x["mediana"])
    wi = max(o, key=lambda x: x["iqr"])
    wn = min(o, key=lambda x: x["iqr"])
    odst = [x for x in o if x["odstajace"] > 0]
    sr_wieksza = sum(x["srednia"] > x["mediana"] for x in o)
    ni = max(o, key=lambda x: x["udzial_niski_proc"])
    wy = max(o, key=lambda x: x["udzial_wysoki_proc"])
    t = [f"Najwyższą medianę ma okres {hi['zakres']} ({pr(hi['mediana'])}), a najniższą okres {lo['zakres']} "
         f"({pr(lo['mediana'])}); stosunek tych median wynosi {pr(hi['mediana'] / lo['mediana'], 2)}.",
         f"Rozrzut środkowej połowy wartości jest największy w okresie {wi['zakres']} (IQR = {pr(wi['iqr'])}), "
         f"a najmniejszy w okresie {wn['zakres']} (IQR = {pr(wn['iqr'])}).",
         f"Średnia przewyższa medianę w {sr_wieksza} z 5 okresów, a współczynnik skośności wynosi od "
         f"{pr(min(x['skosnosc'] for x in o), 2)} do {pr(max(x['skosnosc'] for x in o), 2)}, co oznacza rozkłady "
         "prawostronnie skośne."]
    if odst:
        t.append("Wartości odstające według reguły Tukeya występują w okresach: "
                 + ", ".join(f"{x['zakres']} ({x['odstajace']})" for x in odst)
                 + "; są to miesiące wokół maksimów najsilniejszych cykli, a nie błędy danych.")
    else:
        t.append("W żadnym okresie nie ma wartości odstających według reguły Tukeya.")
    t.append(f"Największy udział miesięcy z SN &lt; 20 ma okres {ni['zakres']} ({pr(ni['udzial_niski_proc'])}%), "
             f"a miesięcy z SN &gt; 150 okres {wy['zakres']} ({pr(wy['udzial_wysoki_proc'])}%).")
    return t


def main():
    df = czytaj_przetworzone()
    t = pd.read_csv(WYNIKI / "okresy.csv", sep=";", encoding="utf-8-sig")
    c = pd.read_csv(WYNIKI / "cykle.csv", sep=";", encoding="utf-8-sig")
    s = czytaj_json(WYNIKI / "statystyki_okresy.json")
    wykres_pudelkowy(df, t)
    wykres_amplitud(c, t)
    o = obserwacje(s)
    zapisz_json(WYNIKI / "wstepne_obserwacje.json", o)
    for x in o:
        print("-", x)


if __name__ == "__main__":
    main()
