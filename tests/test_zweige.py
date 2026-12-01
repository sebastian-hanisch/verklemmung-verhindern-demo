"""Zweig-Tests: Jede Regel weicht auf einer Instanz von den anderen ab, jeder Zweig läuft nachweislich, und die Prüfer schlagen bei
einer absichtlich falsch gebauten Regel an.

Anlass: In einer früheren Messung dieser Regeln war „Erkennen und Auflösen“ heimlich dieselbe Regel wie die Fensterregel. Alle
Prüfungen waren grün; aufgefallen ist es an einer Spalte aus lauter Nullen (0 Eingriffe).

Die Instanzen (25 Container je Brücke) sind ausgesucht: Es ist je der erste gefundene Zufalls-Seed, auf dem der Zweig läuft. Das sind
Prüfungen, dass Code ausgeführt wird, keine Aussagen über Häufigkeiten. Nicht auf N = 6, s = 2: Dort sind die Regeln gleich."""

from functools import lru_cache

import pytest

import ring_kern as K
import ring_pruefer as P
import vkv_pruefer as VP
import vkv_regeln as R
import vkv_uebersetzung as U
from vkv_ring import SchutzRing
from vkv_zufall import ziehe_auftraege

JE = 25


def baue_lauf(regel_objekt, n, s, seed, zelle=20, je=JE, beobachter=None):
    a = ziehe_auftraege(seed, 3, je, 4)
    konfig = K.Konfig(q=3, b=4, n=n, je_bruecke=je, s=s, zellenlaenge=zelle)
    sim = SchutzRing(konfig, a, regel_objekt, protokoll=True, beobachter=beobachter)
    return sim, sim.laufe()


@lru_cache(maxsize=None)
def lauf(name, n, s, seed, tau=60, zelle=20):
    r = R.baue_regel(name, s, tau)
    sim, e = baue_lauf(r, n, s, seed, zelle)
    return sim, e, r


def zeiten(e):
    return tuple((x[0], x[3], x[4]) for x in e.protokoll if x[1] == "uebergabe_ende")


def pruefe_alles(sim, e, name, tau=60):
    k = sim.k
    spur = P.pruefe(e.protokoll, q=k.q, b=k.b, je_bruecke=k.je_bruecke, s=k.s, zellenlaenge=k.zellenlaenge, betrieb="laden", gruppe=1,
                    n=k.n, auftraege=sim.a)
    regel = VP.pruefe_regel(e.protokoll, name, q=k.q, b=k.b, s=k.s, n=k.n, tau_s=tau)
    probe = U.uebersetze(k, sim.a, e.protokoll, name)
    return spur, regel, probe


# ---------------------------------------------------------------------- jede Regel ist wirklich eine andere


def test_aufloesen_greift_ein_und_ist_nicht_die_fensterregel():
    _, e7, r7 = lauf("aufloesen", 18, 2, 15)
    _, e2, _ = lauf("fenster", 18, 2, 15)
    assert r7.eingriffe > 0
    assert zeiten(e7) != zeiten(e2)
    assert not any(x[1] == "ankunft_vorbei" for x in e7.protokoll)          # kein Fenster bei der Ankunft


def test_die_pruefung_nach_einer_uebergabe_raeumt_nie():
    """Dieser Weg der Beschreibung wirkt im Modell nie: Entweder hält das übergebende Fahrzeug noch seinen Platz (dann warten
    höchstens s − 1), oder der Platz ist schon neu belegt worden, und die Ankunft hat mit dem neuen h selbst geprüft."""
    aus_uebergabe, aufrufe = [0], [0]

    class Mitzaehlen(R.Aufloesen):
        def nach_uebergabe(self, sim, bruecke):
            self.nachruecken(sim, bruecke)
            vorher = self.eingriffe
            self.pruefe(sim, bruecke)
            aufrufe[0] += 1
            aus_uebergabe[0] += self.eingriffe - vorher

    gesamt = 0
    for n, s, seed, tau in ((24, 1, 1, 60), (18, 2, 15, 0), (24, 2, 27, 60), (24, 3, 5, 180)):
        regel = Mitzaehlen(tau)
        baue_lauf(regel, n, s, seed)
        gesamt += regel.eingriffe
    assert aufrufe[0] > 200 and gesamt > 20 and aus_uebergabe[0] == 0


