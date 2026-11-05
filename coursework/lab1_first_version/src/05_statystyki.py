"""Faza 4b: miary opisowe dla całego szeregu i pięciu okresów (bez testów istotności – autokorelacja, DECYZJE.md)."""
import pandas as pd

from wspolne import OKRESY, WYNIKI, czytaj_przetworzone, statystyki, zapisz_json


def main():
    df = czytaj_przetworzone()
    c = pd.read_csv(WYNIKI / "cykle.csv", sep=";", encoding="utf-8-sig")
    w = []
    for nazwa, a, b in [("Cały szereg", 1, 25)] + OKRESY:
        d = df if nazwa == "Cały szereg" else df[df.okres == nazwa]
        s = statystyki(d)
        cc = c[c.nr.between(a, b)]
        s.update(zakres=nazwa, liczba_cykli=len(cc), srednia_amplituda=float(cc.sn_max.mean()),
                 srednia_dlugosc_cyklu=float(cc.dlugosc_lata.mean()), liczba_cykli_zakonczonych=int(cc.zakonczony.sum()))
        w.append(s)
    zapisz_json(WYNIKI / "statystyki_okresy.json", w)
    t = pd.DataFrame([{k: (", ".join(v) if isinstance(v, list) else v) for k, v in s.items()} for s in w])
    t = t[["zakres"] + [k for k in t.columns if k != "zakres"]]
    t.to_csv(WYNIKI / "statystyki_okresy.csv", sep=";", index=False, encoding="utf-8-sig", lineterminator="\r\n")
    print(t[["zakres", "n", "srednia", "mediana", "dominanta", "odch_std", "q1", "q3", "iqr", "max", "skosnosc", "kurtoza",
             "odstajace", "udzial_niski_proc", "udzial_wysoki_proc", "srednia_amplituda",
             "srednia_dlugosc_cyklu"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
