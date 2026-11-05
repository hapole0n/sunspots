"""Faza 3: przebieg szeregu, wyznaczenie cykli i sprawdzenie ich z tabelą SILSO, charakterystyki całego szeregu."""
import html
import re

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.signal import find_peaks

from wspolne import (ODSTEP_MINIMOW_MIES, PLIK_CYKLE_HTML, PROMINENCJA_MINIMOW, RYS, TOL, WYNIKI, czytaj_przetworzone, indeks_mies, przecinek_osi, statystyki,
                     styl_rysunkow, ym, zapisz_json, zapisz_przetworzone, zapisz_rys)

plt = styl_rysunkow()
PIERWSZY_ROK_CYKLU = 1755


def tabela_silso():
    """Tabela minimów i maksimów ze strony SILSO: nr; rok, miesiąc, SN minimum; rok, miesiąc, SN maksimum."""
    t = PLIK_CYKLE_HTML.read_text(encoding="utf-8", errors="replace")
    komorki = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", t, re.S | re.I)]
    w = []
    for i in range(0, len(komorki) - 6, 7):
        c = komorki[i:i + 7]
        if all(re.fullmatch(r"\d+([.,]\d+)?", x) for x in c):
            w.append(dict(nr=int(c[0]), min_silso=ym(c[1], c[2]), sn_min_silso=float(c[3].replace(",", ".")),
                          max_silso=ym(c[4], c[5]), sn_max_silso=float(c[6].replace(",", "."))))
    return pd.DataFrame(w)


def wyznacz_cykle(df):
    d = df[df.sn.notna()].reset_index(drop=True)
    idx, _ = find_peaks(-d.sn.to_numpy(), distance=ODSTEP_MINIMOW_MIES, prominence=PROMINENCJA_MINIMOW, plateau_size=(1, None))
    minima = d.iloc[idx]
    minima = minima[minima.rok >= PIERWSZY_ROK_CYKLU].reset_index(drop=True)
    w = []
    for i, m in minima.iterrows():
        nast = minima.iloc[i + 1] if i + 1 < len(minima) else None
        odc = d[(d.data >= m.data) & ((d.data < nast.data) if nast is not None else True)]
        mx = odc.loc[odc.sn.idxmax()]
        im, ix = indeks_mies(m.data), indeks_mies(mx.data)
        w.append(dict(nr=i + 1, poczatek=m.data, sn_min=m.sn, maksimum=mx.data, sn_max=mx.sn,
                      wznoszenie_lata=(ix - im) / 12,
                      opadanie_lata=(indeks_mies(nast.data) - ix) / 12 if nast is not None else np.nan,
                      dlugosc_lata=(indeks_mies(nast.data) - im) / 12 if nast is not None else np.nan,
                      zakonczony=int(nast is not None)))
    return pd.DataFrame(w)


def autokorelacja(x):
    """ACF, opóźnienie pierwszego przejścia przez zero i przybliżona efektywna liczność n / (1 + 2·Σρ)."""
    x = np.asarray(x) - np.mean(x)
    n = len(x)
    wid = np.fft.irfft(np.abs(np.fft.rfft(x, 2 * n)) ** 2)[:n]
    acf = wid / wid[0]
    zero = int(np.argmax(acf <= 0))
    return dict(r1=float(acf[1]), r12=float(acf[12]), opoznienie_zero_mies=zero,
                n_efektywne=float(n / (1 + 2 * acf[1:zero].sum())))


