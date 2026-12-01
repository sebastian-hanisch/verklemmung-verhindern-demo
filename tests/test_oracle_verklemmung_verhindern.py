"""Orakel: andere Rechenwege für das, was die App über die Regeln sagt.

1. **Vollständige Suche** im zeitlosen Modell über ein festes Teilraster mit weniger Fahrzeugen als Zellen. Gezählt wird gegen die
   Definitionen: „ohne Schritt“ (offene Container, kein möglicher Schritt) und „Käfig“ (von hier führt kein Weg mehr zum Ende). Die
   Gegenkontrollen müssen Funde liefern, sonst wäre die Suche blind. Die Käfigzählung wird an kleinen Fällen ein zweites Mal durch eine
   Vorwärtssuche je Zustand bestimmt, die kürzesten Wege der Gegenbeispiele durch schichtweises Ausbreiten.
2. **Zeitlauf gegen zeitloses Modell** auf Zufallsläufen aller Regeln.
3. **Gezählte Größen aus dem Protokoll neu bestimmt:** größte Flächenbelegung, Eingriffe, Zusatzrunden, Durchsatz.

Die zweite Umsetzung (blind nach einer Beschreibung geschrieben) prüft `test_referenz_blind.py`."""

from collections import deque
from fractions import Fraction

import pytest

import ring_kern as K
import ring_zustand as RZ
import vkv_evaluation as E
import vkv_gegenbeispiele as G
import vkv_regeln as R
import vkv_uebersetzung as U
import vkv_zustand as Z
from vkv_ring import SchutzRing
from vkv_zufall import ziehe_auftraege

SCHUTZREGELN = ("fenster", "nie_warten", "zulassung", "flaeche", "reservierung")
LAGEN = ((4, (0,), (2,)), (5, (0,), (3,)), (4, (0,), (1, 2)), (4, (0, 1), (2,)))


def teilraster():
    """4 Lagen, 1 und 2 Plätze, 2 Container je Brücke, 1 bis 3 Fahrzeuge (weniger als Zellen)."""
    return [(lage, s, n) for lage in LAGEN for s in (1, 2) for n in (1, 2, 3)]


def baue(regel, lage, s, n, **kw):
    z, q, b = lage
    return Z.fall(regel, z, q, b, s, 2, n, **kw)


def zaehle(faelle):
    summe = dict(faelle=0, ohne_schritt=0, kaefig=0, nur_kaefig=0, schritte={})
    for fall in faelle:
        g = Z.erkunde(fall, 40_000)
        assert g is not None, "das Teilraster muss vollständig durchsuchbar sein"
        summe["faelle"] += 1
        summe["ohne_schritt"] += bool(g.ohne_schritt)
        summe["kaefig"] += bool(g.kaefig)
        summe["nur_kaefig"] += bool(g.kaefig) and not g.ohne_schritt
        for zustand in g.zustaende:
            for name, *_ in Z.nachfolger(fall, zustand):
                summe["schritte"][name] = summe["schritte"].get(name, 0) + 1
    return summe


@pytest.mark.parametrize("regel", SCHUTZREGELN)
def test_schutzregeln_im_teilraster_kein_zustand_ohne_schritt_und_kein_kaefig(regel):
    s = zaehle(baue(regel, *p) for p in teilraster())
    assert (s["faelle"], s["ohne_schritt"], s["kaefig"]) == (24, 0, 0)


def test_aufloesen_im_teilraster_und_es_wird_wirklich_geraeumt():
    # Ein 0/0 allein wäre auch herausgekommen, wenn das Auflösen heimlich die Fensterregel wäre: Deshalb werden die Schritte gezählt.
    s = zaehle(baue("aufloesen", *p) for p in teilraster())
    assert (s["faelle"], s["ohne_schritt"], s["kaefig"]) == (24, 0, 0)
    assert s["schritte"]["raeumen"] > 0 and s["schritte"]["nutzbar"] > 0 and s["schritte"]["nachruecken"] > 0


