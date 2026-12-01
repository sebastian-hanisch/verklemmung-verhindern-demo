"""Jede Einheit einer Regel an einem von Hand gerechneten Fall, dann jede Regel als ganzer Lauf auf der Mini-Instanz (Zeiten von Hand)."""

import pytest

import ring_kern as K
import vkv_regeln as R
from conftest import FALSCHE_FOLGE, auftraege, eintraege, konfig_folge, uebergaben
from vkv_ring import SchutzRing

# ---------------------------------------------------------------------- Einheiten


def test_im_fenster():
    # s = 2, h = 3: die Container 3 und 4 dürfen, 5 nicht
    assert [R.im_fenster(k, 3, 2) for k in (3, 4, 5)] == [True, True, False]


@pytest.mark.parametrize("k,frei,erwartet", [(5, True, K.WEITER), (5, False, K.WEITER), (3, True, K.NIMM), (3, False, K.WARTE)])
def test_zugang_fenster_vier_faelle(k, frei, erwartet):
    assert R.zugang_fenster(k, 3, 2, frei) == erwartet


@pytest.mark.parametrize("k,frei,erwartet", [(5, True, K.WEITER), (5, False, K.WEITER), (3, True, K.NIMM), (3, False, K.WEITER)])
def test_zugang_nie_warten_dieselben_vier_faelle(k, frei, erwartet):
    assert R.zugang_nie_warten(k, 3, 2, frei, True) == erwartet


def test_zugang_nie_warten_am_block_ohne_fenster():
    assert R.zugang_nie_warten(99, 0, 2, True, False) == K.NIMM
    assert R.zugang_nie_warten(99, 0, 2, False, False) == K.WEITER


@pytest.mark.parametrize("k,frei,erwartet", [(5, True, K.FLAECHE), (5, False, K.FLAECHE), (3, True, K.NIMM), (3, False, K.FLAECHE)])
def test_zugang_flaeche(k, frei, erwartet):
    assert R.zugang_flaeche(k, 3, 2, frei) == erwartet


def test_nachruecken_kleinste_zulaessige_nummer():
    # zwei auf der Fläche, nur eines im Fenster
    assert R.naechster_auf_flaeche({7, 4}, 3, 2) == 4
    assert R.naechster_auf_flaeche({7, 6}, 3, 2) is None
    assert R.naechster_auf_flaeche({4, 3}, 3, 2) == 3
    assert R.naechster_auf_flaeche(set(), 3, 2) is None


def test_reservierung_ist_strenger_als_das_fenster():
    # s = 2, ein Platz belegt durch ein fertiges Fahrzeug (Container 2, noch nicht ausgefahren), h = 3, es kommt k = 4:
    # Die Fensterregel nimmt ihn (4 < 3 + 2, Platz frei); die Reservierung nicht: Danach bliebe 2 - 1 - 1 = 0 Platz für den fehlenden 3.
    assert R.zugang_fenster(4, 3, 2, True) == K.NIMM
    assert R.frei_nach_einfahrt(2, 1) == 0
    assert R.fehlende_fruehere(4, 3, set()) == 1
    assert R.zugang_reservierung(4, 3, 2, 1, set()) == K.WEITER
    # ist Container 3 da (er steht auf dem belegten Platz), fehlt keiner: nehmen
    assert R.zugang_reservierung(4, 3, 2, 1, {3}) == K.NIMM
    # kein Platz mehr: weiter, auch wenn nichts fehlt
    assert R.frei_nach_einfahrt(2, 2) == -1
    assert R.zugang_reservierung(3, 3, 2, 2, {4}) == K.WEITER


def test_reservierung_zaehlt_die_laufende_uebergabe_als_da():
    class Halter:
        def __init__(self):
            self.k = K.Konfig(q=1, b=1, n=2, s=2, je_bruecke=5)
            self.halter = [[0], []]
            br = K.Bruecke(0, uebergeben=3, in_uebergabe=0)
            self.bruecken = [br]

        def platz_ist_frei(self, station):
            return len(self.halter[station]) < self.k.s

    v = K.Fahrzeug(1, 0, container=4)
    assert R.Reservierung().zugang(Halter(), v, 0) == K.NIMM


def test_erkennen():
    # s = 2, h = 3, Wartende {4, 5}: 5 wird geräumt; mit der 3 unter ihnen nichts
    assert R.erkenne({4, 5}, 3, 2, False) == 5
    assert R.erkenne({3, 5}, 3, 2, False) is None
    assert R.erkenne({4, 5}, 3, 2, True) is None          # eine Übergabe läuft
    assert R.erkenne({5}, 3, 2, False) is None            # nur ein Wartender


def test_raeumzeit():
    assert [R.tau_ticks(t) for t in (0, 60, 180)] == [0, 18000, 54000]


