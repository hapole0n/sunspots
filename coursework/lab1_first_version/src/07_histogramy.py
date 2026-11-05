"""Faza 5: reguły doboru przedziałów, kontrola liczebności szerokości kandydujących, histogramy-zaczyny do lab 3."""
import math
import sys

import numpy as np
import pandas as pd

from wspolne import (KANDYDACI_SZEROKOSCI, MIN_LICZNOSC, OKRESY, PODGLAD, SZEROKOSC_PRZEDZIALU, TOL, WYNIKI, czytaj_przetworzone, pr,
                     styl_rysunkow, zapisz_json, zapisz_rys)

plt = styl_rysunkow()


def reguly(nazwa, x):
    n_ = len(x)
    r = float(x.max() - x.min())
    q1, q3 = np.percentile(x, [25, 75])
    s = float(np.std(x, ddof=1))
    k_st, k_pi, k_ri = math.ceil(math.log2(n_)) + 1, math.ceil(math.sqrt(n_)), math.ceil(2 * n_ ** (1 / 3))
    h_sc, h_fd = 3.49 * s * n_ ** (-1 / 3), 2 * float(q3 - q1) * n_ ** (-1 / 3)
    return dict(zakres=nazwa, n=n_, rozstep=r, k_sturges=k_st, h_sturges=r / k_st, k_pierwiastek=k_pi, h_pierwiastek=r / k_pi,
                k_rice=k_ri, h_rice=r / k_ri, k_scott=math.ceil(r / h_sc), h_scott=h_sc, k_fd=math.ceil(r / h_fd), h_fd=h_fd)


def granice(szer, x_max):
    return np.arange(0, math.ceil((x_max + 1e-9) / szer) * szer + szer / 2, szer)


def male_przedzialy(liczn):
    """Przedziały niepuste z mniej niż MIN_LICZNOSC wartościami (puste powyżej maksimum okresu są dopuszczalne)."""
    return int(((liczn > 0) & (liczn < MIN_LICZNOSC)).sum())


def puste_wewnatrz(liczn):
    i = np.flatnonzero(liczn)
    return int((liczn[i[0]:i[-1] + 1] == 0).sum())


def histogramy(dane, kraw, czestosc, plik):
    fig, osie = plt.subplots(2, 3, figsize=(7.4, 4.6), sharex=True)
    y_max = 0
    for (nazwa, x), ax, k in zip(dane.items(), osie.flat, [TOL[0]] * 5 + [TOL[6]]):
        wagi = np.full(len(x), 100 / len(x)) if czestosc else None
        h, _, _ = ax.hist(x, bins=kraw, weights=wagi, color=k, edgecolor="black", lw=0.3)
        if nazwa != "Cały szereg" or czestosc:
            y_max = max(y_max, h.max())
        ax.axvline(x.mean(), color=TOL[1], lw=1.1, label="średnia")
        ax.axvline(np.median(x), color="black", lw=1.1, ls="--", label="mediana")
        tyt = "Cały szereg" if nazwa == "Cały szereg" else f"Okres {nazwa}"
        ax.set_title(f"{tyt} (n = {len(x)})", fontsize=10)
    for ax, nazwa in zip(osie.flat, dane):
        if nazwa != "Cały szereg" or czestosc:
            ax.set_ylim(0, y_max * 1.08)
    for ax in osie[1]:
        ax.set_xlabel("SN (średnia 13-mies.)")
    for ax in osie[:, 0]:
        ax.set_ylabel("Częstość względna [%]" if czestosc else "Liczebność [miesiące]")
    uwaga = "" if czestosc else " (panel „Cały szereg” ma własną skalę osi Y)"
    fig.suptitle(f"Histogramy SN, szerokość przedziału {SZEROKOSC_PRZEDZIALU}{uwaga}", fontsize=11, fontweight="bold")
    h, l = osie[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncols=2, fontsize=8.5, frameon=False, bbox_to_anchor=(0.5, -0.03))
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    zapisz_rys(fig, plik)


def main():
    df = czytaj_przetworzone()
    dane = {o[0]: df[df.okres == o[0]].sn.to_numpy() for o in OKRESY}
    dane["Cały szereg"] = df.sn.dropna().to_numpy()
    x_max = dane["Cały szereg"].max()

    r = pd.DataFrame([reguly(k, v) for k, v in dane.items()])
    r.to_csv(WYNIKI / "przedzialy_reguly.csv", sep=";", index=False, encoding="utf-8-sig", lineterminator="\r\n")

    okr = [o[0] for o in OKRESY]
    kand = []
    for s in KANDYDACI_SZEROKOSCI:
        kr = granice(s, x_max)
        l = {k: np.histogram(dane[k], bins=kr)[0] for k in okr}
        kand.append(dict(szerokosc=s, liczba_przedzialow=len(kr) - 1,
                         przedzialy_1_do_4=sum(male_przedzialy(v) for v in l.values()),
                         puste_wewnatrz_zakresu=sum(puste_wewnatrz(v) for v in l.values()),
                         min_licznosc_niepustego=int(min(v[v > 0].min() for v in l.values()))))
    kand = pd.DataFrame(kand)
    kand.to_csv(WYNIKI / "przedzialy_kandydaci.csv", sep=";", index=False, encoding="utf-8-sig", lineterminator="\r\n")

    kraw = granice(SZEROKOSC_PRZEDZIALU, x_max)
    wybrany = kand[kand.szerokosc == SZEROKOSC_PRZEDZIALU].iloc[0]
    if wybrany.przedzialy_1_do_4 or wybrany.puste_wewnatrz_zakresu:
        sys.exit("Wybrana szerokość nie spełnia kryterium liczebności – popraw SZEROKOSC_PRZEDZIALU lub połącz ogon.")

    t = pd.DataFrame({"od": kraw[:-1].astype(int), "do": kraw[1:].astype(int)})
    t.insert(0, "przedzial", [f"[{a}; {b})" for a, b in zip(t["od"], t["do"])])
    for k, v in dane.items():
        t[k] = np.histogram(v, bins=kraw)[0]
    # np.histogram domyka ostatni przedział; przy szerokości 25 maksimum 285,0 leży wewnątrz, więc [a; b) jest ścisłe
    assert all(t[k].sum() == len(v) for k, v in dane.items())
    t.to_csv(WYNIKI / "histogram_liczebnosci.csv", sep=";", index=False, encoding="utf-8-sig", lineterminator="\r\n")

    histogramy(dane, kraw, False, PODGLAD / "histogramy_liczebnosc.png")
    histogramy(dane, kraw, True, PODGLAD / "histogramy_czestosc.png")

    zapisz_json(WYNIKI / "przedzialy_wybor.json", dict(
        szerokosc=SZEROKOSC_PRZEDZIALU, liczba_przedzialow=len(kraw) - 1, gorna_granica=int(kraw[-1]), min_licznosc=MIN_LICZNOSC,
        min_licznosc_niepustego=int(wybrany.min_licznosc_niepustego), przedzialy_1_do_4=int(wybrany.przedzialy_1_do_4),
        h_min_okresy=float(r[r.zakres.isin(okr)][["h_sturges", "h_scott", "h_fd"]].min().min()),
        h_max_okresy=float(r[r.zakres.isin(okr)][["h_sturges", "h_scott", "h_fd"]].max().max())))
    print(r.round(1).to_string(index=False))
    print(kand.to_string(index=False))
    print(t.to_string(index=False))
    print("Wybrana szerokość:", pr(SZEROKOSC_PRZEDZIALU, 0))


if __name__ == "__main__":
    main()
