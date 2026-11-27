"""Etap 2: analiza – statystyki całego zbioru i 5 okresów, wykresy pudełkowe (liczby), dobór przedziałów histogramu,
funkcja autokorelacji, periodogram. Wszystkie liczby do sprawozdania trafiają do sprawozdanie/dane.json.

Wejście:  dane/sn.csv, dane/cykle.csv (z etapu 1)
Wyjście:  wyniki/*.csv, sprawozdanie/dane.json
"""
import math

import numpy as np

from wspolne import (ACF_MAKS_MIES, DWA_OKRESY, KANDYDACI_SZEROKOSCI, MAKS_W_RZADKIM, PLIK_DANE_RAPORTU, PLIK_KONTROLA,
                     WIDMO_NFFT, WIDMO_ZAKRES_LAT, WYBRANE, WYNIKI, acf, czytaj_cykle, czytaj_json, czytaj_sn,
                     dobierz_szerokosc, krawedzie, periodogram, pudelko, statystyki, stop, zapisz_csv, zapisz_json)

MIARY = ["n", "srednia", "mediana", "odch_std", "wariancja", "wsp_zmiennosci", "min", "max", "rozstep", "q1", "q3", "iqr",
         "p10", "p90", "skosnosc", "kurtoza"]


def sugestie_regul(x):
    """Szerokość przedziału wg reguł Sturgesa, Scotta i Freedmana–Diaconisa (tylko punkt odniesienia)."""
    x = np.asarray(x, float)
    n = x.size
    k = 1 + math.log2(n)
    iqr = float(np.subtract(*np.percentile(x, [75, 25])))
    return {"n": n, "sturges_k": k, "sturges_h": (x.max() - x.min()) / k, "scott_h": 3.49 * x.std(ddof=1) / n ** (1 / 3),
            "fd_h": 2 * iqr / n ** (1 / 3)}


