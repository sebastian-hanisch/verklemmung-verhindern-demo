"""Rechnet das Preisraster, den zu kurzen Ring und die Gegenkontrolle im Zeitlauf vor und schreibt `precomputed_sweep.json`.

Aufruf: python -X utf8 generate_precomputed.py [--prozesse 3]

Alle Zellen laufen über dieselben 100 Zufalls-Seeds (`vkv_constants.MESS_SEEDS`). Je Zelle steht der erste Lauf vollständig dabei, damit
ein Test ihn nachrechnen kann."""

import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import vkv_constants as C
import vkv_evaluation as E

ZIEL = Path(__file__).resolve().parent / "precomputed_sweep.json"


def schluessel(zellenlaenge, s, n) -> str:
    return f"z{zellenlaenge}|s{s}|n{n}"


def gruppen():
    """(Zellenlänge, Plätze, Flotte, Fassungen): das Preisraster auf 20-m-Zellen und der zu kurze Ring auf 40-m-Zellen."""
    aus = [(C.DEFAULT_ZELLE, s, n, C.VARIANTEN) for s in C.PLATZZAHLEN for n in C.FLOTTEN]
    aus += [(40, 2, n, ("fenster",)) for n in C.RING_KURZ_N]
    return aus


def _gruppe(aufgabe):
    zelle, s, n, varianten = aufgabe
    return schluessel(zelle, s, n), E.raster_gruppe(n, s, zelle, varianten)


def _preset(name):
    return name, E.preset_zaehlung(name)


def rechne(prozesse=3):
    aufgaben = gruppen()
    with ProcessPoolExecutor(max_workers=prozesse) as pool:
        ring = dict(pool.map(_gruppe, aufgaben))
        presets = dict(pool.map(_preset, list(C.PRESETS)))
    laeufe = sum(len(zellen) for zellen in ring.values()) * len(C.MESS_SEEDS)
    return {"meta": {"seeds": [C.MESS_SEEDS[0], C.MESS_SEEDS[-1]], "laeufe_je_zelle": len(C.MESS_SEEDS),
                     "zellen": sum(len(z) for z in ring.values()), "laeufe": laeufe,
                     "vergleichslaeufe": len(aufgaben) * len(C.MESS_SEEDS)},
            "presets_erfuellt": presets, "ring": dict(sorted(ring.items()))}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--prozesse", type=int, default=3)
    args = p.parse_args()
    t = time.perf_counter()
    daten = rechne(args.prozesse)
    ZIEL.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(f"{daten['meta']['zellen']} Zellen, {daten['meta']['laeufe']} Läufe (dazu {daten['meta']['vergleichslaeufe']} "
          f"Vergleichsläufe ohne Kapazitätsgrenze) in {time.perf_counter() - t:.0f} s; {ZIEL.stat().st_size} Byte")
