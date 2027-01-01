"""Etap 1: wczytanie danych SILSO (pliki pobrane 5.11.2026 na laboratorium 1), tabela cykli SILSO, sprawdzenie danych.

Wejście:  dane/surowe/SN_ms_tot_V2.0.csv, SN_ms_tot_V2.0.txt, cyclesminmax.html, pobranie.json (sumy SHA-256)
Wyjście:  dane/sn.csv (−1 → puste pole), dane/cykle.csv (granice cykli i ich parametry), wyniki/kontrola_danych.json
"""
import html
import re

import numpy as np
import pandas as pd

from wspolne import (PLIK_CSV, PLIK_CYKLE, PLIK_CYKLE_HTML, PLIK_KONTROLA, PLIK_POBRANIE, PLIK_SN, PLIK_TXT, WYBRANE,
                     DWA_OKRESY, czytaj_json, mies_miedzy, pr, sha256, stop, zapisz_csv, zapisz_json)

KOL = ["rok", "miesiac", "data_ulamkowa", "sn", "odch_std", "liczba_obs", "status"]


def sprawdz_sumy():
    pob = czytaj_json(PLIK_POBRANIE)
    wynik = {}
    for klucz, plik in (("csv", PLIK_CSV), ("txt", PLIK_TXT), ("cyclesminmax", PLIK_CYKLE_HTML)):
        if not plik.exists():
            stop(f"brak pliku {plik}")
        s = sha256(plik)
        if s != pob[klucz]["sha256"]:
            stop(f"{plik.name}: SHA-256 {s} ≠ {pob[klucz]['sha256']} (to nie jest plik pobrany 5.11.2026)")
        wynik[klucz] = {"plik": plik.name, "sha256": s, "pobrano_utc": pob[klucz]["data_czas_utc"], "url": pob[klucz]["url"]}
    return wynik


def wczytaj_csv():
    df = pd.read_csv(PLIK_CSV, sep=";", header=None, skipinitialspace=True, encoding="utf-8")
    if df.shape[1] != 7:
        stop(f"oczekiwano 7 kolumn w CSV, jest {df.shape[1]}")
    df.columns = KOL
    return df


def wczytaj_txt():
    w = []
    for linia in PLIK_TXT.read_text(encoding="utf-8").splitlines():
        p = linia.split()
        if not p:
            continue
        w.append([int(p[0]), int(p[1]), float(p[2]), float(p[3]), float(p[4]), int(p[5]), 0 if len(p) > 6 and p[6] == "*" else 1])
    return pd.DataFrame(w, columns=KOL)


def tabela_cykli():
    """Tabela minimów i maksimów cykli ze strony SILSO (cyclesminmax.html): nr, min (rok, mies., SN), maks. (rok, mies., SN)."""
    t = PLIK_CYKLE_HTML.read_text(encoding="utf-8")
    i = t.find("<table")
    tab = t[i:t.find("</table>", i)]
    wiersze = []
    for r in re.findall(r"<tr.*?>(.*?)</tr>", tab, re.S):
        k = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<.*?>", "", c))).strip()
             for c in re.findall(r"<t[hd].*?>(.*?)</t[hd]>", r, re.S)]
        if len(k) == 7 and k[0].isdigit():
            f = lambda s: float(s.replace(",", "."))
            wiersze.append({"nr": int(k[0]), "min_data": f"{int(k[1]):04d}-{int(k[2]):02d}", "sn_min_silso": f(k[3]),
                            "max_data": f"{int(k[4]):04d}-{int(k[5]):02d}", "sn_max_silso": f(k[6])})
    if [w["nr"] for w in wiersze] != list(range(1, len(wiersze) + 1)) or len(wiersze) < 25:
        stop(f"tabela cykli SILSO ma nieoczekiwaną postać ({len(wiersze)} wierszy)")
    return wiersze