def test_alle_wege_der_rueckkehr_laufen():
    _, _, r7 = lauf("aufloesen", 18, 2, 15)
    assert all(wert > 0 for wert in r7.zweige.values()), r7.zweige


def test_bereitstellflaeche_wird_belegt_und_rueckt_auf_beiden_wegen_nach():
    sim, e, r5 = lauf("flaeche", 18, 2, 4)
    assert sim.max_flaeche_art["flaeche"] > 0 and e.zaehler["auf_flaeche"] > 0 and e.runden == 0
    assert all(wert > 0 for wert in r5.zweige.values()), r5.zweige


def test_nie_warten_faehrt_mehr_runden_und_auch_an_bloecken():
    sim3, e3, _ = lauf("nie_warten", 18, 2, 3)
    _, e2, _ = lauf("fenster", 18, 2, 3)
    assert e3.runden > e2.runden > 0
    q = sim3.k.q
    assert any(x[1] == "ankunft_vorbei" and x[3] >= q for x in e3.protokoll)          # Vorbeifahrt an einem Block
    assert not any(x[1] == "ankunft_will" for x in e3.protokoll)
    assert any(x[1] == "ankunft_will" for x in e2.protokoll)
    assert zeiten(e3) != zeiten(e2)


@pytest.mark.parametrize("n,s,seed", [(24, 1, 1), (18, 2, 3)])
def test_reservierung_weicht_von_der_fensterregel_ab(n, s, seed):
    sim6, e6, _ = lauf("reservierung", n, s, seed)
    _, e2, _ = lauf("fenster", n, s, seed)
    assert zeiten(e6) != zeiten(e2)
    # der Zweig, der die Reservierung ausmacht: abgewiesen, obwohl der Container im Fenster ist
    h, auftrag, abgewiesen = [0] * 3, {}, 0
    for x in e6.protokoll:
        if x[1] in ("auftrag", "aufwecken") and x[3][0] == "auftrag":
            auftrag[x[2]] = x[3][2]
        elif x[1] == "uebergabe_ende":
            h[x[3]] += 1
            if x[5][0] == "auftrag":
                auftrag[x[2]] = x[5][2]
        elif x[1] == "ankunft_vorbei" and x[3] < sim6.k.q and auftrag[x[2]] < h[x[3]] + s:
            abgewiesen += 1
    assert abgewiesen > 0


@pytest.mark.parametrize("n,s,seed", [(24, 1, 1), (18, 2, 3), (24, 2, 11), (24, 3, 1004)])
def test_reservierung_weist_im_fenster_nur_ab_wenn_ein_fertiges_noch_den_platz_haelt(n, s, seed):
    """Angezeigter Satz: Die Reservierung weicht nur dann von der Fensterregel ab. Ohne fertige Fahrzeuge auf den Plätzen ist ihre
    Bedingung für jede Nummer im Fenster erfüllt (Abzählen); hier an jeder Abweisung im Fenster nachgezählt."""
    sim, e, _ = lauf("reservierung", n, s, seed)
    q = sim.k.q
    h, auftrag, auf_platz, fertig_am_platz = [0] * q, {}, {}, {}
    for x in e.protokoll:
        art, daten = x[1], x[2:]
        if art in ("auftrag", "aufwecken") and daten[1][0] == "auftrag":
            auftrag[daten[0]] = daten[1][2]
        if art in ("ankunft_platz", "platz"):
            auf_platz[daten[0]] = daten[1]
        elif art == "ausfahrt" or (art in ("auftrag", "aufwecken") and daten[1][0] in ("parkt", "weg")):
            auf_platz.pop(daten[0], None)
            fertig_am_platz.pop(daten[0], None)
        elif art == "uebergabe_ende":
            nr, b, _, entscheidung = daten
            h[b] += 1
            if entscheidung[0] == "auftrag":
                auftrag[nr] = entscheidung[2]
                fertig_am_platz[nr] = b
            else:
                auf_platz.pop(nr, None)
        elif art == "ankunft_vorbei" and daten[1] < q and auftrag[daten[0]] < h[daten[1]] + s:
            assert daten[1] in fertig_am_platz.values(), x


