"""Faza 6: sprawozdanie/dane.json – wszystkie liczby, które pojawiają się w tekście sprawozdania."""
import csv

import numpy as np
import pandas as pd

from wspolne import (KANDYDACI_SZEROKOSCI, KOLUMNY, MAKS_ODCHYLENIE_PROC, MIN_LICZNOSC, ODSTEP_MINIMOW_MIES, PLIK_CSV,
                     PLIK_POBRANIE, PROG_NISKI, PROG_WYSOKI, PROMINENCJA_MINIMOW, SPRAWOZDANIE,
                     SZEROKOSC_PRZEDZIALU, WYNIKI, czytaj_json, czytaj_przetworzone, zapisz_json)

FRAGMENT = ["1749-01", "1749-06", "1749-07", "1818-06", "1818-07", "2025-12", "2026-01", "2026-04", "2026-05", "2026-10"]


def csv_tab(nazwa):
    return pd.read_csv(WYNIKI / nazwa, sep=";", encoding="utf-8-sig")


def rekordy(t):
    return t.astype(object).where(t.notna(), None).to_dict("records")


def fragment():
    with open(PLIK_CSV, encoding="utf-8", newline="") as f:
        w = [[p.strip() for p in r] for r in csv.reader(f, delimiter=";") if r]
    return [r for r in w if f"{r[0]}-{r[1]}" in FRAGMENT]


def cykle_podsumowanie(c, df):
    z = c[c.zakonczony == 1]
    imx, imn = c.sn_max.idxmax(), c.sn_max.idxmin()
    idl, ikr = z.dlugosc_lata.idxmax(), z.dlugosc_lata.idxmin()
    wyj = z[z.wznoszenie_lata >= z.opadanie_lata]
    roz = c[(c.roznica_min_mies != 0) | (c.roznica_max_mies != 0)]
    roz_sn = c[(c.roznica_sn_min != 0) | (c.roznica_sn_max != 0)]

    def amp(a, b):
        return float(c[c.nr.between(a, b)].sn_max.mean())

    c24, c25 = c[c.nr == 24].iloc[0], c[c.nr == 25].iloc[0]
    wazne = df[df.sn.notna()]
    return dict(
        liczba=len(c), zakonczone=len(z), dlugosc_srednia=float(z.dlugosc_lata.mean()),
        dlugosc_odch=float(z.dlugosc_lata.std(ddof=1)), dlugosc_min=float(z.dlugosc_lata.min()), dlugosc_min_nr=int(c.nr[ikr]),
        dlugosc_max=float(z.dlugosc_lata.max()), dlugosc_max_nr=int(c.nr[idl]),
        amp_srednia=float(c.sn_max.mean()), amp_max=float(c.sn_max[imx]), amp_max_nr=int(c.nr[imx]), amp_max_data=c.maksimum[imx],
        amp_min=float(c.sn_max[imn]), amp_min_nr=int(c.nr[imn]), amp_min_data=c.maksimum[imn],
        amp_stosunek=float(c.sn_max[imx] / c.sn_max[imn]),
        wznoszenie_srednie=float(z.wznoszenie_lata.mean()), opadanie_srednie=float(z.opadanie_lata.mean()),
        wznoszenie_krotsze=int((z.wznoszenie_lata < z.opadanie_lata).sum()), wyjatki_asymetrii=[int(x) for x in wyj.nr],
        korelacja_wznoszenie_amplituda=float(np.corrcoef(z.wznoszenie_lata, z.sn_max)[0, 1]),
        sn_min_najwyzsze=float(c.sn_min.max()), cykle_max_powyzej_progu=int((c.sn_max > PROG_WYSOKI).sum()),
        amp_5_7=amp(5, 7), amp_17_22=amp(17, 22), amp_23_25=amp(23, 25),
        amp_12_16=amp(12, 16),
        zgodne_daty=int(len(c) - len(roz)), roznice_dat=[dict(nr=int(r.nr), min=r.poczatek, min_silso=r.min_silso, r=int(r.roznica_min_mies))
                                                         for r in roz.itertuples()],
        maks_roznica_mies=int(max(c.roznica_min_mies.abs().max(), c.roznica_max_mies.abs().max())),
        maks_roznica_sn=float(max(c.roznica_sn_min.abs().max(), c.roznica_sn_max.abs().max())),
        roznice_sn_nr=[int(x) for x in roz_sn.nr],
        c24_max=float(c24.sn_max), c24_data=c24.maksimum, c25_max=float(c25.sn_max), c25_data=c25.maksimum,
        c25_min=c25.poczatek, c25_sn_min=float(c25.sn_min), c25_silso_data=c25.max_silso, c25_wznoszenie=float(c25.wznoszenie_lata),
        c25_wzgledem_c24_proc=float(100 * (c25.sn_max / c24.sn_max - 1)),
        c25_wzgledem_sredniej_proc=float(100 * (c25.sn_max / c.sn_max.mean() - 1)),
        ostatnia_wartosc=float(wazne.sn.iloc[-1]), ostatnia_data=wazne.data.iloc[-1])


