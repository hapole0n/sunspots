"""Faza 4a: podział na 5 okresów (całe cykle), porównanie z wariantem epok, zapis okresów i rysunek."""
import sys

import pandas as pd

from wspolne import (KOLORY_OKRESOW, MAKS_ODCHYLENIE_PROC, OKRESY, RYS, WYNIKI, czytaj_przetworzone, styl_rysunkow, zapisz_przetworzone,
                     zapisz_rys)

plt = styl_rysunkow()
EPOKI = [("przed minimum Daltona", 1, 4), ("minimum Daltona", 5, 7), ("XIX wiek", 8, 14),
         ("współczesne maksimum", 15, 23), ("ostatnie cykle", 24, 25)]


def policz(df, podzial):
    w = []
    for nazwa, a, b in podzial:
        d = df[df.nr_cyklu.between(a, b) & df.sn.notna()]
        w.append(dict(okres=nazwa, cykle=f"{a}–{b}", od=d.data.iloc[0], do=d.data.iloc[-1], n_miesiecy=len(d),
                      n_tymczasowych=int(d.tymczasowa.sum())))
    t = pd.DataFrame(w)
    t["odchylenie_od_sredniej_proc"] = (100 * (t.n_miesiecy / t.n_miesiecy.mean() - 1)).round(1)
    return t


def main():
    df = czytaj_przetworzone()
    t = policz(df, OKRESY)
    e = policz(df, EPOKI)
    t["rok_od"] = t.od.str[:4].astype(int)
    t["rok_do"] = t.do.str[:4].astype(int)
    t.to_csv(WYNIKI / "okresy.csv", sep=";", index=False, encoding="utf-8-sig", lineterminator="\r\n")
    e.to_csv(WYNIKI / "okresy_wariant_epoki.csv", sep=";", index=False, encoding="utf-8-sig", lineterminator="\r\n")
    if t.odchylenie_od_sredniej_proc.abs().max() > MAKS_ODCHYLENIE_PROC:
        sys.exit("STOP: kryterium 2 (porównywalna liczba miesięcy) niespełnione")

    df["okres"] = pd.Series([None] * len(df), dtype="object")
    for nazwa, a, b in OKRESY:
        df.loc[df.nr_cyklu.between(a, b) & df.sn.notna(), "okres"] = nazwa
    zapisz_przetworzone(df)

    d = df[df.sn.notna()]
    fig, ax = plt.subplots(figsize=(7.4, 3.2))
    for r, kol in zip(t.itertuples(), KOLORY_OKRESOW):
        x = d[d.okres == r.okres].data_ulamkowa
        ax.axvspan(x.min(), x.max(), color=kol, alpha=0.18, lw=0,
                   label=f"{r.okres}: cykle {r.cykle}, {r.od} – {r.do}, n = {r.n_miesiecy}")
        ax.text((x.min() + x.max()) / 2, 303, r.okres, ha="center", va="center", fontsize=12, fontweight="bold")
    wyl = d[d.okres.isna()]
    ax.axvspan(wyl.data_ulamkowa.min(), wyl.data_ulamkowa.max(), color="#BBBBBB", alpha=0.35, lw=0,
               label=f"poza okresami: {wyl.data.iloc[0]} – {wyl.data.iloc[-1]}, n = {len(wyl)}")
    ax.plot(d.data_ulamkowa, d.sn, color="black", lw=0.6, label="SN (średnia 13-mies.)")
    ax.set_title("Podział szeregu na pięć okresów złożonych z całych cykli")
    ax.set_xlabel("Rok")
    ax.set_ylabel("Liczba plam słonecznych SN\n(średnia 13-mies.)")
    ax.set_xlim(1745, 2030)
    ax.set_ylim(0, 325)
    ax.legend(fontsize=7.5, ncols=3, loc="upper center", bbox_to_anchor=(0.5, -0.17), frameon=False, columnspacing=1.0)
    zapisz_rys(fig, RYS / "okresy.png")
    print(t.to_string(index=False))
    print(e.to_string(index=False))
    print(f"Poza okresami: {len(wyl)} miesięcy ({wyl.data.iloc[0]} – {wyl.data.iloc[-1]})")


if __name__ == "__main__":
    main()