def test_auftragsgrenze_parkt_und_weckt():
    sim, e, _ = lauf("zulassung", 18, 2, 3)
    assert e.zaehler["geparkt"] > 0 and e.zaehler["geweckt"] > 0 and sim.max_flaeche_art["parkt"] > 0 and e.max_unterwegs == 2


def test_raeumzeit_aendert_das_ergebnis():
    werte = {tau: zeiten(lauf("aufloesen", 18, 2, 15, tau)[1]) for tau in (0, 60, 180)}
    assert len(set(werte.values())) == 3


def test_warten_und_vorbeifahren_kommen_nicht_zu_ende():
    _, e0, _ = lauf("warten", 18, 2, 3)
    sim1, e1, _ = lauf("vorbei", 18, 2, 3)
    assert e0.ausgang == K.STILLSTAND and e1.ausgang == K.KREISFAHRT and e1.runden > 0


def test_ring_zu_kurz_steht_trotz_fensterregel():
    sim, e, _ = lauf("fenster", 24, 2, 35, zelle=40)
    assert sim.geo.zellen == 18 and e.ausgang == K.STILLSTAND and sum(z is not None for z in sim.zellen) == 18


@pytest.mark.parametrize("name", ["fenster", "aufloesen"])
def test_grenzabbruch_ist_weder_stillstand_noch_erfolg(name):
    """Greift nur die Zeitgrenze (hier absichtlich winzig), während noch Ereignisse offen sind, ist das ein Abbruch ohne Befund –
    auch bei Regeln, für die der Nachweis der ausweglosen Kreisfahrt nicht anschlagen kann."""
    konfig = K.Konfig(q=3, b=4, n=12, je_bruecke=JE, s=2, fenster_ticks=2_000)
    sim = SchutzRing(konfig, ziehe_auftraege(35, 3, JE, 4), R.baue_regel(name, 2, 60))
    e = sim.laufe()
    assert (e.ausgang, e.grund) == (K.ABBRUCH, "zeitgrenze") and e.uebergaben < e.gesamt


# ---------------------------------------------------------------------- alle Prüfer auf den Zweig-Instanzen grün


@pytest.mark.parametrize("name,n,s,seed", [("aufloesen", 18, 2, 15), ("flaeche", 18, 2, 4), ("nie_warten", 18, 2, 3),
                                           ("reservierung", 24, 1, 1), ("zulassung", 18, 2, 3), ("fenster", 24, 2, 35),
                                           ("warten", 12, 2, 35), ("vorbei", 18, 2, 3)])
def test_pruefer_gruen_und_uebersetzung_vollstaendig(name, n, s, seed):
    sim, e, _ = lauf(name, n, s, seed)
    spur, regel, probe = pruefe_alles(sim, e, name)
    assert spur == [] and regel == []
    assert probe.fehler is None and U.zaehler_passen(probe, sim)
    if e.ausgang == K.STILLSTAND:
        assert probe.weitere_schritte == 0


@pytest.mark.parametrize("name", ["fenster", "nie_warten", "zulassung", "flaeche", "reservierung", "aufloesen"])
def test_satz_invarianten_nach_jedem_ereignis(name):
    beob = VP.SatzBeobachter(name)
    sim, e = baue_lauf(R.baue_regel(name, 2, 60), 24, 2, 27, beobachter=beob)
    assert beob.pruefungen == e.ereignisse + 1 and beob.verletzungen == [] and beob.volle_spur == 0


# ---------------------------------------------------------------------- Gegenkontrollen: falsche Regeln müssen auffallen


class AufloesenAlsFensterregel(R.Aufloesen):
    """Der frühere Fehler: Das Fenster gilt schon bei der Ankunft, also greift das Auflösen nie ein."""

    def zugang(self, sim, v, station):
        return R.Fenster().zugang(sim, v, station)


class ReservierungAlsFensterregel(R.Fenster):
    pass


