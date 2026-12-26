**English** | [Polski](README.pl.md)

![A drawn Sun carries as many spots as the sunspot number says, beside it the curve from 1749 to 2026 runs under a pen](docs/assets/banner.webp)

[![CI](https://github.com/hapole0n/sunspots/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/sunspots/actions/workflows/ci.yml)
[![Code: MIT](https://img.shields.io/badge/code-MIT-000080)](LICENSE)
[![Data: CC BY-NC 4.0](https://img.shields.io/badge/data-CC%20BY--NC%204.0-f2b233)](src/sunspots/data/NOTICE.md)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-008080)](pyproject.toml)

# Sunspots since 1749

The monthly sunspot number of the SILSO centre in Brussels goes back to 1749, and it rises and falls about every eleven years.
This repository finds the 25 cycles in the series, asks which periods in it are real, and forecasts the next five years.

Tested on 269 starting months from 1954 to 2021, the forecast is off by **24.6 on average**. Repeating the mean cycle is off by
33.2, repeating the last cycle by 42.9. The advantage is large in the first two years and cannot be shown beyond 31 months.

*The Sun in the film is a drawing. It has as many groups and spots as the number of that month requires, ten for a group and one
for a spot, and below 11 none. Their places are random, only the latitude follows the usual pattern of a cycle.*

![Three drawn Suns at the same distance from the minimum: cycle 6, the weakest, cycle 19, the strongest, and cycle 25](docs/assets/three_suns.webp)

## Five years ahead

![Forecasts from 1954 on, one after another, with the 80% band and the values that came later](docs/assets/rolling.webp)

*Red is the forecast made with the data up to the black line, grey is what came. The misses are in the film too.*

I compared six methods with four simple rules. For every third month the method gets the series up to that month and forecasts
the next 60 months. The method was chosen on starting months from 1850 to 1949 (cycles 9 to 18). The test uses cycles 19 to 25.

| Method | Before 1954, 397 starts | Test, 269 starts | 1 year | 2 years | 3 years | 5 years |
|---|---|---|---|---|---|---|
| Nothing changes | 57.0 | 69.2 | 33.3 | 61.9 | 86.3 | 109.1 |
| Mean of all months so far | 48.4 | 58.9 | 60.3 | 60.3 | 59.2 | 54.6 |
| Last cycle again | 31.3 | 42.9 | 41.3 | 43.2 | 45.1 | 43.4 |
| Mean cycle | 30.9 | 33.2 | 32.8 | 34.5 | 34.4 | 31.8 |
| Mean cycle, corrected (McNish-Lincoln, 1949) | 25.4 | 24.8 | 16.7 | 25.5 | 30.3 | 32.0 |
| Autoregression, 2 years of memory | 28.0 | 30.6 | 19.2 | 31.3 | 38.7 | 40.2 |
| Autoregression, 5 years | 26.1 | 27.3 | 19.2 | 31.3 | 34.7 | 30.2 |
| **Autoregression, 11 years (chosen)** | **24.4** | **24.6** | 18.1 | 27.3 | 29.9 | 29.4 |
| State space, one wave | 27.6 | 33.7 | 19.3 | 32.3 | 43.0 | 45.0 |
| State space, two waves | 27.8 | 35.6 | 20.2 | 35.7 | 47.2 | 43.3 |

*Mean absolute error of the smoothed sunspot number. The mean of the true values in the test is 90.9. The last four columns belong
to the test.*

![Errors by months ahead, and the difference to the mean cycle in each cycle](docs/assets/errors.png)

- The chosen method beats the mean cycle by 8.6, with a 95% interval from 2.6 to 13.5. It is better in six of the seven cycles
  and worse in cycle 20.
- Two years ahead it is still better, by 7.3 (interval 1.4 to 13.6). From month 32 on the interval contains zero.
- A recipe from 1949 does equally well: 24.8. I would not claim that mine is better.
- The two state space models were ahead of the mean cycle by about 3 before 1954. In the test they are behind it.
- The 80% band comes from the errors before 1954. In the test it contained the truth in 79.1% of the cases.

### The next five years

![Forecast from April 2026 to April 2031 with its band](docs/assets/next_years.png)

The last smoothed value is 88.6, April 2026. The forecast for April 2027 is 50 (80% band 25 to 79), for April 2028 it is 22 (0 to
65). For April 2031 the band goes from 0 to 87, so it says little about the next maximum and nothing about its date.

## What a forecast may know

Two things make such forecasts look better than they are.

1. **The series is smoothed over 13 months.** The value of April 2026 needs the counts up to October 2026. So the last known value
   is always half a year old, and "12 months ahead" means about six months from today.
2. **A minimum is visible only afterwards.** My search calls it a minimum when the curve has risen far enough, which takes 3 to 23
   months. A maximum takes 8 to 37. Every forecast gets only the minima that were certain in its starting month. If the mean cycle
   is told about each minimum in the month it happens, its error falls from 33.2 to 31.0, and that would be cheating.

A test changes the future of the series and checks that no forecast moves. Another one cuts the series at 31 places and checks
that the search finds exactly what it had found by then.

## Which periods are real

![The periodogram while the series grows from 31 to 277 years, the peak near 11 years becomes sharp](docs/assets/spectrum.webp)

Slow random changes alone, called red noise, also draw waves. I simulated 4000 such series with the memory of the real one and
compared the highest peaks. To stand out, a peak has to be 8.6 times above the expected noise.

| Period | Times the noise | Chance in red noise |
|---|---|---|
| 10.97 years | 32.6 | below 0.001 |
| 10.03 years | 17.5 | below 0.001 |
| 11.72 years | 9.8 | 0.016 |
| 100.7 years | 1.3 | nothing to see |

The three peaks around 11 years belong to one cycle whose length varies: 24 complete cycles lasted 9.0 to 13.6 years, 11.03 on
average with a standard error of 0.24. The wave of about 100 years looks strong in a plain periodogram, with 30% of the power of
the highest peak. This test does not support it. With less than three such waves in the data it cannot rule it out either.

![All cycles on one dial, one turn is 11.03 years, the distance from the middle is the sunspot number](docs/assets/clock.webp)

## Which cycles become strong

![Height of the cycles against the time of rise and against the length of the cycle before](docs/assets/rise.png)

Strong cycles rise quickly, which is known as the Waldmeier effect: r = -0.74 for 25 cycles, 95% interval -0.87 to -0.56. After a
long cycle a weaker one tends to follow: r = -0.69, interval -0.86 to -0.42. I looked at five such pairs. The other three are a low
minimum before a low maximum (r = 0.55), and two that cannot be told from chance: length and own height, height and next height.

## What went wrong and what I changed

| What was wrong | How it showed | What I did |
|---|---|---|
| In November I listed the peaks of the periodogram without a test, a wave of 97.5 years was the second highest. | it is 1.3 times the red noise, 8.6 is needed | simulated red noise, one p value for the whole range |
| The limits in my first autocorrelation plot (0.034) are made for independent months. | the values are 13-month means, neighbours share 12 of 13 months | the test uses one value a year |
| My first search placed the minimum of 1810 in December, SILSO has July. | ten months in a row have no spots at all | the middle of equal months counts |
| The coursework needs a saved web page for the table of cycles. | a clone could not run it | the table is a small file, the package checks the series by its checksum |

After that all 25 maxima and 22 of 25 minima agree with the table of SILSO to the month. In the other three several months share
the lowest value, and SILSO takes another one of them, at most three months away. SILSO made its table from the same series, so
this checks my program and discovers nothing about the Sun.

## How to run it

```bash
git clone https://github.com/hapole0n/sunspots.git
cd sunspots
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
sunspots reproduce                                     # the table of the test, about a minute
sunspots forecast                                      # from the last month of the file
sunspots cycles && sunspots spectrum
python -m pytest
```

`sunspots --file new.csv forecast` takes a newer file of SILSO ([smoothed monthly numbers](https://www.sidc.be/SILSO/datafiles)).
`sunspots experiments` measures everything again and writes [`results.json`](results.json). `python tools/make_assets.py` draws the
pictures (needs `.[pictures]`). A short tour with output is in [`notebooks/tour.ipynb`](notebooks/tour.ipynb). The films in full
size are in the [release](https://github.com/hapole0n/sunspots/releases/tag/v1.0.0).

## Structure

| Folder | Content |
|---|---|
| `src/sunspots/` | data with checksum, search for cycles, spectrum, forecasts, evaluation, command line |
| `tests/` | dates of known cycles, no look ahead, filters against their definitions, numbers of this page |
| `tools/` | pictures and films, the drawn Sun is in `sun.py` |
| `coursework/` | scripts, tables and figures of November (Polish) |

## Limitations

- Only the smoothed series is here. The forecasts would start half a year later with the unsmoothed monthly numbers.
- Seven cycles in the test are few. The intervals are drawn over whole cycles and are rough.
- The data end in the file of 5 November 2026. The last four values were still provisional.
- Before 1818 SILSO gives no number of observations, and the early values are less certain. All years count equally here.
- Only the series itself is used. The magnetic field at the poles of the Sun, which others use for the next cycle, is not.

Ideas for later: unsmoothed monthly numbers, a mean of the two best methods chosen before the test, the counts of both hemispheres.

## About

Multivariate Data Analysis (Wielowymiarowa analiza danych), master's degree, Lublin University of Technology, autumn 2026. The
files in `coursework/` were put into git in December 2026, each commit carries the date of its file. Everything else carries the
day on which it was written. The handed-in report itself is not here.

Data: WDC-SILSO, Royal Observatory of Belgium, Brussels, [doi.org/10.24414/qnza-ac80](https://doi.org/10.24414/qnza-ac80),
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The data, and the tables and pictures made from them, are not for
commercial use. The code has the [MIT licence](LICENSE).

Contact: mail@kropyva.com
