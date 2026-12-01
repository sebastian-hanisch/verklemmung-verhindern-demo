"""Gemeinsame Helfer und die Mini-Instanz, an der jede Regel von Hand nachgerechnet ist (DEMO-PLAYBOOK §1b).

MINI „falsche Reihenfolge“: 1 Brücke, 2 Blöcke, 2 Container, 2 Fahrzeuge, 20-m-Zellen (eine Zelle dauert 1 000 Ticks).
Ring: Brücke in Zelle 0, Block 1 in Zelle 8 (150 m), Block 2 in Zelle 12 (80 m), nach weiteren 150 m wieder Zelle 0; 20 Zellen.
Container 0 kommt von Block 1 (Kran allein 100 000 Ticks), Container 1 von Block 2 (3 000 Ticks); Stellplatz 0, also keine Kranfahrt.
Start: Fahrzeug 0 steht an Block 1 und bekommt Container 0, Fahrzeug 1 an Block 2 mit Container 1; beide sind dort sofort angekommen.
Kran 2 gibt Fahrzeug 1 bei 3 000 + 9 000 = 12 000 frei. Es fährt in Zelle 13 und ist 8 Zellen weiter, am Ende seiner Zellenzeit in
Zelle 0, bei 20 000 an der Brücke. Kran 1 gibt Fahrzeug 0 bei 109 000 frei; 12 Zellen bis Zelle 0 ergäben 121 000."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent / "referenz"))

import ring_kern as K  # noqa: E402


def auftraege(schiff, allein, block, stellplatz=None):
    """Aufträge aus Listen je Brücke (Zeiten in Ticks)."""
    stellplatz = stellplatz or [[0] * len(z) for z in schiff]

    def tupel(tab):
        return tuple(tuple(z) for z in tab)

    return K.Auftraege(schiff=tupel(schiff), allein=tupel(allein), stellplatz=tupel(stellplatz), block=tupel(block))


FALSCHE_FOLGE = auftraege(schiff=[[3000, 3000]], allein=[[100000, 3000]], block=[[0, 1]])


def konfig_folge(**kw):
    basis = dict(q=1, b=2, n=2, je_bruecke=2, s=1)
    basis.update(kw)
    return K.Konfig(**basis)


def eintraege(protokoll, *arten):
    """Protokolleinträge bestimmter Arten als (Zeit, Art, Daten...)."""
    return [e for e in protokoll if e[1] in arten]


def uebergaben(protokoll):
    """(Zeit, Brücke, Container) je Übergabeende."""
    return [(e[0], e[3], e[4]) for e in protokoll if e[1] == "uebergabe_ende"]
