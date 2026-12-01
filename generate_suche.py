"""Vollständige Suche über ein Raster kleiner Ringe mit weniger Fahrzeugen als Zellen; schreibt `precomputed_suche.json`.

Aufruf: python -X utf8 generate_suche.py [--prozesse 3]

Ab den Startzuständen der Demo werden alle erreichbaren Zustände besucht. Je Fall wird gezählt: Zustände ohne möglichen Schritt bei
offenen Containern und Zustände, von denen aus kein Weg mehr zum Ende führt. Ein Fall mit mehr als `GRENZE` Zuständen wird abgebrochen
und zählt **nicht** (weder dafür noch dagegen). Zwei Lesarten, wann die Entscheidung an einer Station fällt (siehe `vkv_zustand.py`):
„aufschiebbar“ (eigener Schritt) für alle Regeln und Gegenkontrollen, „beim Einfahren“ für die Regeln und das Vorbeifahren ohne
Fenster."""

import argparse
import itertools
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import vkv_zustand as Z

ZIEL = Path(__file__).resolve().parent / "precomputed_suche.json"
GRENZE = 120_000
LAGEN = (
    (4, (0,), (2,)), (5, (0,), (2,)), (6, (0,), (3,)),
    (4, (0, 1), (2,)), (5, (0, 1), (3,)), (6, (0, 2), (4,)),
    (4, (0, 1), (2, 3)), (5, (0, 1), (2, 3)), (6, (0, 1), (3, 4)),
    (5, (0,), (2, 3)), (7, (0, 2), (4, 5)),
)
PLAETZE, CONTAINER = (1, 2, 3), (2, 3, 4)
N_BIS = 5                                                       # und immer N < Z
REGELN = ("fenster", "nie_warten", "zulassung", "flaeche", "reservierung", "aufloesen")
GEGENKONTROLLEN = ("gk_warten", "gk_vorbei", "gk_l_plus_1", "gk_beliebige_folge")
FRUEH = REGELN + ("gk_vorbei",)                                  # in der zweiten Lesart gerechnet
LESARTEN = ("aufschiebbar", "beim_einfahren")


def baue(variante, lage, s, je, n, lesart="aufschiebbar"):
    zellen, bruecken, bloecke = lage
    kw = {"entscheidung_beim_einfahren": lesart == "beim_einfahren"}
    if variante == "gk_warten":
        return Z.fall("warten", zellen, bruecken, bloecke, s, je, n, **kw)
    if variante == "gk_vorbei":
        return Z.fall("vorbei", zellen, bruecken, bloecke, s, je, n, **kw)
    if variante == "gk_l_plus_1":
        return Z.fall("zulassung", zellen, bruecken, bloecke, s, je, n, grenze=s + 1, **kw)
    if variante == "gk_beliebige_folge":
        return Z.fall("fenster", zellen, bruecken, bloecke, s, je, n, beliebige_folge=True, **kw)
    return Z.fall(variante, zellen, bruecken, bloecke, s, je, n, **kw)


def faelle():
    """(Lesart, Variante, Lage-Nummer, Plätze, Container, Fahrzeuge)."""
    aus = []
    for lesart in LESARTEN:
        varianten = REGELN + GEGENKONTROLLEN if lesart == "aufschiebbar" else FRUEH
        for (nr, lage), s, je, variante in itertools.product(enumerate(LAGEN), PLAETZE, CONTAINER, varianten):
            for n in range(1, min(lage[0], N_BIS + 1)):
                aus.append((lesart, variante, nr, s, je, n))
    return aus


def rechne_fall(fall):
    lesart, variante, nr, s, je, n = fall
    r = Z.pruefe_fall(baue(variante, LAGEN[nr], s, je, n, lesart), GRENZE)
    if not r["vollstaendig"]:
        return list(fall) + [None, None, None]
    return list(fall) + [r["zustaende"], r["ohne_schritt"], r["kaefig"]]


def zusammenfassung(zeilen):
    """Je Lesart und Variante: Fälle, vollständig, abgebrochen, mit Zustand ohne Schritt, mit Käfig, nur Käfig."""
    aus = {}
    for lesart, variante, _, _, _, _, zustaende, ohne, kaefig in zeilen:
        z = aus.setdefault(lesart, {}).setdefault(
            variante, {"faelle": 0, "vollstaendig": 0, "abgebrochen": 0, "mit_ohne_schritt": 0, "mit_kaefig": 0, "nur_kaefig": 0})
        z["faelle"] += 1
        if zustaende is None:
            z["abgebrochen"] += 1
            continue
        z["vollstaendig"] += 1
        z["mit_ohne_schritt"] += ohne > 0
        z["mit_kaefig"] += kaefig > 0
        z["nur_kaefig"] += kaefig > 0 and ohne == 0
    return aus


def rechne(prozesse=3):
    aufgaben = faelle()
    reihenfolge = sorted(range(len(aufgaben)), key=lambda i: (aufgaben[i][5], aufgaben[i][4]))   # kleine zuerst
    with ProcessPoolExecutor(max_workers=prozesse) as pool:
        ergebnisse = dict(zip(reihenfolge, pool.map(rechne_fall, [aufgaben[i] for i in reihenfolge], chunksize=1)))
    zeilen = [ergebnisse[i] for i in range(len(aufgaben))]
    return {"meta": {"grenze": GRENZE, "faelle": len(zeilen), "vollstaendig": sum(z[6] is not None for z in zeilen),
                     "spalten": ["lesart", "variante", "lage", "plaetze", "container", "fahrzeuge", "zustaende", "ohne_schritt",
                                 "kaefig"]},
            "summe": zusammenfassung(zeilen), "faelle": zeilen}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--prozesse", type=int, default=3)
    args = p.parse_args()
    t = time.perf_counter()
    daten = rechne(args.prozesse)
    ZIEL.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    for lesart, je in daten["summe"].items():
        print(lesart)
        for variante, z in je.items():
            print(f"  {variante:20s}", " ".join(f"{k}={v}" for k, v in z.items()))
    print(f"{daten['meta']['faelle']} Fälle, {daten['meta']['vollstaendig']} vollständig; {time.perf_counter() - t:.0f} s; "
          f"{ZIEL.stat().st_size} Byte")