@pytest.mark.parametrize("regel", SCHUTZREGELN)
def test_zaehlschritt_und_wecken_in_jedem_erreichbaren_zustand(regel):
    """Die angezeigten Zwischenschritte der Begründung, in jedem erreichbaren Zustand des Teilrasters nachgezählt (nicht nur am Text):
    An jeder Brücke liegen die Nummern der auf die Übergabe Wartenden (Platz oder Spur) in {h, ..., h+s-1}, und es sind höchstens s;
    sind alle Fahrzeuge geparkt oder weg und Container offen, ist Wecken ein möglicher Schritt."""
    geprueft = 0
    for lage, s, n in teilraster():
        fall = baue(regel, lage, s, n)
        g = Z.erkunde(fall, 40_000)
        for zustand in g.zustaende:
            fz, uebergeben = zustand[0], zustand[1]
            for x in range(fall.q):
                nummern = [v[4] for v in fz if (v[0] == RZ.PLATZ and v[1] == x and v[6] == RZ.BEDIENUNG)
                           or (v[0] == RZ.SPUR and v[2] == x and v[6] == RZ.WILL)]
                assert len(nummern) <= s and all(uebergeben[x] <= k < uebergeben[x] + s for k in nummern), zustand
                geprueft += len(nummern)
            offen = any(h < fall.je_bruecke for h in uebergeben)
            if offen and fz and all(v[0] in (RZ.PARKT, RZ.WEG) for v in fz):
                assert any(name == "aufwecken" for name, *_ in Z.nachfolger(fall, zustand))
    assert geprueft > 0


def test_die_regeln_ergeben_verschiedene_zustandsgraphen():
    """Auf einem Fall mit 2 Brücken unterscheiden sich die erreichbaren Zustandsmengen aller Regeln paarweise."""
    mengen = {}
    for regel in Z.REGELN:
        g = Z.erkunde(Z.fall(regel, 5, (0, 1), (3,), 2, 3, 3), 200_000)
        assert g is not None
        mengen[regel] = frozenset(g.zustaende)
    namen = list(mengen)
    gleich = [(a, b) for i, a in enumerate(namen) for b in namen[i + 1:] if mengen[a] == mengen[b]]
    assert gleich == []


def test_gegenkontrolle_warten_und_auftragsgrenze_eins_zu_hoch():
    warten = zaehle(baue("warten", *p) for p in teilraster())
    hoch = zaehle(baue("zulassung", lage, s, n, grenze=s + 1) for lage, s, n in teilraster())
    assert warten["ohne_schritt"] > 0 and hoch["ohne_schritt"] > 0


def test_gegenkontrolle_vorbeifahren_ohne_fenster_nie_ohne_schritt_aber_kaefig():
    """Die schwächste verdächtige Variante: Sie erfüllt „kein Zustand ohne Schritt“ und bleibt trotzdem stehen."""
    s = zaehle(baue("vorbei", *p) for p in teilraster())
    assert s["ohne_schritt"] == 0 and s["kaefig"] > 0 and s["nur_kaefig"] == s["kaefig"]


def test_gegenkontrolle_beliebige_vergabefolge():
    s = zaehle(baue("fenster", lage, s, n, beliebige_folge=True) for lage, s, n in teilraster() if s == 1 or n < 3)
    assert s["kaefig"] > 0


def test_gegenkontrolle_so_viele_fahrzeuge_wie_zellen():
    weg, _ = Z.kuerzester_weg_ohne_schritt(G.fall("n_gleich_z"))
    assert weg is not None


def kaefig_vorwaerts(fall, grenze=2_000):
    """Zweiter Rechenweg: von jedem Zustand aus vorwärts suchen, ob ein Ende erreichbar ist."""
    g = Z.erkunde(fall, grenze)
    assert g is not None
    enden = set(g.ende)
    schlecht = []
    for start in range(len(g.zustaende)):
        offen, gesehen = deque([start]), {start}
        while offen:
            i = offen.popleft()
            if i in enden:
                break
            for j in g.nachfolger[i]:
                if j not in gesehen:
                    gesehen.add(j)
                    offen.append(j)
        else:
            schlecht.append(start)
    return g, schlecht


@pytest.mark.parametrize("name", ["warten", "vorbei", "ladefolge", "fenster"])
def test_kaefig_durch_vorwaertssuche_je_zustand(name):
    fall = G.fall(name) if name != "fenster" else Z.fall("fenster", 4, (0,), (2,), 1, 3, 2)
    g, schlecht = kaefig_vorwaerts(fall)
    assert schlecht == g.kaefig
    assert bool(schlecht) == (name != "fenster")


def ohne_schritt_nach_schichten(fall, tiefe):
    """Schichtweise ausbreiten: die erste Tiefe, in der ein Zustand mit offenen Containern ohne Schritt liegt, sonst None."""
    schicht = set(Z.startzustaende(fall))
    gesehen = set(schicht)
    for d in range(tiefe + 1):
        naechste = set()
        for zustand in schicht:
            folgen = [z2 for *_, z2 in Z.nachfolger(fall, zustand)]
            if not folgen and any(h < fall.je_bruecke for h in zustand[1]):
                return d
            naechste.update(z2 for z2 in folgen if z2 not in gesehen)
        gesehen |= naechste
        schicht = naechste
    return None


