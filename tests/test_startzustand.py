"""Die Zusage gilt nur für Zustände, die vom Startzustand der Demo aus erreichbar sind.

Hier steht, (1) dass die Startregel der Demo (auch mit mehr als s Fahrzeugen an einem Block) die Bedingungen erfüllt, unter denen die
Begründung läuft, (2) dass die Suche genau mit dieser Startregel beginnt und der Zeitkern ebenso startet, (3) dass die Aussage bei
beliebigem Startzustand falsch ist, und (4) was in diesem Modell beim Wecken geschieht."""

import ring_zustand as RZ
import pytest

import ring_kern as K
import vkv_regeln as R
import vkv_uebersetzung as U
import vkv_zustand as Z
from vkv_ring import SchutzRing
from vkv_zufall import ziehe_auftraege

FAELLE = [(regel, zellen, q, b, s, je, n) for regel in ("fenster", "nie_warten", "zulassung", "flaeche", "reservierung", "aufloesen")
          for zellen, q, b in ((4, (0,), (2,)), (6, (0, 2), (4,)), (7, (0, 2), (4, 5)))
          for s in (1, 2) for je in (2, 3) for n in (1, 3, 4)]


def invariante(f, zustand):
    """Die Bedingungen an einen Startzustand; Rückgabe: Liste der Verstöße."""
    fz, uebergeben, vergeben, bereit = zustand
    fehler = []
    if any(uebergeben) or any(bereit):
        fehler.append("schon übergeben oder bereit")
    if any(v[0] not in (RZ.HOF, RZ.PARKT, RZ.WEG) for v in fz):
        fehler.append("ein Fahrzeug auf der Spur, einem Platz oder einer Fläche")
    for x in range(f.q):
        gehalten = sorted(v[4] for v in fz if v[0] == RZ.HOF and v[3] == x)
        if gehalten != list(range(vergeben[x])):
            fehler.append(f"Brücke {x}: gehaltene Container {gehalten} sind nicht das Anfangsstück bis {vergeben[x]}")
        if f.grenze and vergeben[x] - uebergeben[x] > f.grenze:
            fehler.append("Auftragsgrenze verletzt")
    offen = [x for x in range(f.q) if vergeben[x] < f.je_bruecke]
    zulaessig = [x for x in offen if not f.grenze or vergeben[x] - uebergeben[x] < f.grenze]
    if any(v[0] == RZ.PARKT for v in fz) and zulaessig:
        fehler.append("geparkt, obwohl ein Auftrag zulässig ist")
    if any(v[0] == RZ.WEG for v in fz) and offen:
        fehler.append("ausgeschieden, obwohl noch etwas zu vergeben ist")
    for v in fz:
        if v[0] == RZ.HOF and v[1] < f.q:
            fehler.append("beim Start neben der Spur an einer Brücke")
    return fehler


def test_jeder_startzustand_der_demo_erfuellt_die_bedingung():
    zahl = 0
    for regel, zellen, q, b, s, je, n in FAELLE:
        f = Z.fall(regel, zellen, q, b, s, je, n)
        for zustand in Z.startzustaende(f):
            assert invariante(f, zustand) == [], (regel, zellen, s, je, n, zustand)
            zahl += 1
    assert zahl > len(FAELLE)


def start_im_zeitkern(regel, n, s, seed, je=20):
    """Startvergabe des Zeitkerns im zeitlosen Modell (nur die Vergaben, vor den Ausfahrten) und alle Schritte zum Zeitpunkt 0."""
    a = ziehe_auftraege(seed, 3, je, 4)
    konfig = K.Konfig(q=3, b=4, n=n, je_bruecke=je, s=s)
    sim = SchutzRing(konfig, a, R.baue_regel(regel, s, 60), protokoll=True)
    sim.starte()
    nur_vergabe = U.uebersetze(konfig, a, [x for x in sim.protokoll if x[1] == "auftrag"], regel)
    alles = U.uebersetze(konfig, a, sim.protokoll, regel)
    return sim, nur_vergabe, alles


def test_mehr_als_s_fahrzeuge_an_einem_block_gehoeren_zum_start():
    # 12 Fahrzeuge, 4 Blöcke, 2 Plätze: Beim Start stehen je 3 Fahrzeuge neben jedem Block, keines auf einem Platz.
    sim, nur_vergabe, _ = start_im_zeitkern("fenster", 12, 2, 35)
    fahrzeuge = nur_vergabe.zustand[0]
    je_block = [sum(v[0] == RZ.HOF and v[1] == st for v in fahrzeuge) for st in range(3, 7)]
    assert je_block == [3, 3, 3, 3] and not any(v[0] == RZ.PLATZ for v in fahrzeuge)
    # und im Zeitkern belegt zum Zeitpunkt 0 keines einen Platz
    assert all(not halter for halter in sim.halter)
    # zeitloses Modell: dasselbe auf einem kleinen Ring (4 Fahrzeuge, 1 Block, 1 Platz)
    f = Z.fall("fenster", 5, (0,), (2,), 1, 4, 4)
    assert all(sum(v[0] == RZ.HOF and v[1] == 1 for v in z[0]) == 4 for z in Z.startzustaende(f))


