"""Aufträge ziehen: SplitMix64 blockweise mit numpy, je Zweck und Brücke ein eigener Strom, die k-te Zahl gehört zum Container k.

`vkv_rng.py` ist die unveränderte skalare Vorlage (`exact_log` und `exact_cos` mit `decimal`). Hier stehen dieselben Zahlen
vektorisiert: SplitMix64 mit `numpy.uint64` (bitgleich) sowie Logarithmus, Exponentialfunktion und Kosinus nach den Verfahren der
Bibliothek fdlibm. Sie benutzen nur Grundrechenarten, `frexp` und `ldexp`; diese sind nach IEEE 754 auf jeder Plattform gleich
gerundet. `numpy.log`, `numpy.exp` und `math.cos` werden hier nicht benutzt. Abweichung von der Vorlage: tests/test_zufall.py.

Ein Zufalls-Seed gibt bei jeder Flotte, Regel, Zellenlänge und Platzzahl dieselben Aufträge.
"""

from functools import lru_cache

import numpy as np

from ring_kern import STELLPLAETZE, TICKS_JE_S, Auftraege
from vkv_rng import SplitMix64, exact_log

# Zwecke: je Zweck (und Brücke bzw. Station) ein eigener Strom. Eine neue Verwendung bekommt eine neue Nummer.
SCHIFF, ALLEIN, STELLPLATZ, BLOCK, KETTE_DAUER, KETTE_WIEDERHOLUNG = 1, 2, 3, 4, 5, 6
JE_ZWECK = 32                      # höchstens so viele Brücken bzw. Stationen je Zweck

SCHIFF_MITTEL_S, ALLEIN_MITTEL_S, CV = 80.0, 60.0, 0.25
LOG_VAR = exact_log(1.0 + CV * CV)          # 1,0625 ist als Gleitkommazahl exakt
LOG_STREUUNG = float(np.sqrt(LOG_VAR))

_GAMMA = np.uint64(0x9E3779B97F4A7C15)
_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)


def strom_zustand(seed: int, zweck: int, stelle: int = 0) -> int:
    """Startzustand des Stroms (Zufalls-Seed, Zweck, Brücke): einmal durchmischt, damit sich benachbarte Seeds nicht überlappen."""
    if not 0 <= stelle < JE_ZWECK:
        raise ValueError(f"Stelle außerhalb von 0..{JE_ZWECK - 1}")
    return SplitMix64(int(seed) * 256 + zweck * JE_ZWECK + stelle).next_u64()


def gleichverteilt(zustand: int, n: int) -> np.ndarray:
    """Die ersten n Zahlen in [0, 1) des Stroms mit diesem Startzustand: bitgleich zu n Aufrufen von `SplitMix64(zustand).random()`."""
    with np.errstate(over="ignore"):
        z = np.uint64(zustand) + _GAMMA * np.arange(1, n + 1, dtype=np.uint64)
        z = (z ^ (z >> np.uint64(30))) * _M1
        z = (z ^ (z >> np.uint64(27))) * _M2
        z = z ^ (z >> np.uint64(31))
    return (z >> np.uint64(11)).astype(np.float64) / float(1 << 53)


# ---------------------------------------------------------------------- Funktionen aus Grundrechenarten (Verfahren nach fdlibm)

_LN2_HI = 6.93147180369123816490e-01
_LN2_LO = 1.90821492927058770002e-10
_LG = (6.666666666666735130e-01, 3.999999999940941908e-01, 2.857142874366239149e-01, 2.222219843214978396e-01,
       1.818357216161805012e-01, 1.531383769920937332e-01, 1.479819860511658591e-01)
_WURZEL_HALB = 0.7071067811865476


def vln(x: np.ndarray) -> np.ndarray:
    """Natürlicher Logarithmus für x > 0."""
    m, e = np.frexp(np.asarray(x, dtype=np.float64))
    klein = m < _WURZEL_HALB
    m = np.where(klein, 2.0 * m, m)
    k = (e - klein).astype(np.float64)
    f = m - 1.0
    s = f / (2.0 + f)
    z = s * s
    w = z * z
    t1 = w * (_LG[1] + w * (_LG[3] + w * _LG[5]))
    t2 = z * (_LG[0] + w * (_LG[2] + w * (_LG[4] + w * _LG[6])))
    r = t2 + t1
    hfsq = 0.5 * f * f
    return k * _LN2_HI - ((hfsq - (s * (hfsq + r) + k * _LN2_LO)) - f)


_INV_LN2 = 1.44269504088896338700e+00
_P = (1.66666666666666019037e-01, -2.77777777770154933936e-03, 6.61375632143793436117e-05, -1.65339022054652515390e-06,
      4.13813679705723846039e-08)


def vexp(x: np.ndarray) -> np.ndarray:
    """Exponentialfunktion für |x| < 700."""
    x = np.asarray(x, dtype=np.float64)
    k = np.floor(_INV_LN2 * x + 0.5)
    hi = x - k * _LN2_HI
    lo = k * _LN2_LO
    r = hi - lo
    t = r * r
    c = r - t * (_P[0] + t * (_P[1] + t * (_P[2] + t * (_P[3] + t * _P[4]))))
    y = 1.0 - ((lo - (r * c) / (2.0 - c)) - hi)
    return np.ldexp(y, k.astype(np.int32))