def main():
    kontrola = czytaj_json(PLIK_KONTROLA)
    if not kontrola["wszystkie_ok"]:
        stop("najpierw 01_dane.py musi dać same OK")
    df = czytaj_sn()
    cy = czytaj_cykle()
    d = df[df.sn.notna()].reset_index(drop=True)
    x = d.sn.values.astype(float)
    poz = {w: i for i, w in enumerate(d.data)}

    def zakres_cyklu(nr):
        c = cy[cy.nr == nr].iloc[0]
        return poz[c.od], poz[c.do] + 1

    # --- 1. statystyki całego zbioru i wszystkich cykli
    st_cal = statystyki(x)
    st_cal["data_min"] = d.data[x == x.min()].tolist()
    st_cal["data_max"] = d.data[x == x.max()].tolist()
    st_cykle = {}
    for nr in cy.nr:
        a, b = zakres_cyklu(nr)
        st_cykle[int(nr)] = statystyki(x[a:b])
    zapisz_csv(WYNIKI / "statystyki_cykli.csv",
               [[nr, cy[cy.nr == nr].od.iloc[0], cy[cy.nr == nr].do.iloc[0]] + [f"{st_cykle[nr][m]:.4f}" for m in MIARY]
                for nr in st_cykle], ["cykl", "od", "do"] + MIARY)
    zapisz_csv(WYNIKI / "statystyki_calosc.csv", [[m, f"{st_cal[m]:.6f}"] for m in MIARY], ["miara", "wartosc"])

    # --- 2. pięć okresów (zadanie 3) + wykresy pudełkowe
    okresy = {}
    for nr in WYBRANE:
        a, b = zakres_cyklu(nr)
        okresy[str(nr)] = x[a:b]
    serie = dict(okresy, calosc=x)
    pud = {k: pudelko(v) for k, v in serie.items()}
    odst = d.data[(x < pud["calosc"]["granica_dol"]) | (x > pud["calosc"]["granica_gora"])].tolist()
    pud["calosc"]["daty_odstajacych"] = odst
    zapisz_csv(WYNIKI / "statystyki_okresow.csv",
               [[m] + [f"{st_cykle[nr][m]:.4f}" for nr in WYBRANE] + [f"{st_cal[m]:.4f}"] for m in MIARY],
               ["miara"] + [f"cykl_{nr}" for nr in WYBRANE] + ["calosc"])

    # --- 3. histogramy: wspólne przedziały [0, h), [h, 2h), …; najmniejsze h bez przedziałów z ≤ 3 wartościami
    h, kand = dobierz_szerokosc(serie)
    for w in kand:
        w["k_calosc"] = len(krawedzie(w["h"], x.max())) - 1
        w["razem_rzadkich"] = sum(w[k] for k in serie)
    dop = [w["h"] for w in kand if w["dopuszczalna"]]
    kraw = krawedzie(h, x.max())
    licz = {k: np.histogram(v, kraw)[0].tolist() for k, v in serie.items()}
    zapisz_csv(WYNIKI / "histogram_kandydaci.csv", [[w[c] for c in ["h", "k_calosc"] + list(serie) + ["razem_rzadkich", "dopuszczalna"]]
                                                   for w in kand], ["h", "k_calosc"] + list(serie) + ["razem_rzadkich", "dopuszczalna"])
    zapisz_csv(WYNIKI / "histogram_liczebnosci.csv",
               [[f"[{kraw[i]:g}; {kraw[i + 1]:g})"] + [licz[k][i] for k in serie] for i in range(len(kraw) - 1)],
               ["przedzial"] + list(serie))
    reguly = {k: sugestie_regul(v) for k, v in serie.items()}

    # --- 4. funkcja autokorelacji całego szeregu (zadanie 5)
    r = acf(x, ACF_MAKS_MIES)
    zapisz_csv(WYNIKI / "acf.csv", [[k, f"{k / 12:.4f}", f"{r[k]:.6f}"] for k in range(len(r))], ["przesuniecie_mies", "przesuniecie_lat", "r"])
    zera = [k for k in range(1, len(r)) if (r[k - 1] > 0 >= r[k]) or (r[k - 1] < 0 <= r[k])]
    maks = [k for k in range(1, len(r) - 1) if r[k] > r[k - 1] and r[k] >= r[k + 1]]
    mins = [k for k in range(1, len(r) - 1) if r[k] < r[k - 1] and r[k] <= r[k + 1]]
    pkt = lambda k: {"mies": k, "lata": k / 12, "r": float(r[k])}
    acf_info = {"n": int(x.size), "granica": 1.96 / math.sqrt(x.size), "pierwsze_zero": pkt(zera[0]),
                "minima": [pkt(k) for k in mins[:4]], "maksima": [pkt(k) for k in maks[:4]],
                "r12": float(r[12]), "r60": float(r[60]), "maks_przes_mies": ACF_MAKS_MIES}

    # --- 5. periodogram (zadanie 6, opcjonalne)
    f, p = periodogram(x, WIDMO_NFFT)
    m = (f > 1 / WIDMO_ZAKRES_LAT[1]) & (f < 1 / WIDMO_ZAKRES_LAT[0])
    pm = float(p[m].max())
    lok = [j for j in range(1, len(p) - 1) if m[j] and p[j] > p[j - 1] and p[j] >= p[j + 1]]
    lok = sorted(lok, key=lambda j: -p[j])[:4]
    szczyty = [{"f": float(f[j]), "okres_lat": float(1 / f[j]), "moc_wzgl": float(p[j] / pm)} for j in lok]
    sel = np.nonzero(m)[0]
    zapisz_csv(WYNIKI / "widmo.csv", [[f"{f[j]:.6f}", f"{1 / f[j]:.4f}", f"{p[j] / pm:.6f}"] for j in sel],
               ["czestotliwosc_1_na_rok", "okres_lat", "moc_wzgledna"])
    krotkie = (f > 1 / 5.0) & (f < 1 / WIDMO_ZAKRES_LAT[0])
    widmo_info = {"maks_moc_ponizej_5_lat": float(p[krotkie].max() / pm), "nfft": WIDMO_NFFT, "okno": "Hann", "rozdzielczosc_1_na_rok": 12 / x.size, "dlugosc_lat": x.size / 12,
                  "szczyty": szczyty, "zakres_lat": WIDMO_ZAKRES_LAT}

    # --- 6. dodatkowe fakty do opisu
    kompl = cy[cy.kompletny == 1]
    stulecia = []
    for a, b in ((1749, 1800), (1800, 1900), (1900, 2000), (2000, 2100)):
        mm = (d.rok >= a) & (d.rok < b)
        stulecia.append({"od": d.data[mm].iloc[0], "do": d.data[mm].iloc[-1], "n": int(mm.sum()), "srednia": float(x[mm].mean())})
    lokalne = {}
    for nr in DWA_OKRESY:
        a, b = zakres_cyklu(nr)
        lokalne[str(nr)] = [{"data": d.data[i], "sn": float(x[i])} for i in range(a + 1, b - 1)
                            if x[i] > x[i - 1] and x[i] >= x[i + 1] and x[i] >= 0.5 * x[a:b].max()]
    pow_sr = {}
    for nr in WYBRANE:
        a, b = zakres_cyklu(nr)
        pow_sr[str(nr)] = {"powyzej_sredniej": int((x[a:b] > st_cal["srednia"]).sum()), "zera": int((x[a:b] == 0).sum()),
                           "ponizej_10": int((x[a:b] < 10).sum())}
    fakty = {
        "liczba_wierszy": int(len(df)), "pierwszy_wiersz": df.data.iloc[0], "ostatni_wiersz": df.data.iloc[-1],
        "pierwsza_wartosc": d.data.iloc[0], "ostatnia_wartosc": d.data.iloc[-1], "lata_danych": x.size / 12,
        "tymczasowe": d.data[d.tymczasowa == 1].tolist(), "zera": d.data[x == 0].tolist(),
        "ponizej_10": int((x < 10).sum()), "co_najmniej_200": int((x >= 200).sum()),
        "przed_cyklem_1": int(poz[cy.od.iloc[0]]), "stulecia": stulecia, "lokalne_maksima": lokalne, "okresy": pow_sr,
        "co_najmniej_250": int((x >= 250).sum()),
        "dlugosc_cyklu": {"srednia": float(kompl.liczba_mies.mean() / 12), "min": float(kompl.liczba_mies.min() / 12),
                          "max": float(kompl.liczba_mies.max() / 12),
                          "nr_min": int(kompl.nr[kompl.liczba_mies.idxmin()]), "nr_max": int(kompl.nr[kompl.liczba_mies.idxmax()])},
        "maksima_cykli": {"srednia": float(kompl.sn_max.mean()), "mediana": float(kompl.sn_max.median()),
                          "min": float(kompl.sn_max.min()), "nr_min": int(kompl.nr[kompl.sn_max.idxmin()]),
                          "max": float(kompl.sn_max.max()), "nr_max": int(kompl.nr[kompl.sn_max.idxmax()])},
        "srednie_cykli": {"min": float(kompl.srednia.min()), "nr_min": int(kompl.nr[kompl.srednia.idxmin()]),
                          "max": float(kompl.srednia.max()), "nr_max": int(kompl.nr[kompl.srednia.idxmax()])},
    }

    dane = {
        "kontrola": kontrola, "fakty": fakty,
        "cykle": [{k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in r.items()}
                  for r in cy.to_dict(orient="records")],
        "wybrane": WYBRANE, "dwa_okresy": DWA_OKRESY,
        "stat_calosc": st_cal, "stat_cykle": {str(k): v for k, v in st_cykle.items()},
        "pudelka": pud,
        "histogram": {"szerokosc": h, "krawedzie": kraw.tolist(), "liczebnosci": licz, "kandydaci": kand,
                      "maks_w_rzadkim": MAKS_W_RZADKIM, "reguly": reguly},
        "acf": acf_info, "widmo": widmo_info,
    }
    zapisz_json(PLIK_DANE_RAPORTU, dane)

    print(f"Cały zbiór: n = {st_cal['n']}, średnia {st_cal['srednia']:.2f}, mediana {st_cal['mediana']:.2f}, "
          f"odch. std {st_cal['odch_std']:.2f}, skośność {st_cal['skosnosc']:.3f}, kurtoza {st_cal['kurtoza']:.3f}")
    for nr in WYBRANE:
        s = st_cykle[nr]
        print(f"Cykl {nr:2}: n = {s['n']}, średnia {s['srednia']:.2f}, mediana {s['mediana']:.2f}, IQR {s['iqr']:.2f}, max {s['max']:.1f}")
    print(f"Histogram: szerokość przedziału {h} (dopuszczalne: {dop}); liczebności całości: {licz['calosc']}")
    print(f"ACF: pierwsze maksimum {acf_info['maksima'][0]}, pierwsze minimum {acf_info['minima'][0]}")
    print(f"Widmo: szczyty {[round(s['okres_lat'], 2) for s in szczyty]} lat, moc wzgl. {[round(s['moc_wzgl'], 3) for s in szczyty]}")
    print(f"Zapisano {PLIK_DANE_RAPORTU}")


if __name__ == "__main__":
    main()
