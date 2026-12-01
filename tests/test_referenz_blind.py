"""Zweite Umsetzung aller sieben Regeln: `tests/referenz/ring_blind7.py` wurde allein nach einer schriftlichen Beschreibung des
Modells gebaut, ohne den Kern und die Regeln dieser Demo. Die Datei ist eine unveränderte Kopie (`test_kopien.py`).

Verglichen werden auf denselben Aufträgen: Ende ja/nein, Übergaben, alle Fertigzeiten (und damit der Durchsatz), Zusatzrunden,
Eingriffe und die größte Flächenbelegung."""

import pytest

import ring_blind7 as Blind
import ring_kern as K
import vkv_regeln as R
from vkv_ring import SchutzRing
from vkv_zufall import ziehe_auftraege

# (Fahrzeuge, Plätze, Zellenlänge, Zufalls-Seed, Container je Brücke)
FAELLE = ((6, 2, 20, 1000, 30), (24, 1, 20, 1, 30), (24, 2, 20, 27, 30), (18, 2, 20, 15, 30), (24, 4, 20, 1001, 30),
          (24, 2, 40, 35, 30), (12, 3, 10, 1002, 30), (24, 2, 20, 1003, 100))
VARIANTEN = (("warten", 0), ("fenster", 0), ("nie_warten", 0), ("zulassung", 0), ("flaeche", 0), ("reservierung", 0),
             ("aufloesen", 0), ("aufloesen", 60), ("aufloesen", 180))


def beide(regel, tau, n, s, zelle, seed, je):
    a = ziehe_auftraege(seed, 3, je, 4)
    jobs = {name: [list(z) for z in getattr(a, name)] for name in ("schiff", "allein", "stellplatz", "block")}
    blind = Blind.simulate(dict(q=3, b=4, n=n, je_bruecke=je, s=s, zellenlaenge=zelle, regel=regel, tau_s=tau), jobs)
    r = R.baue_regel(regel, s, tau)
    sim = SchutzRing(K.Konfig(q=3, b=4, n=n, je_bruecke=je, s=s, zellenlaenge=zelle), a, r)
    e = sim.laufe()
    demo = dict(fertig=e.ausgang == K.FERTIG, uebergaben=e.uebergaben, abschluesse=e.abschluesse, runden=e.runden,
                eingriffe=getattr(r, "eingriffe", 0), max_flaeche=sim.max_flaeche)
    return demo, blind


@pytest.mark.parametrize("regel,tau", VARIANTEN)
def test_gleiche_ergebnisse_wie_die_zweite_umsetzung(regel, tau):
    for n, s, zelle, seed, je in FAELLE:
        demo, blind = beide(regel, tau, n, s, zelle, seed, je)
        assert demo == blind, (n, s, zelle, seed, je, {k: (demo[k], blind[k]) for k in demo if demo[k] != blind[k] and k != "abschluesse"})


def test_der_vergleich_schlaegt_bei_einer_falschen_regel_an(monkeypatch):
    """Gegenkontrolle: Wird dem Kern beim Auflösen heimlich die Fensterregel untergeschoben, weichen die Ergebnisse ab."""
    echte = R.baue_regel

    def falsch(name, s, tau_s=60, grenze=None):
        if name == "aufloesen":
            return echte("fenster", s)
        return echte(name, s, tau_s, grenze)

    monkeypatch.setattr(R, "baue_regel", falsch)
    abweichend = 0
    for fall in FAELLE:
        demo, blind = beide("aufloesen", 60, *fall)
        abweichend += demo != blind
    assert abweichend >= 6


def test_die_verglichenen_faelle_sind_nicht_leer():
    """Sonst wäre die Übereinstimmung wertlos: Auf diesen Fällen gibt es Läufe ohne Ende, Runden, Flächen und Eingriffe."""
    ergebnisse = {v: [beide(*v, *f)[1] for f in FAELLE] for v in (("warten", 0), ("fenster", 0), ("aufloesen", 60), ("flaeche", 0),
                                                                    ("zulassung", 0), ("reservierung", 0))}
    assert any(not x["fertig"] for x in ergebnisse["warten", 0])
    assert any(x["runden"] > 0 for x in ergebnisse["fenster", 0])
    assert any(x["eingriffe"] > 0 for x in ergebnisse["aufloesen", 60])
    assert any(x["max_flaeche"] > 0 for x in ergebnisse["flaeche", 0]) and any(x["max_flaeche"] > 0 for x in ergebnisse["zulassung", 0])
    assert [x["abschluesse"] for x in ergebnisse["reservierung", 0]] != [x["abschluesse"] for x in ergebnisse["fenster", 0]]
