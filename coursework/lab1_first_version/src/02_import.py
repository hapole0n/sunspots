"""Faza 2: import pliku SILSO, nadanie nagłówków, legenda, kontrola jakości, zapis CSV/XLSX.

Kolumny nr_cyklu i okres w pliku przetworzonym są tu puste – uzupełniają je 03_przeglad.py i 04_okresy.py.
"""
import calendar
import csv
import sys

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from wspolne import (ATRYBUCJA, DOI, KODY, KOLUMNY, LICENCJA, NAGLOWKI, PLIK_CSV, PLIK_LEGENDA, PLIK_NAGL_CSV,
                     PLIK_NAGL_XLSX, PLIK_POBRANIE, PLIK_PRZETW, PLIK_TXT, URL_CSV, URL_CYKLE, URL_DANE, URL_INFO,
                     URL_TXT, WYNIKI, czytaj_json, ym, zapisz_json)

TOL_DATA = 0.003  # dopuszczalna różnica data_ulamkowa względem środka miesiąca [lata], ok. 1 doby


def wczytaj():
    # Listing w sprawozdaniu pokazuje ten fragment
    typy = {0: "int64", 1: "int64", 2: "float64", 3: "float64", 4: "float64", 5: "int64", 6: "int64"}
    df = pd.read_csv(PLIK_CSV, sep=";", header=None, skipinitialspace=True, dtype=typy, encoding="utf-8")
    if df.shape[1] != 7:
        sys.exit(f"STOP: oczekiwano 7 kolumn, jest {df.shape[1]}")
    df.columns = KODY
    return df


def wczytaj_txt():
    """Plik TXT ma stałą szerokość pól; gwiazdka na końcu wiersza oznacza wartość tymczasową."""
    w = []
    for l in PLIK_TXT.read_text(encoding="utf-8").splitlines():
        p = l.split()
        w.append((int(p[0]), int(p[1]), float(p[2]), float(p[3]), float(p[4]), int(p[5]), 0 if l.rstrip().endswith("*") else 1))
    return pd.DataFrame(w, columns=KODY)


def srodek_miesiaca(r, m):
    dni_roku = 366 if calendar.isleap(r) else 365
    przed = sum(calendar.monthrange(r, i)[1] for i in range(1, m))
    return r + (przed + calendar.monthrange(r, m)[1] / 2) / dni_roku


def zakres(maska, df):
    d = df.loc[maska, "data"]
    return (d.iloc[0], d.iloc[-1]) if len(d) else (None, None)


def ciagly_blok(maska):
    """Czy wartości True tworzą jeden nieprzerwany blok."""
    i = np.flatnonzero(maska.values)
    return len(i) == 0 or (i[-1] - i[0] + 1 == len(i))


