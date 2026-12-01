"""Abbildungen: gesperrte Achsen, Legende über dem Diagramm, Kategorienachse, Zustand zu einem Zeitpunkt aus dem Protokoll."""

import ring_kern as K
import vkv_evaluation as E
import vkv_gegenbeispiele as G
import vkv_regeln as R
import vkv_visualization as V
from conftest import FALSCHE_FOLGE, konfig_folge
from vkv_ring import SchutzRing


def gesperrt(fig):
    return all(a.fixedrange for a in fig.select_xaxes()) and all(a.fixedrange for a in fig.select_yaxes())


def mini_lauf(tau=600):
    sim = SchutzRing(konfig_folge(), FALSCHE_FOLGE, R.Aufloesen(tau), protokoll=True)
    e = sim.laufe()
    return sim, e


def test_zustand_zu_zeitpunkten_auf_der_mini_instanz():
    # Auflösen mit 600 s Räumzeit: bei 20 000 geräumt, Platz bis 200 000 gesperrt, Fahrzeug 0 wartet ab 121 000 auf der Spur
    sim, e = mini_lauf()
    fz, uebergeben, sperre = V.zustand_bei(e.protokoll, 150_000, 2, 1, 2)
    assert fz[1]["ort"] == ("flaeche", 0) and fz[1]["geraeumt"] and sperre == [1, 0, 0] and uebergeben == [0]
    assert fz[0]["ort"] == ("zelle", 0) and fz[0]["status"] == "wartet auf der Spur auf einen Platz"
    fz, uebergeben, sperre = V.zustand_bei(e.protokoll, 200_000, 2, 1, 2)
    assert sperre == [0, 0, 0] and fz[0]["ort"] == ("platz", 0)
    fz, uebergeben, sperre = V.zustand_bei(e.protokoll, e.ende_ticks, 2, 1, 2)
    assert uebergeben == [2] and not fz[1]["geraeumt"] and all(v["ort"][0] == "weg" for v in fz)
    assert len(V.eingriffe_bis(e.protokoll, 19_999)) == 0 and len(V.eingriffe_bis(e.protokoll, 20_000)) == 1


def test_zustand_stimmt_am_ende_mit_dem_simulator_ueberein():
    for regel in ("fenster", "flaeche", "aufloesen", "zulassung"):
        s = E.Settings(regel=regel, n=24, zelle=40, seed=3)
        sim, e, _ = E.rechne(s, protokoll=True)
        fz, uebergeben, sperre = V.zustand_bei(e.protokoll, e.ende_ticks, 24, 3, 4)
        assert uebergeben == [b.uebergeben for b in sim.bruecken]
        for v, o in zip(sim.fahrzeuge, fz):
            if v.zelle is not None:
                assert o["ort"] == ("zelle", v.zelle)
            elif v.platz is not None:
                assert o["ort"] == ("platz", v.platz)
            elif v.zustand == "flaeche":
                assert o["ort"][0] == "flaeche"
        assert sperre == [h.count(None) for h in sim.halter]


def test_ring_bild_mit_flaeche_und_sperre():
    sim, e = mini_lauf()
    fz, uebergeben, sperre = V.zustand_bei(e.protokoll, 150_000, 2, 1, 2)
    fig = V.build_ring(sim.geo, 1, 2, 1, fz, uebergeben, sperre, titel="t")
    namen = [t.name for t in fig.data if t.name]
    assert "gesperrter Platz" in namen and "geräumt (Notfläche)" in namen
    assert gesperrt(fig) and fig.layout.legend.yref == "container" and fig.layout.legend.yanchor == "top"
    rauten = [t for t in fig.data if t.name == "geräumt (Notfläche)"][0]
    assert list(rauten.marker.symbol) == ["diamond"]


def test_mini_ring_mit_zwei_bruecken_und_flaeche():
    for name in G.FAELLE:
        bsp = G.rechne(name)
        fig = V.build_mini(bsp.fall, bsp.weg[-1], bsp.ende_moeglich[-1])
        assert gesperrt(fig)
        fahrzeuge = [t for t in fig.data if t.mode == "markers+text"]
        im_system = sum(1 for v in bsp.weg[-1][0] if v[0] < 4)
        assert sum(len(t.x) for t in fahrzeuge) == im_system


def test_linien_mit_kategorienachse_und_legende_oben():
    fig = V.build_linien([("fenster", [1.0, None]), ("aufloesen60", [2.0, 3.0])], (6, 12), "Verlust in %")
    assert fig.layout.xaxis.type == "category" and gesperrt(fig)
    assert fig.layout.legend.yref == "container" and fig.layout.margin.t >= 90
    assert [t.name for t in fig.data] == ["Fenster", "Auflösen, τ = 60 s"] and list(fig.data[0].x) == ["6", "12"]
    assert len(fig.layout.yaxis.title.text) <= 20 and K.FERTIG == "fertig"
