"""Jede Zahl aus README und App-Text: gegen die vorgerechneten Dateien, gegen die Mini-Ringe oder neu gerechnet. Jeder Test nennt den
Satz, den er belegt. Die App-Zahlen, die aus Verdikten kommen, werden an handgesetzten Zeilen in `test_verdicts.py` geprüft."""

import ast
import json
import re
import subprocess
import sys

import pytest

import generate_precomputed
import ring_kern as K
import vkv_constants as C
import vkv_evaluation as E
import vkv_ring
import vkv_gegenbeispiele as G
import vkv_satz as SATZ
import vkv_zustand as Z
from conftest import ROOT

README = (ROOT / "README.md").read_text(encoding="utf-8")
FLACH = " ".join(README.split())
RING = json.loads((ROOT / "precomputed_sweep.json").read_text(encoding="utf-8"))
SUCHE = json.loads((ROOT / "precomputed_suche.json").read_text(encoding="utf-8"))
H7 = json.loads((ROOT / "precomputed_h7.json").read_text(encoding="utf-8"))


def zelle(s, n, variante, zellenlaenge=20):
    return RING["ring"][generate_precomputed.schluessel(zellenlaenge, s, n)][variante]


def raster(variante):
    return [zelle(s, n, variante) for s in C.PLATZZAHLEN for n in C.FLOTTEN]


def im_readme(text):
    assert " ".join(text.split()) in FLACH, text


def de(x, stellen=1):
    return E.zahl(x, stellen)


# ---------------------------------------------------------------------- feste Texte: App und README gleich


def test_zusage_und_gegenbeispiel_stehen_woertlich_in_der_readme():
    im_readme(f"> **{SATZ.zusage_kurz()}**")
    im_readme("**Gemeint sind die Zustände, die vom Startzustand dieser Demo aus erreichbar sind**")
    im_readme(f"**Startzustand (gehört zur Zusage):** {SATZ.STARTZUSTAND}")
    for text in (SATZ.START_GEGENBEISPIEL, SATZ.PARKHINWEIS, SATZ.HERKUNFT, SATZ.einordnung(), SATZ.literatur()):
        im_readme(text)
    for nummer, text in SATZ.VORAUSSETZUNGEN:
        im_readme(f"**{nummer}** {text}")
    for teil in SATZ.nicht_ausgesagt().split("; "):
        im_readme(teil.rstrip("."))


def test_annahmen_woertlich_und_keine_offene_marke():
    assert C.ANNAHMEN_MARKDOWN.strip() in README
    assert "{{" not in README and "TO" "DO" not in README


def test_daneben_text_zahlen_in_app_und_readme():
    mini = G.rechne("vorbei").zahlen
    assert (mini["zustaende"], mini["im_kaefig"], mini["kaefig_ab"], mini["tote_zustaende"]) == (197, 58, 2, 0)
    ring = {n: RING["ring"][generate_precomputed.schluessel(20, 2, n)] for n in C.FLOTTEN}
    z = E.daneben_zahlen(ring, mini)
    assert (z["ab_n"], z["nicht_fertig"], z["kreisfahrten"], z["laeufe"]) == (9, 600, 600, 100)
    assert zelle(2, 6, "vorbei")[K.KREISFAHRT] == 18
    app = SATZ.daneben_text(z)
    for stueck in ("von 58 der 197 Zustände", "nach 2 Schritten", "ab N = 9 in keinem gemessenen Lauf",
                   "alle 600 nicht beendeten Läufe sind ausweglose Kreisfahrten"):
        assert stueck in app.replace("\n", " ")
        im_readme(stueck)
    assert "(bei N = 6 sind es 18 von 100)" in app
    im_readme("(bei N = 6 sind es 18 von 100)")


# ---------------------------------------------------------------------- vollständige Suche


def test_suchtabelle_in_der_readme():
    namen = {"fenster": "Fensterregel", "nie_warten": "nie warten", "zulassung": "L = s", "flaeche": "Bereitstellfläche",
             "reservierung": "Reservierung", "aufloesen": "Erkennen und Auflösen"}
    for lesart, titel in (("aufschiebbar", "eigener, aufschiebbarer Schritt"), ("beim_einfahren", "steht beim Einfahren fest")):
        for v, name in namen.items():
            z = SUCHE["summe"][lesart][v]
            assert (z["mit_ohne_schritt"], z["mit_kaefig"]) == (0, 0), (lesart, v)
            assert z["vollstaendig"] > 250
            im_readme(f"| {titel} | {name} | {z['vollstaendig']} | {z['abgebrochen']} | 0 | 0 |")