class FlaecheGroessteZuerst(R.Bereitstellflaeche):
    def nachruecken(self, sim, bruecke):
        while sim.platz_ist_frei(bruecke):
            nummern = self._nummern(sim, bruecke)
            passend = [k for k in nummern if k < sim.bruecken[bruecke].uebergeben + sim.k.s]
            if not passend:
                return
            self._hole(sim, bruecke, max(passend))


class RaeumtDieKleinste(R.Aufloesen):
    def pruefe(self, sim, bruecke):
        br = sim.bruecken[bruecke]
        if R.erkenne(set(br.wartende.values()), br.uebergeben, sim.k.s, br.in_uebergabe is not None) is None:
            return
        nr = min(br.wartende, key=br.wartende.get)
        self.eingriffe += 1
        sim.raeume_platz(sim.fahrzeuge[nr], R.tau_ticks(self.tau_s))


def test_aufloesen_als_fensterregel_faellt_auf_und_der_spurpruefer_bleibt_gruen():
    falsch = AufloesenAlsFensterregel(60)
    sim, e = baue_lauf(falsch, 18, 2, 15)
    spur, regel, probe = pruefe_alles(sim, e, "aufloesen")
    assert falsch.eingriffe == 0                                    # die Spalte aus Nullen
    assert zeiten(e) == zeiten(lauf("fenster", 18, 2, 15)[1])       # und dieselben Zahlen wie die Fensterregel
    assert spur == []                                               # der Spurprüfer merkt nichts
    assert regel and "fährt an Station" in regel[0]
    assert probe.fehler is not None


def test_reservierung_als_fensterregel_faellt_auf():
    sim, e = baue_lauf(ReservierungAlsFensterregel(), 24, 1, 1)
    spur, regel, probe = pruefe_alles(sim, e, "reservierung")
    assert spur == [] and regel and probe.fehler is not None


def test_nachruecken_in_falscher_reihenfolge_faellt_auf():
    # Selten müssen zwei Fahrzeuge der Fläche gleichzeitig dürfen: Seed 16 ist der erste ab 1, bei dem es vorkommt.
    sim, e = baue_lauf(FlaecheGroessteZuerst(), 24, 2, 16)
    _, regel, probe = pruefe_alles(sim, e, "flaeche")
    assert any("Nachrücken" in t for t in regel) and probe.fehler is not None


def test_falsches_fahrzeug_geraeumt_faellt_auf():
    sim, e = baue_lauf(RaeumtDieKleinste(60), 18, 2, 15)
    _, regel, probe = pruefe_alles(sim, e, "aufloesen")
    assert any("Räumen ohne Anlass oder falsches Fahrzeug" in t for t in regel) and probe.fehler is not None


def test_auftragsgrenze_eins_zu_hoch_faellt_auf():
    beob = VP.SatzBeobachter("zulassung")
    sim, e = baue_lauf(R.baue_regel("zulassung", 2, grenze=3), 18, 2, 3, beobachter=beob)
    _, regel, probe = pruefe_alles(sim, e, "zulassung")
    assert any("Auftragsgrenze verletzt" in t for t in regel) and beob.verletzungen and probe.fehler is not None


def test_nie_warten_gegen_die_fensterregel_geprueft_faellt_auf():
    sim, e, _ = lauf("nie_warten", 18, 2, 3)
    assert VP.pruefe_regel(e.protokoll, "fenster", q=3, b=4, s=2, n=18)
    _, e2, _ = lauf("fenster", 18, 2, 3)
    assert VP.pruefe_regel(e2.protokoll, "nie_warten", q=3, b=4, s=2, n=18)


def test_sperrzeit_wird_geprueft():
    sim, e, _ = lauf("aufloesen", 18, 2, 15)
    assert VP.pruefe_regel(e.protokoll, "aufloesen", q=3, b=4, s=2, n=18, tau_s=60) == []
    falsch = VP.pruefe_regel(e.protokoll, "aufloesen", q=3, b=4, s=2, n=18, tau_s=180)
    assert any("zur falschen Zeit nutzbar" in t for t in falsch)
