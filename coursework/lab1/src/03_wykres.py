"""Faza 3: wykres przebiegu całego szeregu (tytuł, opisy osi, legenda) – sprawozdanie/rysunki/szereg.png."""
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from wspolne import RYS, TOL, czytaj_przetworzone, styl_rysunkow, zapisz_rys

plt = styl_rysunkow()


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


def rysunek_obserwacji(df):
    """Liczba obserwacji użytych do wartości miesięcznej (oś logarytmiczna) – opis jakości danych, nie statystyka."""
    d = df[df.liczba_obs.notna() & (df.liczba_obs > 0)]
    fig, ax = plt.subplots(figsize=(7.4, 2.6))
    ax.plot(d.data_ulamkowa, d.liczba_obs.astype(float), color=TOL[0], lw=0.7, label="liczba obserwacji w miesiącu")
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}")
    ax.set_title("Liczba obserwacji użytych do wartości z danego miesiąca")
    ax.set_xlabel("Rok")
    ax.set_ylabel("Liczba obserwacji (skala log.)")
    ax.set_xlim(1745, 2030)
    ax.legend(handles=[
        Line2D([], [], color=TOL[0], lw=0.7, label=f"liczba obserwacji ({d.data.iloc[0]} – {d.data.iloc[-1]})"),
        Line2D([], [], lw=0, label=f"do {df.data[df.liczba_obs.isna()].iloc[-1]} brak danych (−1)")],
        fontsize=7.5, loc="upper left", frameon=False)
    zapisz_rys(fig, RYS / "obserwacje.png")


def main():
    df = czytaj_przetworzone()
    rysunek_obserwacji(df)
    print(f"Zapisano {RYS / 'obserwacje.png'}")
    d = df[df.sn.notna()]
    mx = float(d.sn.max())
    stat = {"max": mx, "max_daty": d.data[d.sn == mx].tolist()}  # tylko do podpisu maksimum na wykresie
    rysunek_szeregu(df, stat)
    print(f"Zapisano {RYS / 'szereg.png'} (maksimum {mx} w {stat['max_daty'][0]})")


if __name__ == "__main__":
    main()