def test_gegenkontrollen_der_suche_liefern_funde():
    s = SUCHE["summe"]["aufschiebbar"]
    assert s["gk_warten"]["mit_ohne_schritt"] == 94 and s["gk_l_plus_1"]["mit_ohne_schritt"] == 101
    assert (s["gk_vorbei"]["mit_ohne_schritt"], s["gk_vorbei"]["nur_kaefig"]) == (0, 86)
    assert s["gk_beliebige_folge"]["mit_ohne_schritt"] == 101 and s["gk_beliebige_folge"]["mit_kaefig"] == 172
    spaet = SUCHE["summe"]["beim_einfahren"]["gk_vorbei"]
    assert (spaet["mit_ohne_schritt"], spaet["nur_kaefig"]) == (0, 94)
    assert SUCHE["meta"]["grenze"] == 120_000


# ---------------------------------------------------------------------- Läufe unter den Regeln


def test_preisraster_alle_schutzfassungen_zu_ende_warten_steht():
    for variante in C.PREIS_VARIANTEN:
        assert sum(z[K.FERTIG] for z in raster(variante)) == 2800 == sum(z["laeufe"] for z in raster(variante))
    assert sum(z[K.STILLSTAND] for z in raster("warten")) == 2151
    assert sum(z[K.KREISFAHRT] + z[K.ABBRUCH] for z in raster("warten")) == 0
    vorbei = raster("vorbei")
    assert sum(z[K.KREISFAHRT] for z in vorbei) == 2227 and sum(z[K.STILLSTAND] + z[K.ABBRUCH] for z in vorbei) == 0
    im_readme("alle 2 800 Läufe je Fassung zu Ende; „auf der Spur warten“: 2 151 von 2 800 im Stillstand")
    im_readme("2 227 von 2 800 Läufen ohne Ende, alle als ausweglose Kreisfahrt, kein Stillstand, kein Abbruch")
    assert E.zellen(20) == 34 and max(C.FLOTTEN) < 34


def test_jede_flotte_h7():
    for variante in ("fenster", "nie_warten", "zulassung", "flaeche", "reservierung"):
        z = H7["summe"][variante]
        assert z["laeufe"] == 16_400
    fertig = sum(z["fertig"] for z in H7["summe"].values())
    gesamt = sum(z["laeufe"] for z in H7["summe"].values())
    still = sum(z["stillstand"] for z in H7["summe"].values())
    kreis = sum(z["kreisfahrt"] for z in H7["summe"].values())
    abbruch = sum(z["abbruch"] for z in H7["summe"].values())
    assert gesamt == 82_000 and fertig + still + kreis + abbruch == gesamt
    im_readme(f"{E.zahl(fertig, 0)} von {E.zahl(gesamt, 0)} Läufen zu Ende; {E.zahl(still, 0)} Stillstände, "
              f"{E.zahl(kreis, 0)} Kreisfahrten, {E.zahl(abbruch, 0)} Abbrüche ohne Befund")


def test_ring_zu_kurz():
    werte = [(n, zelle(2, n, "fenster", 40)) for n in C.RING_KURZ_N]
    assert [z[K.STILLSTAND] for _, z in werte] == [0, 0, 97, 100]
    assert all(z["spur_voll"] == z[K.STILLSTAND] and z[K.KREISFAHRT] == z[K.ABBRUCH] == 0 for _, z in werte)
    assert E.zellen(40) == 18
    im_readme("Stillstände bei N = 17 / 18 / 21 / 24: 0 / 0 / 97 / 100 von 100, alle mit 18 von 18 Zellen belegt")


# ---------------------------------------------------------------------- Preise


@pytest.mark.parametrize("s,flotten", [(2, (6, 12, 18, 24)), (1, (6, 12, 24))])
def test_preise_in_der_readme(s, flotten):
    for variante in ("fenster", "nie_warten", "zulassung", "flaeche", "aufloesen60"):
        im_readme(" / ".join(de(zelle(s, n, variante)["verlust"]) for n in flotten) + " %")
    for variante in ("flaeche", "aufloesen60") + (("zulassung",) if s == 2 else ()):
        werte = " / ".join(str(zelle(s, n, variante)["max_flaeche"]) for n in flotten)
        im_readme(f"bis {werte}")