def test_rueckkehr_vorrang():
    # beide wollen denselben Platz: der fällige Container 3 der Notfläche vor dem auf der Spur Wartenden
    assert R.rueckkehr({3, 4}, 3, 2, True) == ("not", 3)
    # ohne den fälligen: erst die Spur
    assert R.rueckkehr({4}, 3, 2, True) == ("spur",)
    # ohne Spur: die kleinste Nummer im Fenster
    assert R.rueckkehr({4, 5}, 3, 2, False) == ("not", 4)
    assert R.rueckkehr({5}, 3, 2, False) is None
    assert R.rueckkehr(set(), 3, 2, False) is None


def test_auftragsgrenze_l_gleich_s():
    regel = R.baue_regel("zulassung", 2)
    assert regel.grenze == 2 and R.baue_regel("zulassung", 2, grenze=3).grenze == 3


def test_baue_regel_kennt_jede_regel_und_keine_andere():
    for name in R.ALLE_REGELN:
        assert isinstance(R.baue_regel(name, 2), K.Regel)
    assert [R.baue_regel(n, 2).raeumt_plaetze for n in R.ALLE_REGELN].count(True) == 1      # nur das Auflösen
    with pytest.raises(ValueError):
        R.baue_regel("bankier", 2)
    with pytest.raises(ValueError):
        R.Aufloesen(-1)


# ---------------------------------------------------------------------- jede Regel auf der Mini-Instanz „falsche Reihenfolge“


def lauf(regel, tau_s=60, **kw):
    r = R.baue_regel(regel, 1, tau_s)
    sim = SchutzRing(konfig_folge(**kw), FALSCHE_FOLGE, r, protokoll=True)
    return sim, sim.laufe(), r


def test_warten_endet_im_stillstand():
    # Fahrzeug 1 nimmt bei 20 000 den einzigen Platz und wartet auf Container 0; Fahrzeug 0 kommt bei 121 000 und wartet auf der Spur.
    sim, e, _ = lauf("warten")
    assert (e.ausgang, e.uebergaben, e.ende_ticks) == (K.STILLSTAND, 0, 121000)
    assert eintraege(e.protokoll, "ankunft_platz", "ankunft_will")[-2:] == [(20000, "ankunft_platz", 1, 0), (121000, "ankunft_will", 0, 0)]


@pytest.mark.parametrize("regel", ["fenster", "nie_warten", "reservierung"])
def test_fenster_nie_warten_und_reservierung_fahren_sechs_runden(regel):
    # Fahrzeug 1 ist zu früh: bei 20 000, 40 000, ..., 120 000 fährt es weiter (eine Runde = 20 Zellen = 20 000).
    # Fahrzeug 0: Übergabe 121 000 bis 127 000, Brücke wieder bereit bei 127 000 + 3 000.
    # Fahrzeug 1 ist bei 140 000 wieder da, h = 1: Übergabe bis 146 000.
    sim, e, _ = lauf(regel)
    assert e.ausgang == K.FERTIG
    assert [t for t, *_ in eintraege(e.protokoll, "ankunft_vorbei")] == [20000 + 20000 * i for i in range(6)]
    assert e.runden == 6
    assert uebergaben(e.protokoll) == [(127000, 0, 0), (146000, 0, 1)]
    assert e.abschluesse == [130000, 149000] and sim.max_flaeche == 0


def test_bereitstellflaeche_rueckt_nach():
    # Fahrzeug 1 geht bei 20 000 auf die Fläche; nach Übergabe 0 (127 000) verlässt Fahrzeug 0 das System, Fahrzeug 1 rückt sofort nach
    # und wird bei 130 000 (Brücke bereit) übergeben.
    sim, e, _ = lauf("flaeche")
    assert eintraege(e.protokoll, "flaeche", "von_flaeche") == [(20000, "flaeche", 1, 0), (127000, "von_flaeche", 1, 0)]
    assert uebergaben(e.protokoll) == [(127000, 0, 0), (136000, 0, 1)]
    assert (e.runden, sim.max_flaeche, sim.max_flaeche_art) == (0, 1, {"flaeche": 1, "parkt": 0})


@pytest.mark.parametrize("tau", [0, 60])
def test_aufloesen_raeumt_und_holt_zurueck(tau):
    # Fahrzeug 1 nimmt bei 20 000 den Platz, blockiert und wird sofort geräumt; der Platz ist nach tau nutzbar (20 000 + 300 tau).
    sim, e, r = lauf("aufloesen", tau_s=tau)
    assert r.eingriffe == 1
    assert eintraege(e.protokoll, "geraeumt", "platz_nutzbar", "von_flaeche") == [
        (20000, "geraeumt", 1, 0), (20000 + 300 * tau, "platz_nutzbar", 0), (127000, "von_flaeche", 1, 0)]
    assert uebergaben(e.protokoll) == [(127000, 0, 0), (136000, 0, 1)] and sim.max_flaeche == 1