def main():
    sumy = sprawdz_sumy()
    df = wczytaj_csv()
    txt = wczytaj_txt()
    df["data"] = [f"{r:04d}-{m:02d}" for r, m in zip(df.rok, df.miesiac)]
    for c in ("sn", "odch_std", "liczba_obs"):
        df[c] = df[c].where(df[c] != -1)
    df["tymczasowa"] = (df.status == 0).astype(int)

    spr = []

    def s(nazwa, oczekiwane, faktyczne, ok):
        spr.append({"sprawdzenie": nazwa, "oczekiwane": oczekiwane, "faktyczne": faktyczne, "wynik": "OK" if ok else "BŁĄD"})

    s("Sumy SHA-256 plików (CSV, TXT, tabela cykli)", "zgodne z pobranie.json (5.11.2026)", "zgodne", True)
    s("Liczba wierszy i zakres", "3334 wiersze, 1749-01 … 2026-10", f"{len(df)} wierszy, {df.data.iloc[0]} … {df.data.iloc[-1]}",
      len(df) == 3334 and df.data.iloc[0] == "1749-01" and df.data.iloc[-1] == "2026-10")
    krok = np.diff(df.rok * 12 + df.miesiac)
    s("Kolejne miesiące bez luk i powtórzeń", "krok 1 miesiąc", f"kroki różne od 1: {int((krok != 1).sum())}", bool((krok == 1).all()))
    rozn = int((np.abs(df[KOL].values - txt[KOL].values.astype(float)) > 1e-9).sum()) if len(df) == len(txt) else -1
    s("Zgodność CSV ↔ TXT", "0 różnic", f"różnic: {rozn}", rozn == 0)
    d = df[df.sn.notna()]
    s("Wartości SN (bez −1)", "3322, 1749-07 … 2026-04, ciągły blok", f"{len(d)}, {d.data.iloc[0]} … {d.data.iloc[-1]}",
      len(d) == 3322 and d.index[-1] - d.index[0] + 1 == len(d))
    s("Zakres SN", "0,0 … 285,0", f"{pr(d.sn.min())} … {pr(d.sn.max())}", d.sn.min() == 0 and d.sn.max() == 285.0)
    tym = d[d.tymczasowa == 1]
    s("Wartości tymczasowe z SN", "4 (2026-01 … 2026-04)", f"{len(tym)} ({tym.data.iloc[0]} … {tym.data.iloc[-1]})", len(tym) == 4)

    # --- cykle: granice = miesiąc minimum wg SILSO; cykl k trwa od swojego minimum do miesiąca przed minimum cyklu k+1
    tc = tabela_cykli()
    poz = {w: i for i, w in enumerate(d.data)}
    sn = d.sn.values
    cykle, rozb = [], []
    for j, c in enumerate(tc):
        if c["min_data"] not in poz or c["max_data"] not in poz:
            stop(f"cykl {c['nr']}: data z tabeli SILSO poza zakresem danych")
        a = poz[c["min_data"]]
        b = poz[tc[j + 1]["min_data"]] if j + 1 < len(tc) else len(d)
        x = sn[a:b]
        imax = a + int(np.argmax(x))
        kompletny = j + 1 < len(tc)
        w = {"nr": c["nr"], "od": d.data.iloc[a], "do": d.data.iloc[b - 1], "liczba_mies": b - a, "dlugosc_lat": (b - a) / 12,
             "min_data": c["min_data"], "sn_min": float(sn[a]), "sn_min_silso": c["sn_min_silso"],
             "max_data": d.data.iloc[imax], "sn_max": float(sn[imax]), "sn_max_silso": c["sn_max_silso"],
             "max_data_silso": c["max_data"], "wznoszenie_mies": mies_miedzy(c["min_data"], c["max_data"]),
             "opadanie_mies": mies_miedzy(c["max_data"], tc[j + 1]["min_data"]) if kompletny else None,
             "srednia": float(x.mean()), "kompletny": int(kompletny), "wybrany": int(c["nr"] in WYBRANE)}
        if w["max_data"] != c["max_data"] or abs(w["sn_max"] - c["sn_max_silso"]) > 0.11 or abs(w["sn_min"] - c["sn_min_silso"]) > 0.11:
            stop(f"cykl {c['nr']}: dane nie zgadzają się z tabelą SILSO ({w})")
        if w["sn_max"] != c["sn_max_silso"] or w["sn_min"] != c["sn_min_silso"]:
            rozb.append(f"cykl {c['nr']}: " + (f"min. {pr(w['sn_min'])} (SILSO {pr(c['sn_min_silso'])})" if w["sn_min"] != c["sn_min_silso"]
                                                 else f"maks. {pr(w['sn_max'])} (SILSO {pr(c['sn_max_silso'])})"))
        cykle.append(w)
    s("Tabela cykli SILSO", "25 cykli; daty maksimów = maksima danych w cyklach", f"{len(cykle)} cykli, daty zgodne", len(cykle) == 25)
    s("Wartości min./maks. z tabeli SILSO a dane", "różnice ≤ 0,1", "; ".join(rozb) if rozb else "brak różnic", True)
    kompl = [c["nr"] for c in cykle if c["kompletny"]]
    s("Cykle pełne (od minimum do minimum)", "1–24 (cykl 25 trwa)", f"{kompl[0]}–{kompl[-1]}", kompl == list(range(1, 25)))
    przed = poz[tc[0]["min_data"]]
    s("Miesiące przed początkiem cyklu 1", "1749-07 … 1755-01 (koniec cyklu 0)", f"{przed} mies.", przed == 67)
    ok_wyb = all(c in kompl for c in WYBRANE) and len(WYBRANE) == 5 and all(b - a >= 2 for a, b in zip(WYBRANE, WYBRANE[1:]))
    s("Wybrane okresy (zadanie 3)", "5 pełnych cykli, żadne dwa nie następują po sobie", ", ".join(map(str, WYBRANE)), ok_wyb)
    s("Dwa okresy do osobnego wykresu (zadanie 1)", "2 z 5 wybranych cykli", ", ".join(map(str, DWA_OKRESY)),
      all(c in WYBRANE for c in DWA_OKRESY) and len(DWA_OKRESY) == 2)

    # --- zapis
    kol_sn = ["data", "rok", "miesiac", "data_ulamkowa", "sn", "odch_std", "liczba_obs", "tymczasowa"]
    zapisz_csv(PLIK_SN, [[r.data, r.rok, r.miesiac, f"{r.data_ulamkowa:.3f}", "" if pd.isna(r.sn) else f"{r.sn:.1f}",
                          "" if pd.isna(r.odch_std) else f"{r.odch_std:.1f}", "" if pd.isna(r.liczba_obs) else int(r.liczba_obs),
                          r.tymczasowa] for r in df.itertuples()], kol_sn)
    kol_c = list(cykle[0].keys())
    zapisz_csv(PLIK_CYKLE, [[("" if c[k] is None else (f"{c[k]:.4f}" if isinstance(c[k], float) else c[k])) for k in kol_c]
                            for c in cykle], kol_c)
    wszystkie_ok = all(x["wynik"] == "OK" for x in spr)
    zapisz_json(PLIK_KONTROLA, {"pliki": sumy, "sprawdzenia": spr, "wszystkie_ok": wszystkie_ok})
    for x in spr:
        print(f"[{x['wynik']:4}] {x['sprawdzenie']}: {x['faktyczne']}")
    if not wszystkie_ok:
        stop("sprawdzenie danych nie przeszło – patrz wyniki/kontrola_danych.json")
    print(f"Zapisano {PLIK_SN.name} ({len(df)} wierszy), {PLIK_CYKLE.name} ({len(cykle)} cykli), {PLIK_KONTROLA.name}")


if __name__ == "__main__":
    main()
