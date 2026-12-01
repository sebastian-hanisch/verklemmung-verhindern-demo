"""Die Auswahlen dieser Demo an voller Station und bei der Vergabe: auf der Spur warten, weiterfahren, Auftragsgrenze.

Alle drei benutzen die Schnittstelle `ring_kern.Regel`. Keine dieser Regeln nimmt ein Fahrzeug von einem Platz."""

from ring_kern import NIMM, WARTE, WEITER, Regel

VOLL_WARTEN, VOLL_WEITER = "warten", "weiter"


class Warten(Regel):
    """Ist an der Zielstation ein Platz frei, nimmt das Fahrzeug ihn; sonst wartet es in der Stationszelle auf der Spur."""

    def zugang(self, sim, v, station):
        return NIMM if sim.platz_ist_frei(station) else WARTE


class Weiterfahren(Regel):
    """Ist an der Zielstation kein Platz frei, fährt das Fahrzeug eine Runde weiter und versucht es dort wieder."""

    def zugang(self, sim, v, station):
        return NIMM if sim.platz_ist_frei(station) else WEITER


class MitAuftragsgrenze(Regel):
    """Wie die Grundregel; zusätzlich sind von jeder Brücke höchstens `grenze` Container gleichzeitig vergeben."""

    def __init__(self, grundregel, grenze):
        if grenze < 1:
            raise ValueError("Auftragsgrenze mindestens 1")
        self.grundregel, self.grenze = grundregel, grenze

    def zugang(self, sim, v, station):
        return self.grundregel.zugang(sim, v, station)

    def darf_vergeben(self, sim, bruecke):
        return sim.bruecken[bruecke].unterwegs < self.grenze


def baue_regel(voll=VOLL_WARTEN, grenze=0):
    """Regel zu den beiden Auswahlen; grenze 0 heißt ohne Auftragsgrenze."""
    if voll not in (VOLL_WARTEN, VOLL_WEITER):
        raise ValueError(f"unbekannte Auswahl für volle Stationen: {voll}")
    grund = Warten() if voll == VOLL_WARTEN else Weiterfahren()
    return MitAuftragsgrenze(grund, grenze) if grenze else grund