@pytest.mark.parametrize("name", ["warten", "l_plus_1", "ladefolge", "n_gleich_z"])
def test_kuerzeste_gegenbeispiele_gueltig_und_kuerzer_geht_nicht(name):
    fall = G.fall(name)
    weg, _ = Z.kuerzester_weg_ohne_schritt(fall)
    assert weg[0] in Z.startzustaende(fall)
    for a, b in zip(weg, weg[1:]):
        assert b in [z2 for *_, z2 in Z.nachfolger(fall, a)]
    assert not list(Z.nachfolger(fall, weg[-1])) and any(h < fall.je_bruecke for h in weg[-1][1])
    assert ohne_schritt_nach_schichten(fall, len(weg) - 1) == len(weg) - 1


# ---------------------------------------------------------------------- Zeitlauf gegen zeitloses Modell


@pytest.mark.parametrize("regel", R.ALLE_REGELN)
def test_jeder_schritt_eines_zeitlaufs_ist_im_zeitlosen_modell_erlaubt(regel):
    for n, s, zelle, seed in ((6, 1, 20, 101), (18, 2, 10, 102), (24, 3, 20, 103), (24, 2, 40, 104), (9, 4, 40, 105)):
        a = ziehe_auftraege(seed, 3, 12, 4)
        konfig = K.Konfig(q=3, b=4, n=n, je_bruecke=12, s=s, zellenlaenge=zelle)
        sim = SchutzRing(konfig, a, R.baue_regel(regel, s, 60), protokoll=True)
        e = sim.laufe()
        probe = U.uebersetze(konfig, a, e.protokoll, regel)
        assert probe.fehler is None, (n, s, zelle, seed, probe.fehler)
        assert U.zaehler_passen(probe, sim)
        if e.ausgang == K.STILLSTAND:
            assert probe.weitere_schritte == 0


# ---------------------------------------------------------------------- gezählte Größen aus dem Protokoll


def aus_dem_protokoll(protokoll):
    """Größte gleichzeitige Belegung aller Flächen, Eingriffe und Zusatzrunden, nur aus dem Protokoll."""
    flaeche, geparkt, groesste, eingriffe, runden = set(), set(), 0, 0, 0
    for x in protokoll:
        art, daten = x[1], x[2:]
        if art in ("flaeche", "geraeumt"):
            flaeche.add(daten[0])
            eingriffe += art == "geraeumt"
        elif art == "von_flaeche":
            flaeche.discard(daten[0])
        elif art == "aufwecken":
            geparkt.discard(daten[0])
        elif art == "ankunft_vorbei":
            runden += 1
        if art in ("auftrag", "aufwecken", "uebergabe_ende") and daten[-1][0] == "parkt":
            geparkt.add(daten[0])
        groesste = max(groesste, len(flaeche) + len(geparkt))
    return groesste, eingriffe, runden


@pytest.mark.parametrize("regel", ["zulassung", "flaeche", "aufloesen", "nie_warten"])
def test_flaeche_eingriffe_und_runden_stimmen_mit_dem_protokoll(regel):
    for n, s, seed in ((24, 1, 7), (18, 2, 15), (12, 2, 35)):
        r = R.baue_regel(regel, s, 60)
        sim = SchutzRing(K.Konfig(n=n, s=s, je_bruecke=25), ziehe_auftraege(seed, 3, 25, 4), r, protokoll=True)
        e = sim.laufe()
        groesste, eingriffe, runden = aus_dem_protokoll(e.protokoll)
        assert (groesste, eingriffe, runden) == (sim.max_flaeche, getattr(r, "eingriffe", 0), e.runden)


def test_durchsatz_gegen_exakte_brueche():
    """Durchsatz nach Definition: Container je Stunde zwischen dem Container an der 10-%- und dem an der 90-%-Stelle der Fertigzeiten."""
    s = E.Settings(regel="fenster", n=12, seed=35)
    a = E.analyse(s)
    c = sorted(x[0] + a.sim.a.schiff[x[3]][x[4]] for x in a.ergebnis.protokoll if x[1] == "uebergabe_ende")
    lo, hi = len(c) // 10, len(c) * 9 // 10
    soll = Fraction(hi - lo, c[hi] - c[lo]) * 3600 * 300
    assert a.rate == pytest.approx(float(soll), rel=1e-12)
