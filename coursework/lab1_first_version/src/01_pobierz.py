"""Faza 1: pobranie pliku CSV i TXT z WDC-SILSO oraz tabeli minimów i maksimów cykli.

Pliki surowe są zapisywane bajt w bajt. Ponowne uruchomienie NIE nadpisuje już pobranych danych
(SILSO aktualizuje serię co miesiąc, a wyniki muszą odpowiadać jednemu pobraniu); wymuszenie: --od-nowa.
"""
import hashlib
import re
import sys
from datetime import datetime, timezone

import requests

from wspolne import (PLIK_CSV, PLIK_CYKLE_HTML, PLIK_POBRANIE, PLIK_TXT, URL_CSV, URL_CYKLE, URL_TXT, czytaj_json,
                     zapisz_json)

NAGLOWKI_HTTP = {"User-Agent": "Mozilla/5.0 (compatible; WAD-lab1-student-project/1.0; python-requests)"}


def pobierz(url):
    r = requests.get(url, headers=NAGLOWKI_HTTP, timeout=60)
    if r.status_code != 200:
        sys.exit(f"STOP: {url} zwrócił status {r.status_code}")
    return r


def opis(url, r, sciezka):
    tresc = r.content
    return dict(url=url, url_koncowy=r.url, plik=sciezka.name, data_czas_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                sha256=hashlib.sha256(tresc).hexdigest(), rozmiar_B=len(tresc),
                liczba_wierszy=len(tresc.decode("utf-8", "replace").splitlines()),
                content_type=r.headers.get("Content-Type"), last_modified=r.headers.get("Last-Modified"))


def main():
    if PLIK_CSV.exists() and PLIK_TXT.exists() and PLIK_POBRANIE.exists() and "--od-nowa" not in sys.argv:
        p = czytaj_json(PLIK_POBRANIE)
        for k in ("csv", "txt"):
            s = (PLIK_CSV if k == "csv" else PLIK_TXT).read_bytes()
            assert hashlib.sha256(s).hexdigest() == p[k]["sha256"], f"Plik {k} różni się od zapisanego w pobranie.json"
        print(f"Pliki surowe już są (pobrane {p['csv']['data_czas_utc']}); sumy SHA-256 zgodne. Pomijam pobieranie.")
        return

    r = pobierz(URL_CSV)
    ct = r.headers.get("Content-Type", "")
    pierwsza = r.content[:200].decode("utf-8", "replace").splitlines()[0]
    if "csv" not in ct.lower() or not re.match(r"^\d{4};\d{2};", pierwsza):
        sys.exit(f"STOP: odpowiedź nie jest plikiem CSV (Content-Type={ct!r}, pierwszy wiersz={pierwsza!r})")
    PLIK_CSV.write_bytes(r.content)
    wynik = {"csv": opis(URL_CSV, r, PLIK_CSV)}

    r = pobierz(URL_TXT)
    PLIK_TXT.write_bytes(r.content)
    wynik["txt"] = opis(URL_TXT, r, PLIK_TXT)

    try:
        r = pobierz(URL_CYKLE)
        PLIK_CYKLE_HTML.write_bytes(r.content)
        wynik["cyclesminmax"] = opis(URL_CYKLE, r, PLIK_CYKLE_HTML)
    except (requests.RequestException, SystemExit) as e:
        print(f"Uwaga: nie pobrano tabeli cykli: {e}")
        wynik["cyclesminmax"] = None

    zapisz_json(PLIK_POBRANIE, wynik)
    for k, v in wynik.items():
        if v:
            print(f"{k}: {v['rozmiar_B']} B, {v['liczba_wierszy']} wierszy, {v['content_type']}, "
                  f"Last-Modified {v['last_modified']}, SHA-256 {v['sha256'][:16]}…")


if __name__ == "__main__":
    main()