def test_zeitkern_startet_in_einem_startzustand_des_zeitlosen_modells():
    for regel in R.ALLE_REGELN:
        sim, nur_vergabe, alles = start_im_zeitkern(regel, 24, 2, 5)
        assert nur_vergabe.fehler is None
        assert invariante(nur_vergabe.fall, nur_vergabe.zustand) == [], regel
        # alles, was der Kern noch zum Zeitpunkt 0 tut (Ausfahrten), ist von dort im zeitlosen Modell erreichbar
        assert alles.fehler is None and U.zaehler_passen(alles, sim) and alles.schritte > 0


def test_die_suche_beginnt_bei_den_startzustaenden_der_demo():
    f = Z.fall("fenster", 5, (0, 1), (3,), 1, 2, 2)
    g = Z.erkunde(f, 20_000)
    anzahl = len(Z.startzustaende(f))
    assert g.zustaende[:anzahl] == Z.startzustaende(f) and g.herkunft[:anzahl] == [-1] * anzahl


# ---------------------------------------------------------------------- beliebiger Start: die Aussage ist falsch

# 3 Zellen: Brücke in Zelle 0 (1 Platz), Block in Zelle 1. Fahrzeug A steht beladen mit Container 2 (k = 1) am Brückenplatz,
# Fahrzeug B ist beladen mit Container 1 (k = 0) in Zelle 2. Noch nichts übergeben, die Brücke ist bereit.
A = (RZ.PLATZ, 0, 0, 0, 1, 0, RZ.BEDIENUNG)
B = (RZ.SPUR, 2, 0, 0, 0, 0, RZ.OFFEN)
SCHLECHTER_START = [(tuple(sorted((A, B))), (0,), (2,), (True,))]


def kleiner_fall(regel):
    return Z.fall(regel, 3, (0,), (1,), 1, 2, 2, blockplan=((0, 0),))


@pytest.mark.parametrize("regel", ["fenster", "zulassung", "flaeche"])
def test_beliebiger_start_ergibt_einen_zustand_ohne_schritt(regel):
    g = Z.erkunde(kleiner_fall(regel), 1_000, start=SCHLECHTER_START)
    assert len(g.ohne_schritt) == 1
    assert len(g.weg_zu(g.ohne_schritt[0])) - 1 <= 3          # „nach wenigen Schritten“


@pytest.mark.parametrize("regel", ["nie_warten", "reservierung"])
def test_beliebiger_start_ohne_warten_nie_ohne_schritt_aber_ohne_ende(regel):
    g = Z.erkunde(kleiner_fall(regel), 1_000, start=SCHLECHTER_START)
    assert g.ohne_schritt == [] and len(g.kaefig) == len(g.zustaende)


@pytest.mark.parametrize("regel", ["fenster", "zulassung", "flaeche"])
def test_vom_start_der_demo_entsteht_diese_lage_nicht(regel):
    f = kleiner_fall(regel)
    g = Z.erkunde(f, 20_000)
    assert g.ohne_schritt == [] and g.kaefig == []
    for zustand in g.zustaende:
        frueh_am_platz = [v for v in zustand[0] if v[0] == RZ.PLATZ and v[1] == 0 and v[6] == RZ.BEDIENUNG and v[4] == 1]
        assert not (frueh_am_platz and zustand[1][0] == 0)


# ---------------------------------------------------------------------- Wecken bei L = s


def test_im_zeitlauf_bekommt_ein_geparktes_nie_wieder_einen_auftrag():
    gesehen = 0
    for n, s, seed, zelle in ((24, 1, 1, 20), (24, 2, 2, 20), (12, 2, 3, 40), (18, 4, 4, 10), (24, 3, 5, 20)):
        sim = SchutzRing(K.Konfig(n=n, s=s, je_bruecke=40, zellenlaenge=zelle), ziehe_auftraege(seed, 3, 40, 4),
                         R.baue_regel("zulassung", s), protokoll=True)
        e = sim.laufe()
        wecken = [x[3] for x in e.protokoll if x[1] == "aufwecken"]
        gesehen += len(wecken)
        assert wecken and set(wecken) == {("weg",)}
    assert gesehen > 20


def test_im_zeitlosen_modell_ebenso():
    for zellen, q, b in ((4, (0,), (2,)), (6, (0, 2), (4,))):
        for s, n in ((1, 3), (2, 3)):
            f = Z.fall("zulassung", zellen, q, b, s, 3, n)
            g = Z.erkunde(f, 200_000)
            assert g is not None
            for zustand in g.zustaende:
                for name, _, neu, _ in Z.nachfolger(f, zustand):
                    assert name != "aufwecken" or neu == RZ.WEG_FAHRZEUG