def test_fenster_schlaegt_l_gleich_s_in_jedem_auftragssatz():
    for n in (12, 18, 24):
        assert E.paar(zelle(2, n, "fenster")["raten"], zelle(2, n, "zulassung")["raten"]) == (100, 0, 100)
    im_readme("Bei N = 12, 18 und 24 hat die Fensterregel in jedem der 100 Auftragssätze mehr Durchsatz")


def test_einzelne_laeufe_schneller_als_ohne_grenze():
    kleinster = min(z["verlust_min"] for name, je in RING["ring"].items() if name.startswith("z20") for z in je.values()
                    if z["verlust_min"] is not None)
    assert de(-kleinster) == "6,4"
    im_readme("im Raster bis 6,4 %")


def vorsprung(s, n, variante):
    return zelle(s, n, "fenster")["verlust"] - zelle(s, n, variante)["verlust"]


def test_aufloesen_ist_nicht_allgemein_besser():
    ab9 = [vorsprung(1, n, "aufloesen60") for n in C.FLOTTEN if n >= 9]
    assert all(x > 0 for x in ab9) and (de(min(ab9)), de(max(ab9))) == ("1,8", "19,6")
    assert de(-vorsprung(1, 6, "aufloesen60")) == "1,0"
    assert [n for n in C.FLOTTEN if vorsprung(2, n, "aufloesen60") > 0.05] == [18, 21, 24]
    assert [de(vorsprung(2, n, "aufloesen60")) for n in (18, 21, 24)] == ["0,4", "2,9", "5,8"]
    assert [de(-vorsprung(2, n, "aufloesen60")) for n in (12, 15)] == ["0,6", "1,1"]
    assert vorsprung(3, 24, "aufloesen60") < 0 and vorsprung(4, 24, "aufloesen60") < 0
    assert all(round(vorsprung(s, n, "aufloesen60"), 1) <= 0.1 for s in (3, 4) for n in C.FLOTTEN)
    assert [n for n in C.FLOTTEN if vorsprung(2, n, "aufloesen180") > 0] == [24] and de(vorsprung(2, 24, "aufloesen180")) == "0,1"
    assert [n for n in C.FLOTTEN if vorsprung(3, n, "aufloesen180") > 0] == []
    for satz in ("s = 1: kleiner ab N = 9 (um 1,8 bis 19,6 Punkte), bei N = 6 um 1,0 größer",
                 "s = 2: kleiner nur bei N = 18, 21, 24 (um 0,4 / 2,9 / 5,8 Punkte), bei N = 12 und 15 um 0,6 und 1,1 größer",
                 "s = 3 und 4: in keiner Flotte um mehr als 0,1 Punkte kleiner, bei N = 24 größer",
                 "Mit τ = 180 s bei 2 Plätzen nur bei N = 24 kleiner (um 0,1), bei 3 Plätzen nirgends"):
        im_readme(satz)


def test_gepaarte_zaehlungen_eingriffe_und_runden():
    mehr = [E.paar(zelle(2, n, "aufloesen60")["raten"], zelle(2, n, "fenster")["raten"])[0] for n in (12, 18, 24)]
    assert mehr == [41, 58, 97]
    im_readme("bei N = 12 / 18 / 24 in 41 / 58 / 97 von 100 Auftragssätzen")
    eingriffe = [zelle(1, n, "aufloesen60")["eingriffe_je_100"] for n in C.FLOTTEN]
    assert de(eingriffe[0]) == "4,0" and de(eingriffe[-1]) == "22,5" and eingriffe == sorted(eingriffe)
    assert de(zelle(2, 24, "aufloesen60")["eingriffe_je_100"]) == "9,0"
    im_readme("s = 1 von 4,0 (N = 6) bis 22,5 (N = 24); s = 2, N = 24: 9,0")
    assert de(zelle(2, 24, "fenster")["runden_je_container"], 2) == "1,92"
    assert de(zelle(2, 24, "nie_warten")["runden_je_container"], 2) == "3,98"
    assert zelle(2, 24, "flaeche")["runden_je_container"] == 0 == zelle(2, 24, "aufloesen60")["runden_je_container"]
    im_readme("Fensterregel 1,92, „nie warten“ 3,98, Bereitstellfläche und Auflösen 0")


