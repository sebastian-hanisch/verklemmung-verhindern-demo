"""Vorgerechnete Dateien: vollständig, in sich stimmig und an Stichproben neu nachgerechnet.

Nicht alles wird neu gerechnet: je Rasterzelle der Preisdatei der erste Lauf, zwei ganze Zellen über alle 100 Seeds; aus der Suche alle
kleinen Fälle bis zu einer Zustandsgrenze in Stichproben; aus der H7-Datei einzelne Zellen. Gleitkommazahlen (Durchsatz, Verlust)
entstehen aus ganzen Ticks mit wenigen Grundrechenarten; verglichen wird mit enger relativer Toleranz."""

import json

import pytest

import generate_h7
import generate_precomputed
import generate_suche
import ring_kern as K
import vkv_constants as C
import vkv_evaluation as E
from conftest import ROOT

PREIS = json.loads((ROOT / "precomputed_sweep.json").read_text(encoding="utf-8"))
SUCHE = json.loads((ROOT / "precomputed_suche.json").read_text(encoding="utf-8"))
H7 = json.loads((ROOT / "precomputed_h7.json").read_text(encoding="utf-8"))
GRUPPEN = {generate_precomputed.schluessel(z, s, n): (z, s, n, v) for z, s, n, v in generate_precomputed.gruppen()}


def test_preisraster_vollstaendig():
    assert set(PREIS["ring"]) == set(GRUPPEN)
    for name, (_, _, _, varianten) in GRUPPEN.items():
        assert set(PREIS["ring"][name]) == set(varianten)
        for zelle in PREIS["ring"][name].values():
            assert zelle["laeufe"] == 100 == len(zelle["raten"])
            assert sum(zelle[k] for k in (K.FERTIG, K.STILLSTAND, K.KREISFAHRT, K.ABBRUCH)) == 100
    assert PREIS["meta"]["zellen"] == sum(len(v) for v in PREIS["ring"].values())
    assert PREIS["meta"]["laeufe"] == 100 * PREIS["meta"]["zellen"]
    assert set(PREIS["presets_erfuellt"]) == set(C.PRESETS)


def test_keine_spalte_aus_lauter_nullen_und_keine_zwei_gleichen_spalten():
    """Eine Nullspalte oder zwei identische Spalten heißen zuerst: toter Zweig."""
    zellen = [je for name, je in PREIS["ring"].items() if name.startswith("z20|")]

    def spalte(variante, feld):
        return [je[variante][feld] for je in zellen]

    for variante in ("aufloesen0", "aufloesen60", "aufloesen180"):
        assert sum(spalte(variante, "eingriffe")) > 0 and max(spalte(variante, "max_bereitstell_not")) > 0
    assert max(spalte("flaeche", "max_bereitstell_not")) > 0 and max(spalte("zulassung", "max_geparkt")) > 0
    for variante in ("fenster", "nie_warten", "reservierung", "vorbei"):
        assert sum(spalte(variante, "runden_je_container")) > 0
    for variante in ("warten", "zulassung", "flaeche", "aufloesen0", "aufloesen60", "aufloesen180"):
        assert sum(spalte(variante, "runden_je_container")) == 0       # diese Regeln fahren nie vorbei
    for variante in ("warten", "fenster", "nie_warten", "reservierung", "vorbei"):
        assert max(spalte(variante, "max_flaeche")) == 0                # diese Regeln benutzen keine Fläche
    spalten = {v: json.dumps([[je[v]["raten"], je[v]["max_flaeche"], je[v]["eingriffe"]] for je in zellen]) for v in C.VARIANTEN}
    doppelt = [(a, b) for i, a in enumerate(C.VARIANTEN) for b in C.VARIANTEN[i + 1:] if spalten[a] == spalten[b]]
    assert doppelt == []


@pytest.mark.parametrize("name", sorted(GRUPPEN)[::3])
def test_erster_lauf_jeder_dritten_zelle_nachgerechnet(name):
    zellenlaenge, s, n, varianten = GRUPPEN[name]
    for variante in varianten:
        regel, tau = C.VARIANTE[variante]
        neu = E.kennzahlen(E.Settings(regel=regel, n=n, s=s, tau=tau, zelle=zellenlaenge, seed=C.MESS_SEEDS[0]))
        alt = PREIS["ring"][name][variante]["erster_lauf"]
        for feld, wert in alt.items():
            assert neu[feld] == (pytest.approx(wert, rel=1e-9) if isinstance(wert, float) else wert), (variante, feld)
        assert PREIS["ring"][name][variante]["raten"][0] == (None if neu["rate"] is None else pytest.approx(neu["rate"], rel=1e-9))


@pytest.mark.parametrize("name,variante", [("z20|s1|n24", "aufloesen60"), ("z20|s2|n18", "reservierung")])
def test_ganze_zelle_nachgerechnet(name, variante):
    zellenlaenge, s, n, _ = GRUPPEN[name]
    neu = E.raster_gruppe(n, s, zellenlaenge, varianten=(variante,))[variante]
    alt = PREIS["ring"][name][variante]
    for feld in (K.FERTIG, K.STILLSTAND, K.KREISFAHRT, K.ABBRUCH, "max_flaeche", "eingriffe", "wie_fenster"):
        assert neu[feld] == alt[feld], feld
    for feld in ("verlust", "verlust_min", "verlust_max", "runden_je_container", "referenz_rate"):
        assert neu[feld] == pytest.approx(alt[feld], rel=1e-9), feld


def test_suche_vollstaendig_und_summen_stimmen():
    faelle = generate_suche.faelle()
    assert [tuple(z[:6]) for z in SUCHE["faelle"]] == faelle
    assert SUCHE["meta"]["faelle"] == len(faelle) and SUCHE["meta"]["grenze"] == generate_suche.GRENZE
    assert generate_suche.zusammenfassung(SUCHE["faelle"]) == SUCHE["summe"]
    assert SUCHE["meta"]["vollstaendig"] == sum(z[6] is not None for z in SUCHE["faelle"])


def test_suche_stichprobe_nachgerechnet():
    klein = [z for z in SUCHE["faelle"] if z[6] is not None and z[6] <= 1_500]
    stichprobe = klein[::23]
    assert len(stichprobe) > 40
    for zeile in stichprobe:
        assert generate_suche.rechne_fall(tuple(zeile[:6])) == zeile


def test_h7_datei_vollstaendig_und_stichprobe():
    zellen = [tuple(z[:4]) for z in H7["zellen"]]
    assert zellen == generate_h7.aufgaben()
    assert generate_h7.summe(H7["zellen"]) == H7["summe"] and all(sum(z[4:]) == 100 for z in H7["zellen"])
    for zeile in (H7["zellen"][11], H7["zellen"][-1]):
        assert generate_h7.zaehle(tuple(zeile[:4])) == zeile[4:]
