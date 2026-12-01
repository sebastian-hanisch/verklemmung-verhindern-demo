"""Endet unter Fensterregel, nie warten, L = s, Bereitstellfläche und Reservierung jeder Zeitlauf mit weniger Fahrzeugen als Zellen?
Schreibt `precomputed_h7.json`.

Aufruf: python -X utf8 generate_h7.py [--prozesse 3]

Raster: 1 bis 4 Plätze, je Zelle die 100 festen Zufalls-Seeds; 20-m-Zellen (34 Zellen) mit 1 bis 24 Fahrzeugen und 40-m-Zellen
(18 Zellen) mit 1 bis 17 Fahrzeugen. Eine Zusage ist das nicht: Die Zusage spricht über das zeitlose Modell und sagt nicht, dass ein
Lauf endet."""

import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ring_kern as K
import vkv_constants as C
import vkv_evaluation as E

ZIEL = Path(__file__).resolve().parent / "precomputed_h7.json"
VARIANTEN = ("fenster", "nie_warten", "zulassung", "flaeche", "reservierung")
RINGE = ((20, 24), (40, 17))                                  # (Zellenlänge, größte Flotte)


def aufgaben():
    return [(variante, zelle, s, n) for zelle, n_max in RINGE for variante in VARIANTEN for s in C.PLATZZAHLEN
            for n in range(1, n_max + 1)]


def zaehle(aufgabe, seeds=C.MESS_SEEDS):
    """Ausgänge der Läufe einer Zelle: [fertig, stillstand, kreisfahrt, abbruch]."""
    variante, zelle, s, n = aufgabe
    regel, tau = C.VARIANTE[variante]
    aus = {K.FERTIG: 0, K.STILLSTAND: 0, K.KREISFAHRT: 0, K.ABBRUCH: 0}
    for seed in seeds:
        _, e, _ = E.rechne(E.Settings(regel=regel, n=n, s=s, tau=tau, zelle=zelle, seed=seed))
        aus[e.ausgang] += 1
    return [aus[K.FERTIG], aus[K.STILLSTAND], aus[K.KREISFAHRT], aus[K.ABBRUCH]]


def _zeile(aufgabe):
    return list(aufgabe) + zaehle(aufgabe)


def summe(zeilen):
    """Je Fassung: Läufe, fertig, Stillstand, Kreisfahrt, Abbruch."""
    aus = {}
    for variante, _, _, _, *werte in zeilen:
        z = aus.setdefault(variante, [0, 0, 0, 0, 0])
        z[0] += sum(werte)
        for i, w in enumerate(werte):
            z[i + 1] += w
    return {v: dict(zip(("laeufe", "fertig", "stillstand", "kreisfahrt", "abbruch"), z)) for v, z in aus.items()}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--prozesse", type=int, default=3)
    args = p.parse_args()
    t = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.prozesse) as pool:
        zeilen = list(pool.map(_zeile, aufgaben(), chunksize=2))
    daten = {"meta": {"seeds": [C.MESS_SEEDS[0], C.MESS_SEEDS[-1]], "zellen": len(zeilen), "laeufe": 100 * len(zeilen),
                      "spalten": ["variante", "zellenlaenge", "plaetze", "fahrzeuge", "fertig", "stillstand", "kreisfahrt", "abbruch"]},
             "summe": summe(zeilen), "zellen": zeilen}
    ZIEL.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    for v, z in daten["summe"].items():
        print(f"{v:14s}", " ".join(f"{k}={w}" for k, w in z.items()))
    print(f"{daten['meta']['laeufe']} Läufe in {time.perf_counter() - t:.0f} s")