def kontrola(df):
    wyn = []

    def spr(nazwa, oczekiwane, faktyczne, ok, uwaga=""):
        wyn.append(dict(sprawdzenie=nazwa, oczekiwane=oczekiwane, faktyczne=faktyczne,
                        wynik="OK" if ok else "UWAGA", uwaga=uwaga))

    idx = df.rok * 12 + df.miesiac - 1
    roznice = idx.diff().dropna()
    spr("Liczba wierszy i zakres dat", "od 1749-01 do ostatniego miesiąca",
        f"{len(df)} wierszy, {df.data.iloc[0]} – {df.data.iloc[-1]}", df.data.iloc[0] == "1749-01")
    spr("Kolejne miesiące bez luk", "krok 1 miesiąc", f"luk: {int((roznice > 1).sum())}", bool((roznice <= 1).all()))
    spr("Duplikaty miesięcy", "0", str(int(df.data.duplicated().sum())), not df.data.duplicated().any())
    spr("Miesiąc w zakresie 1–12", "1–12", f"{df.miesiac.min()}–{df.miesiac.max()}", bool(df.miesiac.between(1, 12).all()))

    teor = np.array([srodek_miesiaca(r, m) for r, m in zip(df.rok, df.miesiac)])
    maks_r = float(np.abs(df.data_ulamkowa - teor).max())
    spr("Spójność daty ułamkowej z rokiem i miesiącem", f"różnica ≤ {TOL_DATA} roku",
        f"maks. różnica {maks_r:.4f} roku", maks_r <= TOL_DATA)

    b_sn, b_od, b_ob = df.sn == -1, df.odch_std == -1, df.liczba_obs == -1
    pocz_sn = df.data.iloc[:6].tolist()
    kon_sn = df.data.iloc[-6:].tolist()
    braki_sn = df.data[b_sn].tolist()
    spr("Braki SN (−1)", "6 pierwszych i 6 ostatnich miesięcy", f"{len(braki_sn)} miesięcy: {braki_sn[0]}…{braki_sn[5]} oraz {braki_sn[6]}…{braki_sn[-1]}",
        braki_sn == pocz_sn + kon_sn)
    # odchylenie: blok początkowy do 1818-06 + 6 ostatnich miesięcy
    pocz_od = df.data[b_od & (df.rok < 1900)]
    kon_od = df.data[b_od & (df.rok >= 1900)]
    spr("Braki odchylenia standardowego (−1)", "do 1818-06 włącznie oraz 6 ostatnich miesięcy",
        f"{pocz_od.iloc[0]}…{pocz_od.iloc[-1]} ({len(pocz_od)}) oraz {kon_od.iloc[0]}…{kon_od.iloc[-1]} ({len(kon_od)})",
        pocz_od.iloc[-1] == "1818-06" and ciagly_blok(b_od & (df.rok < 1900)) and kon_od.tolist() == kon_sn)
    spr("Braki liczby obserwacji (−1)", "do 1817-12 włącznie", f"{zakres(b_ob, df)[0]}…{zakres(b_ob, df)[1]} ({int(b_ob.sum())})",
        zakres(b_ob, df)[1] == "1817-12" and ciagly_blok(b_ob))

    wazne = df[~b_sn]
    spr("Zakres SN (bez −1)", "SN ≥ 0", f"{wazne.sn.min():.1f}–{wazne.sn.max():.1f}", bool((wazne.sn >= 0).all()))
    inne_ujemne = int(((df[["sn", "odch_std"]] < 0) & (df[["sn", "odch_std"]] != -1)).sum().sum()) + int(((df.liczba_obs < 0) & ~b_ob).sum())
    spr("Inne wartości ujemne niż −1", "0", str(inne_ujemne), inne_ujemne == 0)
    zera = wazne[wazne.sn == 0]
    spr("Miesiące z SN = 0", "występują w 1810 r.", f"{len(zera)}: {', '.join(zera.data)}", bool((zera.rok == 1810).any()))
    tym = df[df.status == 0]
    spr("Wartości tymczasowe (status 0)", "ostatnie miesiące szeregu",
        f"{len(tym)}: {tym.data.iloc[0]}…{tym.data.iloc[-1]}; z wartością SN: {int((tym.sn != -1).sum())}",
        ciagly_blok(df.status == 0) and tym.data.iloc[-1] == df.data.iloc[-1])
    zero_obs = df[df.liczba_obs == 0]
    spr("Miesiące z liczbą obserwacji 0", "występują (np. 1824-02); SN oparte na sąsiednich miesiącach",
        f"{len(zero_obs)}: {', '.join(zero_obs.data)}; z wartością SN: {int((zero_obs.sn != -1).sum())}",
        "1824-02" in zero_obs.data.tolist())

    txt = wczytaj_txt()
    roz = {k: int((df[k].values != txt[k].values).sum()) for k in KODY} if len(txt) == len(df) else None
    spr("Zgodność CSV ↔ TXT (wszystkie wartości)", "0 różnic", f"{len(df)} wierszy × 7 kolumn, różnic: {sum(roz.values()) if roz else 'inna liczba wierszy'}",
        bool(roz) and sum(roz.values()) == 0)

    def w(data, kol):
        return df.loc[df.data == data, kol].iloc[0]
    imax = wazne.sn.idxmax()
    spr("Punkt kontrolny: pierwsza wartość", "1749-07 = 135,9", f"{wazne.data.iloc[0]} = {wazne.sn.iloc[0]}", wazne.data.iloc[0] == "1749-07" and wazne.sn.iloc[0] == 135.9)
    spr("Punkt kontrolny: maksimum", "1958-03 = 285,0", f"{df.data[imax]} = {df.sn[imax]}", df.data[imax] == "1958-03" and df.sn[imax] == 285.0)
    spr("Punkt kontrolny: pierwsze odchylenie", "1818-07 = 9,0", f"1818-07 = {w('1818-07', 'odch_std')}", w("1818-07", "odch_std") == 9.0)
    return wyn, dict(zero_obs=zero_obs, zera=zera, tym=tym, b_sn=b_sn, b_od=b_od, b_ob=b_ob, maks_r=maks_r)