_PIO2_1 = 1.57079632673412561417e+00
_PIO2_2 = 6.07710050630396597660e-11
_PIO2_2T = 2.02226624879595063154e-21
_INV_PIO2 = 6.36619772367581382433e-01
_C = (4.16666666666666019037e-02, -1.38888888888741095749e-03, 2.48015872894767294178e-05, -2.75573143513906633035e-07,
      2.08757232129817482790e-09, -1.13596475577881948265e-11)
_S = (-1.66666666666666324348e-01, 8.33333333332248946124e-03, -1.98412698298579493134e-04, 2.75573137070700676789e-06,
      -2.50507602534068634195e-08, 1.58969099521155010221e-10)


def vcos(x: np.ndarray) -> np.ndarray:
    """Kosinus für 0 <= x < 7 (Argument in Viertelkreise zerlegt, dann Polynome auf [-pi/4, pi/4])."""
    x = np.asarray(x, dtype=np.float64)
    n = np.floor(x * _INV_PIO2 + 0.5)
    t = x - n * _PIO2_1
    w = n * _PIO2_2
    r = t - w
    w = n * _PIO2_2T - ((t - r) - w)
    y0 = r - w
    y1 = (r - y0) - w

    z = y0 * y0
    rc = z * (_C[0] + z * (_C[1] + z * (_C[2] + z * (_C[3] + z * (_C[4] + z * _C[5])))))
    hz = 0.5 * z
    eins = 1.0 - hz
    kos = eins + (((1.0 - eins) - hz) + (z * rc - y0 * y1))
    v = z * y0
    rs = _S[1] + z * (_S[2] + z * (_S[3] + z * (_S[4] + z * _S[5])))
    sin = y0 - ((z * (0.5 * y1 - v * rs) - y1) - v * _S[0])

    q = n.astype(np.int64) % 4
    return np.where(q == 0, kos, np.where(q == 1, -sin, np.where(q == 2, -kos, sin)))


# ---------------------------------------------------------------------- Verteilungen


def standard_exponential(u: np.ndarray) -> np.ndarray:
    """Exponentialverteilt mit Mittel 1 (Inversionsverfahren)."""
    return -vln(1.0 - u)


def standard_lognormal(u1: np.ndarray, u2: np.ndarray) -> np.ndarray:
    """Lognormalverteilt mit Mittel 1 und Variationskoeffizient 0,25 (Box-Muller, dann Exponentialfunktion)."""
    normal = np.sqrt(-2.0 * vln(np.maximum(u1, 1e-12))) * vcos(2.0 * np.pi * u2)
    return vexp(LOG_STREUUNG * normal - 0.5 * LOG_VAR)


def ticks(sekunden: np.ndarray) -> np.ndarray:
    """Sekunden auf ganze Ticks (nächste, bei genau der Hälfte aufwärts), mindestens 1."""
    return np.maximum(np.floor(sekunden * TICKS_JE_S + 0.5).astype(np.int64), 1)


def _lognormal_ticks(seed, zweck, bruecke, n, mittel_s):
    u = gleichverteilt(strom_zustand(seed, zweck, bruecke), 2 * n)       # Container k bekommt die Zahlen 2k und 2k+1
    return tuple(int(x) for x in ticks(mittel_s * standard_lognormal(u[0::2], u[1::2])))


def blockplan(seed: int, q: int, je_bruecke: int, b: int) -> tuple:
    """Planblöcke: jeder Block gleich oft über alle Container (bis auf den Rest), die Zuordnung zufällig.

    Jeder Container bekommt aus dem Strom seiner Brücke eine Zahl; nach diesen Zahlen sortiert werden die Blöcke reihum verteilt."""
    schluessel = []
    for i in range(q):
        u = gleichverteilt(strom_zustand(seed, BLOCK, i), je_bruecke)
        schluessel += [(float(u[k]), i, k) for k in range(je_bruecke)]
    plan = [[0] * je_bruecke for _ in range(q)]
    for rang, (_, i, k) in enumerate(sorted(schluessel)):
        plan[i][k] = rang % b
    return tuple(tuple(zeile) for zeile in plan)


@lru_cache(maxsize=256)
def ziehe_auftraege(seed: int, q: int = 3, je_bruecke: int = 100, b: int = 4) -> Auftraege:
    """Alle Zufallsgrößen je Container: Schiffsseite, Blockkran allein, Stellplatz und Block."""
    schiff = tuple(_lognormal_ticks(seed, SCHIFF, i, je_bruecke, SCHIFF_MITTEL_S) for i in range(q))
    allein = tuple(_lognormal_ticks(seed, ALLEIN, i, je_bruecke, ALLEIN_MITTEL_S) for i in range(q))
    stellplatz = tuple(
        tuple(int(x) for x in np.floor(gleichverteilt(strom_zustand(seed, STELLPLATZ, i), je_bruecke) * STELLPLAETZE).astype(np.int64))
        for i in range(q))
    return Auftraege(schiff=schiff, allein=allein, stellplatz=stellplatz, block=blockplan(seed, q, je_bruecke, b))