def test_keine_echte_wahl():
    ganz = {(s, n): RING["ring"][generate_precomputed.schluessel(20, s, n)] for s in C.PLATZZAHLEN for n in C.FLOTTEN}
    vorn = E.vorsprung_zellen(ganz, E.VORSPRUNG_VARIANTEN)
    assert vorn == {(1, n): "flaeche" for n in (9, 12, 15, 18, 24)} and len(ganz) == 28
    im_readme("nur die Bereitstellfläche, in 5 Zellen (alle mit 1 Platz)")


def test_reservierung_bringt_fast_nichts():
    ganz = {(s, n): RING["ring"][generate_precomputed.schluessel(20, s, n)] for s in C.PLATZZAHLEN for n in C.FLOTTEN}
    groesster, gleich, alle = E.reservierung_gegen_fenster(ganz)
    assert (de(groesster, 2), gleich, alle) == ("0,21", 16, 28)
    im_readme("höchstens 0,21 Punkte Unterschied im mittleren Verlust (28 Zellen); in 16 Zellen sind alle 100 Läufe auf den Tick gleich")


def test_kleine_flotte_gleicher_durchsatz_aber_nicht_dieselben_fertigzeiten():
    fenster = zelle(2, 6, "fenster")["raten"]
    for variante in ("zulassung", "flaeche", "aufloesen60"):
        assert E.paar(zelle(2, 6, variante)["raten"], fenster) == (0, 100, 100), variante
    assert RING["presets_erfuellt"]["Kleine Flotte: gleich"] == 12
    assert zelle(2, 6, "zulassung")["wie_fenster"] == 12
    assert zelle(2, 6, "flaeche")["wie_fenster"] > 90 and zelle(2, 6, "aufloesen60")["wie_fenster"] > 90
    im_readme("in 100 von 100 Auftragssätzen denselben Durchsatz; alle Fertigzeiten sind aber nur in 12 Auftragssätzen bei allen "
              "vieren gleich")


# ---------------------------------------------------------------------- Gegenbeispiele


def test_gegenbeispiele_schrittzahlen():
    schritte = {name: G.rechne(name).zahlen["schritte"] for name in G.MIT_TOTEM_ZUSTAND}
    assert schritte == {"warten": 9, "l_plus_1": 9, "ladefolge": 5, "n_gleich_z": 18}
    for satz in ("ohne Schritt nach 9 Schritten", "L = s + 1: ebenso nach 9", "nach 5 Schritten", "nach 18 Schritten"):
        im_readme(satz)
    f = G.fall("n_gleich_z")
    assert (f.zellen, f.q, f.b, f.plaetze, f.fahrzeuge) == (4, 2, 1, 1, 4)


def test_eine_bruecke_bei_n_gleich_z_ohne_fund():
    for bloecke in ((2,), (1, 2)):
        r = Z.pruefe_fall(Z.fall("fenster", 4, (0,), bloecke, 1, 3, 4), 20_000)
        assert r["vollstaendig"] and (r["ohne_schritt"], r["kaefig"]) == (0, 0)
    im_readme("mit nur einer Brücke (1 oder 2 Blöcke, 1 Platz, 4 Fahrzeuge, Fensterregel)")


# ---------------------------------------------------------------------- Presets


PRESET_ZAHLEN = {"Fensterregel: dieser Lauf endet": 100, "L = s: hoher Preis": 100, "Große Flotte: räumen statt abweisen": 97,
                 "Ein Warteplatz: die Fläche zählt": 98, "Kleine Flotte: gleich": 12, "Der Ring ist zu kurz": 100}


def test_preset_tabelle():
    assert RING["presets_erfuellt"] == PRESET_ZAHLEN
    for name, wert in PRESET_ZAHLEN.items():
        zeile = next(z for z in README.splitlines() if z.startswith(f"| {name} |"))
        assert re.search(rf"\| {wert}( \(|\s*\|)", zeile), zeile


@pytest.mark.parametrize("name", ["Große Flotte: räumen statt abweisen", "Ein Warteplatz: die Fläche zählt"])
def test_preset_haeufigkeit_nachgerechnet(name):
    assert E.preset_zaehlung(name) == PRESET_ZAHLEN[name]


def test_preset_hilfetext_kleine_flotte_das_fenster_greift_in_diesem_lauf_nie():
    s = E.Settings(**C.PRESETS["Kleine Flotte: gleich"])
    sim, e, _ = E.rechne(s, protokoll=True)
    assert e.runden == 0 and e.abschluesse == E.rechne(E.Settings(**{**C.PRESETS["Kleine Flotte: gleich"], "regel": "warten"}))[1].abschluesse
    assert "Hier greift das Fenster in diesem Lauf nie" in C.PRESET_HELP["Kleine Flotte: gleich"]