def zapisz_z_naglowkami():
    """Tokeny ze źródła bez zmian (usunięte tylko spacje wyrównujące), ten sam separator i kropka dziesiętna."""
    with open(PLIK_CSV, encoding="utf-8", newline="") as f:
        wiersze = [[p.strip() for p in r] for r in csv.reader(f, delimiter=";") if r]
    with open(PLIK_NAGL_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\r\n")
        w.writerow([NAGLOWKI[k] for k in KODY])
        w.writerows(wiersze)
    return len(wiersze)


def zapisz_legende():
    with open(PLIK_LEGENDA, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\r\n")
        w.writerow(["Nr kolumny", "Kod (w programach)", "Nagłówek (tytuł)", "Opis", "Jednostka"])
        for i, (kod, nagl, opis, jedn) in enumerate(KOLUMNY, 1):
            w.writerow([i, kod, nagl, opis, jedn])


def zapisz_xlsx(df, pobranie):
    wb = Workbook()
    ws = wb.active
    ws.title = "Dane"
    gruba = Side(style="thin", color="808080")
    ws.append([NAGLOWKI[k] for k in KODY])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="4477AA")
        c.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
        c.border = Border(bottom=gruba)
    ws.row_dimensions[1].height = 62
    braki = PatternFill("solid", fgColor="F8CBAD")
    tymcz = PatternFill("solid", fgColor="FFF2CC")
    formaty = ["0", "00", "0.000", "0.0", "0.0", "0", "0"]
    for r in df[KODY].itertuples(index=False):
        ws.append([int(r.rok), int(r.miesiac), float(r.data_ulamkowa), float(r.sn), float(r.odch_std), int(r.liczba_obs), int(r.status)])
        i = ws.max_row
        for j, fmt in enumerate(formaty, 1):
            ws.cell(i, j).number_format = fmt
        if r.status == 0:
            for j in range(1, 8):
                ws.cell(i, j).fill = tymcz
        for j, v in ((4, r.sn), (5, r.odch_std), (6, r.liczba_obs)):
            if v == -1:
                ws.cell(i, j).fill = braki
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:G{ws.max_row}"
    for j, s in enumerate([8, 9, 12, 20, 13, 12, 16], 1):
        ws.column_dimensions[get_column_letter(j)].width = s

    wl = wb.create_sheet("Legenda")
    wl.append(["Nr kolumny", "Kod (w programach)", "Nagłówek (tytuł)", "Opis", "Jednostka"])
    for i, (kod, nagl, opis, jedn) in enumerate(KOLUMNY, 1):
        wl.append([i, kod, nagl, opis, jedn])
    for c in wl[1]:
        c.font = Font(bold=True)
    wl.append([])
    wl.append(["Oznaczenia kolorami w arkuszu „Dane”"])
    wl.cell(wl.max_row, 1).font = Font(bold=True)
    wl.append(["", "", "−1 (brak wartości) – kod braku, nie liczba; nie wolno go uśredniać."])
    wl.cell(wl.max_row, 2).fill = braki
    wl.append(["", "", "Wiersz z wartością tymczasową (status 0) – SILSO może ją jeszcze poprawić."])
    wl.cell(wl.max_row, 2).fill = tymcz
    wl.append([])
    wl.append(["Wygładzanie: średnia krocząca z 13 miesięcy wyśrodkowana na danym miesiącu; miesiące skrajne (−6 i +6) "
               "mają wagę 0,5, pozostałe 1, a suma jest dzielona przez 12."])
    wl.append([f"Opis formatu: {URL_INFO}"])
    for k, s in zip("ABCDE", [11, 18, 46, 80, 22]):
        wl.column_dimensions[k].width = s
    for row in wl.iter_rows(min_row=2, max_row=8):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")

    wz = wb.create_sheet("Źródło i licencja")
    c = pobranie["csv"]
    for a, b in [("Atrybucja (wymagana przez SILSO)", ATRYBUCJA), ("DOI", DOI), ("Licencja", LICENCJA),
                 ("Strona z danymi", URL_DANE), ("Plik CSV", URL_CSV), ("Plik TXT", URL_TXT), ("Opis formatu", URL_INFO),
                 ("Minima i maksima cykli", URL_CYKLE), ("Data i czas pobrania (UTC)", c["data_czas_utc"]),
                 ("SHA-256 pliku CSV", c["sha256"]), ("Rozmiar pliku CSV [B]", c["rozmiar_B"]),
                 ("Liczba wierszy", c["liczba_wierszy"]), ("Wersja serii", "2.0 (od 1.07.2015)"),
                 ("Opracowanie", "Oleh Kropyva, grupa IZIwE IP 2.3, Politechnika Lubelska")]:
        wz.append([a, b])
        wz.cell(wz.max_row, 1).font = Font(bold=True)
    wz.column_dimensions["A"].width = 34
    wz.column_dimensions["B"].width = 80
    wb.properties.creator = "Oleh Kropyva"
    wb.properties.title = "13-miesięczna wygładzona całkowita liczba plam słonecznych (WDC-SILSO)"
    wb.save(PLIK_NAGL_XLSX)


def zapisz_przetworzone(df):
    p = df.copy()
    p["brak_sn"] = (p.sn == -1).astype(int)
    p["tymczasowa"] = (p.status == 0).astype(int)
    p["sn"] = p.sn.replace(-1.0, np.nan)
    p["odch_std"] = p.odch_std.replace(-1.0, np.nan)
    p["liczba_obs"] = p.liczba_obs.replace(-1, pd.NA).astype("Int64")
    p["nr_cyklu"] = pd.array([pd.NA] * len(p), dtype="Int64")
    p["okres"] = ""
    kol = ["data", "rok", "miesiac", "data_ulamkowa", "sn", "odch_std", "liczba_obs", "status", "brak_sn", "tymczasowa", "nr_cyklu", "okres"]
    p[kol].to_csv(PLIK_PRZETW, sep=";", index=False, encoding="utf-8-sig", lineterminator="\r\n")
    return p


def main():
    df = wczytaj()
    df["data"] = [ym(r, m) for r, m in zip(df.rok, df.miesiac)]
    wyn, x = kontrola(df)
    pobranie = czytaj_json(PLIK_POBRANIE)
    zw = zapisz_z_naglowkami()
    assert zw == len(df)
    zapisz_legende()
    zapisz_xlsx(df, pobranie)
    p = zapisz_przetworzone(df)

    wazne = df[df.sn != -1]
    zapisz_json(WYNIKI / "kontrola_danych.json", dict(
        sprawdzenia=wyn, wszystkie_ok=all(w["wynik"] == "OK" for w in wyn),
        liczba_wierszy=len(df), pierwszy_miesiac=df.data.iloc[0], ostatni_miesiac=df.data.iloc[-1],
        liczba_waznych_sn=len(wazne), pierwszy_wazny=wazne.data.iloc[0], ostatni_wazny=wazne.data.iloc[-1],
        braki_sn=int(x["b_sn"].sum()), braki_odch=int(x["b_od"].sum()), braki_obs=int(x["b_ob"].sum()),
        zera_sn=x["zera"].data.tolist(), liczba_zer=len(x["zera"]),
        tymczasowe=dict(liczba=len(x["tym"]), od=x["tym"].data.iloc[0], do=x["tym"].data.iloc[-1],
                        z_wartoscia_sn=int((x["tym"].sn != -1).sum()),
                        ostatnia_wazna_tymczasowa=x["tym"].loc[x["tym"].sn != -1, "data"].iloc[-1] if (x["tym"].sn != -1).any() else None),
        miesiace_zero_obs=dict(liczba=len(x["zero_obs"]), z_wartoscia_sn=int((x["zero_obs"].sn != -1).sum()),
                               pierwszy=x["zero_obs"].data.iloc[0], ostatni=x["zero_obs"].data.iloc[-1],
                               lista=x["zero_obs"].data.tolist()),
        maks_roznica_daty=x["maks_r"],
        odch_pierwszy="1818-07", odch_ostatni_brak_poczatkowy="1818-06", obs_ostatni_brak_poczatkowy="1817-12"))

    # podgląd skrajnych wierszy do tabeli w sprawozdaniu (wartości 1:1)
    print(f"Wierszy: {len(df)}, ważnych SN: {len(wazne)}, {wazne.data.iloc[0]} – {wazne.data.iloc[-1]}, przetworzone: {len(p)}")
    for w in wyn:
        print(f"[{w['wynik']:5}] {w['sprawdzenie']}: {w['faktyczne']}")


if __name__ == "__main__":
    main()