def test_aufloesen_mit_langer_raeumzeit_sperrt_den_platz():
    # tau = 600 s = 180 000 Ticks: gesperrt bis 200 000. Fahrzeug 0 muss ab 121 000 auf der Spur warten, bekommt den Platz bei 200 000
    # (Übergabe bis 206 000, Brücke bereit 209 000); Fahrzeug 1 kehrt bei 206 000 zurück und wird bis 215 000 übergeben.
    sim, e, r = lauf("aufloesen", tau_s=600)
    assert eintraege(e.protokoll, "ankunft_will", "platz", "von_flaeche") == [
        (121000, "ankunft_will", 0, 0), (200000, "platz", 0, 0), (206000, "von_flaeche", 1, 0)]
    assert uebergaben(e.protokoll) == [(206000, 0, 0), (215000, 0, 1)] and r.eingriffe == 1


def test_auftragsgrenze_parkt_und_fahrzeug_null_macht_beides():
    # L = s = 1: Fahrzeug 1 parkt sofort. Fahrzeug 0: Übergabe 121 000 bis 127 000, neuer Auftrag Container 1 von Block 2; danach ist nichts
    # mehr zu vergeben, das geparkte Fahrzeug verlässt das System. Fahrzeug 0 ist bei 139 000 am Block 2 (12 Zellen), Kran bis 151 000,
    # 8 Zellen zur Brücke, dort bei 159 000: Übergabe bis 165 000.
    sim, e, _ = lauf("zulassung")
    assert eintraege(e.protokoll, "auftrag")[1] == (0, "auftrag", 1, ("parkt",))
    assert eintraege(e.protokoll, "aufwecken") == [(127000, "aufwecken", 1, ("weg",))]
    assert uebergaben(e.protokoll) == [(127000, 0, 0), (165000, 0, 1)]
    assert (sim.max_flaeche, sim.max_flaeche_art) == (1, {"flaeche": 0, "parkt": 1})


def test_vorbeifahren_ohne_fenster_endet_in_der_kreisfahrt():
    # Fahrzeug 1 nimmt bei 20 000 den freien Platz (kein Fenster); Fahrzeug 0 findet ihn belegt und fährt für immer im Kreis.
    sim, e, _ = lauf("vorbei")
    assert (e.ausgang, e.uebergaben, e.geschlossen) == (K.KREISFAHRT, 0, (0,))
    assert [t for t, *_ in eintraege(e.protokoll, "ankunft_vorbei")][:3] == [121000, 141000, 161000]


# ---------------------------------------------------------------------- nie warten gegen Fensterregel: voller Platz am Block

# 1 Brücke, 1 Block (16 Zellen), 2 Fahrzeuge, 4 Container, s = 1. Container 2 braucht am Block lange (Kran allein 100 000).
VOLLER_BLOCK = auftraege(schiff=[[3000] * 4], allein=[[6000, 6000, 100000, 6000]], block=[[0] * 4])


def lauf_block(regel):
    sim = SchutzRing(K.Konfig(q=1, b=1, n=2, s=1, je_bruecke=4), VOLLER_BLOCK, R.baue_regel(regel, 1), protokoll=True)
    return sim.laufe()


def test_fensterregel_wartet_am_vollen_block():
    # Fahrzeug 1 kommt bei 52 000 an den Block, dessen Platz Fahrzeug 0 hält (Kran bis 146 000): Es wartet auf der Spur, rückt bei
    # 146 000 nach, Kran 15 000, 8 Zellen: bei 169 000 an der Brücke, Übergabe bis 175 000.
    e = lauf_block("fenster")
    assert eintraege(e.protokoll, "ankunft_will", "platz") == [(52000, "ankunft_will", 1, 1), (146000, "platz", 1, 1)]
    assert uebergaben(e.protokoll) == [(29000, 0, 0), (44000, 0, 1), (160000, 0, 2), (175000, 0, 3)] and e.runden == 0


def test_nie_warten_dreht_runden_am_vollen_block():
    # Fahrzeug 1 fährt bei 52 000 + 16 000 i (i = 0..5) weiter, bei 148 000 ist der Platz frei: Kran bis 163 000, bei 171 000 an der
    # Brücke, Übergabe bis 177 000.
    e = lauf_block("nie_warten")
    assert [t for t, *_ in eintraege(e.protokoll, "ankunft_vorbei")] == [52000 + 16000 * i for i in range(6)]
    assert uebergaben(e.protokoll) == [(29000, 0, 0), (44000, 0, 1), (160000, 0, 2), (177000, 0, 3)] and e.runden == 6
