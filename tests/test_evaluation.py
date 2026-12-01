"""Auswertung: Zusammenfassung einer Rasterzelle, gepaarte Zählung, Vergleichsring, Prüfung des gezeigten Laufs."""

from dataclasses import replace

import pytest

import ring_kern as K
import vkv_constants as C
import vkv_evaluation as E
import vkv_gegenbeispiele as G


def zeile(ausgang=K.FERTIG, rate=90.0, abschluesse=(1, 2), flaeche=0, eingriffe=0, belegt=0):
    return {"ausgang": ausgang, "rate": rate if ausgang == K.FERTIG else None, "abschluesse": abschluesse, "max_flaeche": flaeche,
            "max_bereitstell_not": flaeche, "max_geparkt": 0, "eingriffe": eingriffe, "eingriffe_je_100": eingriffe / 3,
            "runden_je_container": 1.0, "belegte_zellen": belegt, "zellen": 34}


def test_zelle_von_hand_abbrueche_zaehlen_fuer_sich():
    zeilen = [zeile(rate=90.0, flaeche=2, eingriffe=3), zeile(rate=110.0, abschluesse=(1, 3)), zeile(K.STILLSTAND, belegt=34),
              zeile(K.ABBRUCH)]
    z = E.fasse_zusammen(zeilen, [100.0] * 4, [zeile()] * 4)
    assert (z[K.FERTIG], z[K.STILLSTAND], z[K.KREISFAHRT], z[K.ABBRUCH], E.nicht_fertig(z)) == (2, 1, 0, 1, 2)
    # Verlust nur über die beendeten Läufe: 10 % und -10 %
    assert z["verlust"] == pytest.approx(0.0) and (z["verlust_min"], z["verlust_max"]) == pytest.approx((-10.0, 10.0))
    assert z["raten"] == [90.0, 110.0, None, None] and z["max_flaeche"] == 2 and z["eingriffe"] == 3
    assert z["wie_fenster"] == 3 and z["spur_voll"] == 1


def test_gepaart_nur_wo_beide_zu_ende_kamen():
    assert E.paar([2.0, 1.0, None, 3.0], [1.0, 1.0, 5.0, None]) == (1, 1, 2)


def test_vergleichsring_hat_keine_grenze_und_dieselben_auftraege():
    s = E.Settings(regel="aufloesen", n=24, s=1, tau=180, seed=7)
    ref = E.ohne_kapazitaet(s)
    assert (ref.regel, ref.s, ref.tau, ref.spur_begrenzt, ref.n, ref.seed) == ("warten", K.UNBEGRENZT, 0, False, 24, 7)
    assert E.auftraege(ref) == E.auftraege(s)
    assert E.kennzahlen(ref)["ausgang"] == K.FERTIG


@pytest.mark.parametrize("regel", list(C.REGEL_NAMEN))
def test_gezeigter_lauf_wird_geprueft(regel):
    a = E.analyse(E.Settings(regel=regel, n=18, seed=15))
    assert a.verletzungen == [] and a.referenz_rate > 0
    assert (a.rate is None) == (a.ergebnis.ausgang != K.FERTIG)


def test_verletzungen_erreichen_die_app(monkeypatch):
    """Wird eine falsche Regel untergeschoben, steht die Verletzung in der Analyse (die App zeigt sie als Fehler)."""
    import vkv_regeln as R
    echte = R.baue_regel
    monkeypatch.setattr(R, "baue_regel", lambda name, s, tau_s=60, grenze=None: echte("fenster", s) if name == "aufloesen" else
                        echte(name, s, tau_s, grenze))
    a = E.analyse(E.Settings(regel="aufloesen", n=18, seed=15))
    assert a.verletzungen


def test_vergleich_ueber_zwanzig_seeds():
    s = E.Settings(n=6, s=2)
    je = E.vergleich_seeds(s, seeds=C.VERGLEICH_SEEDS[:3])
    assert set(je) == set(C.REGEL_NAMEN) and all(z["laeufe"] == 3 for z in je.values())
    assert je["fenster"]["wie_fenster"] == 3


def test_raster_gruppe_gegen_einzellaeufe():
    seeds = C.MESS_SEEDS[:2]
    z = E.raster_gruppe(9, 1, varianten=("fenster", "aufloesen60"), seeds=seeds)
    einzeln = [E.kennzahlen(E.Settings(regel="aufloesen", n=9, s=1, tau=60, seed=x))["rate"] for x in seeds]
    assert z["aufloesen60"]["raten"] == einzeln and z["fenster"]["wie_fenster"] == 2
    assert z["aufloesen60"]["erster_lauf"]["seed"] == seeds[0]


def test_preset_befund_nutzt_den_gewuenschten_seed():
    a = E.preset_befund("Der Ring ist zu kurz", 35)
    b = E.preset_befund("Der Ring ist zu kurz", 1000)
    assert a["zellen"] == b["zellen"] == 18
    assert E.preset_befund("Der Ring ist zu kurz") == a


@pytest.mark.parametrize("name", list(G.FAELLE))
def test_gegenbeispiele_rechnen(name):
    b = G.rechne(name)
    assert len(b.texte) == len(b.weg) - 1 == len(b.ende_moeglich) - 1
    assert len(G.schrittfolge(b)) == len(b.weg)
    assert b.zahlen["ohne_schritt"] == (name in G.MIT_TOTEM_ZUSTAND)


def test_bild_zustaende_erfuellen_ihr_praedikat():
    f, zustaende = G.bild_zustaende()
    assert len(zustaende) == 3 and all(z is not None and p(f, z) for z, p in zip(zustaende, G.BILD_PRAEDIKATE))
    # sie sind vom Start aus erreichbar, und keiner ist ohne möglichen Schritt
    from vkv_zustand import nachfolger
    assert all(list(nachfolger(f, z)) for z in zustaende)
    assert replace(f, plaetze=f.plaetze) == f