def odstajace_cykle(df, stat):
    w = {}
    for s in stat:
        if s["zakres"] == "Cały szereg":
            continue
        d = df[(df.okres == s["zakres"]) & ((df.sn > s["granica_gorna"]) | (df.sn < s["granica_dolna"]))]
        if len(d):
            w[s["zakres"]] = dict(liczba=len(d), cykle=sorted({int(x) for x in d.nr_cyklu}), od=d.data.iloc[0], do=d.data.iloc[-1])
    return w


def main():
    df = czytaj_przetworzone()
    c = csv_tab("cykle.csv")
    stat = czytaj_json(WYNIKI / "statystyki_okresy.json")
    calosc = czytaj_json(WYNIKI / "statystyki_calosc.json")
    k = czytaj_json(WYNIKI / "kontrola_danych.json")
    wazne = df[df.sn.notna()]
    n_w = len(wazne)
    bez_odch = int(wazne.odch_std.isna().sum())
    bez_obs = int(wazne.liczba_obs.isna().sum())
    obs = df.liczba_obs.astype("float64")
    hist = csv_tab("histogram_liczebnosci.csv")
    okresy = csv_tab("okresy.csv")
    epoki = csv_tab("okresy_wariant_epoki.csv")
    o_stat = {s["zakres"]: s for s in stat}
    zero = k["miesiace_zero_obs"]["lista"]

    d = dict(
        pobranie=czytaj_json(PLIK_POBRANIE), kontrola=k,
        kompletnosc=dict(
            wiersze=len(df), wazne=n_w, wazne_proc=100 * n_w / len(df), braki=len(df) - n_w,
            bez_odch=bez_odch, bez_odch_proc=100 * bez_odch / n_w, bez_obs=bez_obs, bez_obs_proc=100 * bez_obs / n_w,
            sn_przy_zero_obs=float(df.loc[df.data == zero[0], "sn"].iloc[0]), data_zero_obs=zero[0],
            obs_mediana_1818_1849=float(obs[df.rok.between(1818, 1849)].median()),
            obs_mediana_2000_2025=float(obs[df.rok.between(2000, 2025)].median()),
            tymczasowe_sn=[dict(data=r.data, sn=float(r.sn)) for r in wazne[wazne.tymczasowa == 1].itertuples()]),
        fragment=fragment(), kolumny=[list(x) for x in KOLUMNY],
        przyklad_wiersza=PLIK_CSV.read_text(encoding="utf-8").splitlines()[6],
        parametry=dict(odstep_minimow=ODSTEP_MINIMOW_MIES, prominencja=PROMINENCJA_MINIMOW,
                       maks_odchylenie=MAKS_ODCHYLENIE_PROC, kandydaci=KANDYDACI_SZEROKOSCI),
        cykle=rekordy(c), cykle_pods=cykle_podsumowanie(c, df),
        calosc=calosc, statystyki={s["zakres"]: s for s in stat},
        okresy=rekordy(okresy), epoki=rekordy(epoki),
        okresy_pods=dict(n_min=int(okresy.n_miesiecy.min()), n_max=int(okresy.n_miesiecy.max()),
                         n_suma=int(okresy.n_miesiecy.sum()), odch_min=float(okresy.odchylenie_od_sredniej_proc.min()),
                         odch_max=float(okresy.odchylenie_od_sredniej_proc.max()),
                         epoki_n_min=int(epoki.n_miesiecy.min()), epoki_n_max=int(epoki.n_miesiecy.max()),
                         epoki_odch_min=float(epoki.odchylenie_od_sredniej_proc.min()),
                         epoki_odch_max=float(epoki.odchylenie_od_sredniej_proc.max()),
                         poza=n_w - int(okresy.n_miesiecy.sum()), poza_od=wazne.data.iloc[0],
                         poza_do=wazne[wazne.okres.isna()].data.iloc[-1],
                         mediana_max=max(o_stat[o]["mediana"] for o in okresy.okres),
                         mediana_min=min(o_stat[o]["mediana"] for o in okresy.okres)),
        odstajace=odstajace_cykle(df, stat), obserwacje=czytaj_json(WYNIKI / "wstepne_obserwacje.json"),
        reguly=rekordy(csv_tab("przedzialy_reguly.csv")), kandydaci=rekordy(csv_tab("przedzialy_kandydaci.csv")),
        przedzialy=czytaj_json(WYNIKI / "przedzialy_wybor.json"), liczebnosci=rekordy(hist),
        pierwszy_przedzial_proc=100 * float(hist["Cały szereg"].iloc[0]) / n_w,
        progi=dict(niski=PROG_NISKI, wysoki=PROG_WYSOKI), szerokosc=SZEROKOSC_PRZEDZIALU, min_licznosc=MIN_LICZNOSC)
    zapisz_json(SPRAWOZDANIE / "dane.json", d)
    print({a: b for a, b in d["cykle_pods"].items() if not isinstance(b, list)})
    print(d["kompletnosc"])
    print(d["odstajace"], d["pierwszy_przedzial_proc"])


if __name__ == "__main__":
    main()