def test_auftragsgrenze_hoechstens_drei_s_fahrzeuge_arbeiten():
    for s in C.PLATZZAHLEN:
        _, e, _ = E.rechne(E.Settings(regel="zulassung", n=24, s=s))
        assert e.max_unterwegs <= s


# ---------------------------------------------------------------------- Methodik


def test_das_zeitlose_modell_benutzt_weder_regeln_noch_zeitkern():
    """README: „Zeitloses Modell (vkv_zustand.py, ohne Code aus den Regeln und dem Zeitlauf)“."""
    for name in ("vkv_zustand.py", "ring_zustand.py"):
        baum = ast.parse((ROOT / name).read_text(encoding="utf-8"))
        importiert = {a.name for k in ast.walk(baum) if isinstance(k, ast.Import) for a in k.names}
        importiert |= {k.module for k in ast.walk(baum) if isinstance(k, ast.ImportFrom)}
        assert not importiert & {"ring_kern", "vkv_regeln", "vkl_regeln", "vkv_ring"}, (name, importiert)


def test_der_regelpruefer_benutzt_die_regeln_nicht():
    quelle = (ROOT / "vkv_pruefer.py").read_text(encoding="utf-8")
    assert "import vkv_regeln" not in quelle and "from vkv_regeln" not in quelle


@pytest.mark.parametrize("regel", ["fenster", "nie_warten", "zulassung", "flaeche", "reservierung", "aufloesen"])
def test_bei_den_schutzregeln_faellt_nie_eine_bruecke_zu(regel):
    """ANNAHMEN: Der Nachweis der ausweglosen Kreisfahrt kann bei Regeln mit Fenster nicht anschlagen und gilt beim Auflösen nicht."""
    for n, s, seed in ((24, 1, 3), (24, 2, 4), (18, 4, 5)):
        sim, e, _ = E.rechne(E.Settings(regel=regel, n=n, s=s, seed=seed))
        assert e.zu_ticks is None and sim.geschlossene_bruecken() == () and e.ausgang == K.FERTIG


# ---------------------------------------------------------------------- Testzahl und Dateien


def test_parkflaeche_ist_eine_spitze_wenn_nur_noch_eine_bruecke_vergibt(monkeypatch):
    groesste = {}
    parke = vkv_ring.SchutzRing.parke

    def gemerkt(ring, fahrzeug):
        parke(ring, fahrzeug)
        offen = len(ring.offene_bruecken())
        groesste[offen] = max(groesste.get(offen, 0), len(ring.geparkt))

    monkeypatch.setattr(vkv_ring.SchutzRing, "parke", gemerkt)
    for seed in C.MESS_SEEDS[:20]:
        E.rechne(E.Settings(regel="zulassung", n=12, s=2, tau=0, seed=seed))
    assert (groesste[3], groesste[1]) == (6, 10)      # N - 3s und N - s
    im_readme("(N = 12, s = 2: 6 statt 10)")


def test_parkflaeche_von_l_gleich_s_bei_einem_platz():
    assert [zelle(1, n, "zulassung")["max_geparkt"] for n in (6, 12, 24)] == [5, 11, 23]
    im_readme("L = s 41,5 / 55,4 / 59,8 % (Parkfläche bis 5 / 11 / 23)")


def test_testzahl_in_der_readme():
    lauf = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", str(ROOT / "tests")],
                          capture_output=True, text=True, cwd=ROOT, timeout=300)
    anzahl = int(re.search(r"(\d+) tests? collected", lauf.stdout).group(1))
    assert f"{anzahl} Tests. Gebaut mit" in README, anzahl


def test_dateistruktur_nennt_jede_datei():
    for pfad in ROOT.glob("*.py"):
        assert f"`{pfad.name}`" in README, pfad.name
    for pfad in ROOT.glob("*.json"):
        assert f"`{pfad.name}`" in README, pfad.name


def test_vergleichsumfang_der_zweiten_umsetzung_passt_zum_raster():
    """30 600 Läufe = 306 Zellen zu 100 Seeds: 9 Fassungen x (28 Zellen auf 20 m + 4 auf dem kurzen Ring + 10 m und 40 m mit je 1)."""
    assert 9 * (28 + 4 + 2) == 306 and 306 * 100 == 30_600
    im_readme("Über 306 Zellen")
    im_readme("30 600 Läufe")