def rysunek_szeregu(df, stat):
    d = df[df.sn.notna()]
    ost = d[d.tymczasowa == 0]
    tym = d[d.tymczasowa == 1]
    fig, ax = plt.subplots(figsize=(7.4, 3.2))
    ax.axvspan(1790, 1830, color="#BBBBBB", alpha=0.3, lw=0)
    ax.axvspan(1950, 2000, color="#CCBB44", alpha=0.2, lw=0)
    ax.plot(ost.data_ulamkowa, ost.sn, color=TOL[0], lw=0.8)
    ax.plot(tym.data_ulamkowa, tym.sn, color=TOL[1], lw=1.6)
    xm = float(d.loc[d.sn.idxmax(), "data_ulamkowa"])
    ax.annotate(f"maksimum: {stat['max']:.1f}".replace(".", ",") + f"\n({stat['max_daty'][0]})", xy=(xm, stat["max"]),
                xytext=(xm - 30, stat["max"] + 4), fontsize=9, ha="center", va="center",
                arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.set_title("Przebieg 13-miesięcznej wygładzonej całkowitej liczby plam słonecznych")
    ax.set_xlabel("Rok")
    ax.set_ylabel("Liczba plam słonecznych SN (średnia 13-mies.)")
    ax.set_xlim(1745, 2030)
    ax.set_ylim(0, 400)
    ax.legend(handles=[
        Line2D([], [], color=TOL[0], lw=0.8, label=f"wartości ostateczne ({d.data.iloc[0]} – {ost.data.iloc[-1]})"),
        Line2D([], [], color=TOL[1], lw=1.6, label=f"wartości tymczasowe ({tym.data.iloc[0]} – {tym.data.iloc[-1]})"),
        Patch(color="#BBBBBB", alpha=0.3, label="minimum Daltona (ok. 1790–1830)"),
        Patch(color="#CCBB44", alpha=0.2, label="współczesne maksimum (ok. 1950–2000)"),
        Line2D([], [], lw=0, label="po 6 skrajnych miesięcy bez wartości (−1)")],
        fontsize=7.5, loc="upper left", ncols=2, frameon=False, columnspacing=1.0)
    zapisz_rys(fig, RYS / "szereg.png")


def rysunek_cykli(c):
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.4, 3.9), sharex=True, height_ratios=[1.25, 1])
    i_max, i_min = c.sn_max.idxmax(), c.sn_max.idxmin()
    kol = [TOL[6]] * len(c)
    kol[i_max], kol[i_min] = TOL[1], TOL[0]
    a1.bar(c.nr, c.sn_max, color=kol, edgecolor="black", lw=0.3)
    sr = c.sn_max.mean()
    a1.axhline(sr, color="black", lw=0.8, ls="--")
    a1.set_title("Amplituda cykli aktywności słonecznej 1–25")
    a1.set_ylabel("Maksimum cyklu SN")
    a1.set_ylim(0, 340)
    a1.legend(handles=[Patch(fc=TOL[1], ec="black", lw=0.3, label=f"najsilniejszy: cykl {c.nr[i_max]} ({c.sn_max[i_max]:.1f})".replace(".", ",")),
                       Patch(fc=TOL[0], ec="black", lw=0.3, label=f"najsłabszy: cykl {c.nr[i_min]} ({c.sn_max[i_min]:.1f})".replace(".", ",")),
                       Patch(fc=TOL[6], ec="black", lw=0.3, label="pozostałe cykle"),
                       Line2D([], [], color="black", lw=0.8, ls="--", label=f"średnia ({sr:.1f})".replace(".", ","))],
              fontsize=8, ncols=4, loc="upper center", frameon=False, columnspacing=1.0, handlelength=1.5)
    z = c[c.zakonczony == 1]
    a2.bar(z.nr, z.wznoszenie_lata, color=TOL[2], edgecolor="black", lw=0.3, label="wznoszenie (minimum → maksimum)")
    a2.bar(z.nr, z.opadanie_lata, bottom=z.wznoszenie_lata, color=TOL[4], edgecolor="black", lw=0.3,
           label="opadanie (maksimum → następne minimum)")
    sd = z.dlugosc_lata.mean()
    a2.axhline(sd, color="black", lw=0.8, ls="--", label=f"średnia długość ({sd:.1f} roku)".replace(".", ","))
    a2.set_title("Długość zakończonych cykli (cykl 25 trwa)")
    a2.set_xlabel("Numer cyklu")
    a2.set_ylabel("Czas [lata]")
    a2.set_ylim(0, 19)
    a2.set_xticks(range(1, 26))
    a2.set_xlim(0.3, 25.7)
    a2.legend(fontsize=8, ncols=3, loc="upper center", frameon=False, columnspacing=1.0, handlelength=1.5)
    fig.tight_layout()
    zapisz_rys(fig, RYS / "cykle.png")


def main():
    df = czytaj_przetworzone()
    c = wyznacz_cykle(df)
    s = tabela_silso()
    assert len(s) == 25 and len(c) == 25, (len(s), len(c))
    c = c.merge(s, on="nr", how="left")
    c["roznica_min_mies"] = [indeks_mies(a) - indeks_mies(b) for a, b in zip(c.poczatek, c.min_silso)]
    c["roznica_max_mies"] = [indeks_mies(a) - indeks_mies(b) for a, b in zip(c.maksimum, c.max_silso)]
    c["roznica_sn_min"] = (c.sn_min - c.sn_min_silso).round(3)
    c["roznica_sn_max"] = (c.sn_max - c.sn_max_silso).round(3)
    c.to_csv(WYNIKI / "cykle.csv", sep=";", index=False, encoding="utf-8-sig", lineterminator="\r\n")

    # numer cyklu w pliku przetworzonym: od miesiąca minimum (włącznie) do miesiąca przed następnym minimum
    df["nr_cyklu"] = pd.array([pd.NA] * len(df), dtype="Int64")
    pocz = c.poczatek.tolist() + ["9999-99"]
    for i, r in c.iterrows():
        df.loc[(df.data >= pocz[i]) & (df.data < pocz[i + 1]), "nr_cyklu"] = r.nr
    zapisz_przetworzone(df)

    stat = statystyki(df)
    ak = autokorelacja(df.sn.dropna())
    stat.update({f"acf_{k}": v for k, v in ak.items()})
    pd.DataFrame([{k: (", ".join(v) if isinstance(v, list) else v) for k, v in stat.items()}]).T \
        .rename(columns={0: "wartosc"}).rename_axis("miara") \
        .to_csv(WYNIKI / "statystyki_calosc.csv", sep=";", encoding="utf-8-sig", lineterminator="\r\n")
    zapisz_json(WYNIKI / "statystyki_calosc.json", stat)

    rysunek_szeregu(df, stat)
    rysunek_cykli(c)

    print(c[["nr", "poczatek", "sn_min", "maksimum", "sn_max", "wznoszenie_lata", "opadanie_lata", "dlugosc_lata",
             "roznica_min_mies", "roznica_max_mies", "roznica_sn_min", "roznica_sn_max"]].round(2).to_string(index=False))
    print({k: stat[k] for k in ("n", "srednia", "mediana", "odch_std", "q1", "q3", "skosnosc", "kurtoza", "acf_r1", "acf_opoznienie_zero_mies", "acf_n_efektywne")})


if __name__ == "__main__":
    main()
