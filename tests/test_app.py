"""AppTest: Standard, jedes Preset mit seinem Kriterium, jeder Regler an Minimum und Maximum, Worst Case, Experimente, die
angezeigte Fassung der Zusage und die Achsentypen."""

import json
import os

import pytest
from streamlit.testing.v1 import AppTest

import vkv_constants as C
import vkv_evaluation as E
import vkv_gegenbeispiele as G
import vkv_satz as SATZ
from conftest import ROOT
from test_satz import zu_weit

APP = str(ROOT / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def start(params=None) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in (params or {}).items():
        at.query_params[k] = v
    at.run()
    pruefe(at)
    return at


def pruefe(at):
    assert not at.exception, [str(e.value) for e in at.exception]
    assert not [e.value for e in at.error if "Verletzungen im gezeigten Lauf" in e.value]


def metriken(at):
    return {m.label: m.value for m in at.metric}


def verdikte(at):
    return [el.value for art in (at.success, at.info, at.warning, at.error) for el in art]


def alle_texte(at):
    return verdikte(at) + [m.value for m in at.markdown] + [c.value for c in at.caption]


def regeltabelle(at):
    """Die Tabelle „Derselbe Zufalls-Seed unter allen Regeln“ als {Regelname: Zeile}."""
    for tabelle in at.dataframe:
        df = tabelle.value
        if "Fertigzeiten wie gezeigter Lauf" in df.columns:
            return {z["Regel"]: z for z in df.to_dict("records")}
    raise AssertionError("Tabelle aller Regeln fehlt")


def test_standard():
    at = start()
    m = metriken(at)
    assert m["Ausgang"] == "läuft durch" and m["Eingriffe"] == "–" and m["Größte Flächenbelegung"] == "0 Fahrzeuge"
    tabelle = regeltabelle(at)
    assert tabelle[C.REGEL_NAMEN["warten"]]["Ausgang"] == "Stillstand"
    assert tabelle[C.REGEL_NAMEN["fenster"]]["Fertigzeiten wie gezeigter Lauf"] == "ja"
    assert any("Daraus folgt nicht, dass dieser Lauf endet." in t for t in verdikte(at))


# ---------------------------------------------------------------------- Presets mit Kriterium

ERWARTET = {
    "Fensterregel: dieser Lauf endet": ("läuft durch", "Dieser Lauf kommt zu Ende"),
    "L = s: hoher Preis": ("läuft durch", "**Parkfläche:**"),
    "Große Flotte: räumen statt abweisen": ("läuft durch", "**Notfläche:**"),
    "Ein Warteplatz: die Fläche zählt": ("läuft durch", "**Bereitstellfläche:**"),
    "Kleine Flotte: gleich": ("läuft durch", "Keine Fläche neben der Spur belegt"),
    "Der Ring ist zu kurz": ("Stillstand", "**Die Zusage gilt hier nicht.**"),
}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_erfuellt_sein_kriterium_und_die_app_zeigt_es(name):
    befund = E.preset_befund(name)
    assert befund["erfuellt"], befund
    at = start()
    at.sidebar.button(key=f"preset_{name}").click().run()
    pruefe(at)
    ausgang, verdikt = ERWARTET[name]
    m = metriken(at)
    assert m["Ausgang"] == ausgang
    assert any(verdikt in t for t in verdikte(at)), verdikte(at)
    tabelle = regeltabelle(at)
    if name == "Fensterregel: dieser Lauf endet":
        assert tabelle[C.REGEL_NAMEN["warten"]]["Ausgang"] == "Stillstand"
    elif name == "L = s: hoher Preis":
        hier = float(m["Container je Stunde"].replace(",", ".").replace(" ", ""))
        fenster = float(tabelle[C.REGEL_NAMEN["fenster"]]["Container je Stunde"].replace(",", ".").replace(" ", ""))
        assert hier <= 0.85 * fenster
    elif name == "Große Flotte: räumen statt abweisen":
        assert int(m["Eingriffe"]) > 0
    elif name == "Ein Warteplatz: die Fläche zählt":
        assert not m["Größte Flächenbelegung"].startswith("0 ")
    elif name == "Kleine Flotte: gleich":
        for regel in ("zulassung", "flaeche", "aufloesen"):
            assert tabelle[C.REGEL_NAMEN[regel]]["Fertigzeiten wie gezeigter Lauf"] == "ja"
    elif name == "Der Ring ist zu kurz":
        assert any("18 von 18 Spurzellen sind belegt" in t for t in verdikte(at))
        assert any("❌ **V2:** N = 24, Z = 18" in t for t in alle_texte(at))


def test_raeumen_zeigt_eingriffe_im_ringbild():
    at = start()
    at.sidebar.button(key="preset_Große Flotte: räumen statt abweisen").click().run()
    assert any("Eingriffe bis hierher:" in c.value for c in at.caption)


# ---------------------------------------------------------------------- Regler an den Rändern

SEITENLEISTE = [("selectbox", "regel_select", "warten", "aufloesen"), ("slider", "n_slider", 1, 24), ("slider", "s_slider", 1, 4),
                ("selectbox", "zelle_select", 10, 40), ("number_input", "seed_input", 0, 999999)]


@pytest.mark.parametrize("art,key,lo,hi", SEITENLEISTE, ids=[x[1] for x in SEITENLEISTE])
def test_jeder_regler_an_min_und_max(art, key, lo, hi):
    at = start()
    for wert in (lo, hi):
        getattr(at.sidebar, art)(key=key).set_value(wert).run()
        pruefe(at)


@pytest.mark.parametrize("tau", C.TAUS)
def test_raeumzeit_an_allen_stufen(tau):
    at = start({"regel": "aufloesen", "tau": str(tau), "n": "24", "s": "1"})
    assert at.sidebar.selectbox(key="tau_select").value == tau and int(metriken(at)["Eingriffe"]) > 0


@pytest.mark.parametrize("regel", list(C.REGEL_NAMEN))
@pytest.mark.parametrize("ecke", ["klein", "gross"])
def test_ecken_aller_regeln(regel, ecke):
    params = {"klein": {"n": "1", "s": "1", "zelle": "10", "seed": "0"},
              "gross": {"n": "24", "s": "4", "zelle": "40", "seed": "999999"}}[ecke]
    at = start({"regel": regel, **params})
    assert metriken(at)["Ausgang"] in E.AUSGANG_NAMEN.values()


def test_worst_case_alle_regler_am_maximum_und_zwanzig_seeds():
    at = start({"regel": "aufloesen", "tau": "180", "n": "24", "s": "1", "zelle": "10", "seed": "999999"})
    at.button(key="zwanzig_knopf").click().run()
    pruefe(at)
    assert any("ohne Ende" in str(d.value.columns.tolist()) for d in at.dataframe)


def test_abspielen_knopf():
    at = start({"n": "1"})
    at.button(key="abspielen").click().run()
    pruefe(at)


# ---------------------------------------------------------------------- Experimente


@pytest.mark.parametrize("name", list(G.FAELLE))
def test_jedes_gegenbeispiel(name):
    at = start()
    at.selectbox(key="gb_name").set_value(name).run()
    pruefe(at)
    if name != "n_gleich_z":
        at.slider(key=f"gb_schritt_{name}").set_value(0).run()
        pruefe(at)


@pytest.mark.parametrize("s", C.PLATZZAHLEN)
def test_preis_und_aufloesen_fuer_jede_platzzahl(s):
    at = start()
    at.selectbox(key="preis_s").set_value(s).run()
    at.selectbox(key="aufl_s").set_value(s).run()
    pruefe(at)


@pytest.mark.parametrize("regel", list(C.SUCH_REGELN))
def test_gegenprobe_fuer_jede_regel(regel):
    at = start()
    at.selectbox(key="probe_regel").set_value(regel).run()
    pruefe(at)
    assert any(t.startswith(("Vollständig durchsucht", "**Abgebrochen:**")) for t in verdikte(at))


def test_gegenprobe_an_den_raendern_auch_abbruch():
    at = start()
    at.selectbox(key="probe_lage").set_value("5 Zellen, 2 Brücken, 1 Block").run()
    at.selectbox(key="probe_n").set_value(4).run()
    at.selectbox(key="probe_je").set_value(3).run()
    at.selectbox(key="probe_s").set_value(2).run()
    pruefe(at)
    assert any("**Abgebrochen:**" in t and "**Keine Aussage**" in t for t in verdikte(at))
    at.selectbox(key="probe_n").set_value(1).run()
    at.checkbox(key="probe_lesart").check().run()
    pruefe(at)
    assert any(t.startswith("Vollständig durchsucht") for t in verdikte(at))


# ---------------------------------------------------------------------- die angezeigte Zusage


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_in_keinem_preset_steht_eine_weiter_gehende_zusage(name):
    at = start()
    at.sidebar.button(key=f"preset_{name}").click().run()
    for text in alle_texte(at):
        assert zu_weit(text) == [], (zu_weit(text), text[:300])


def test_zusage_startzustand_und_gegenbeispiel_stehen_nebeneinander():
    at = start()
    texte = alle_texte(at)
    assert any(f"> **{SATZ.zusage_kurz()}**" in t for t in texte)
    assert any(t.startswith("**Direkt daneben: Vorbeifahren ohne Fenster.**") and "**nicht** „kann nicht stehen bleiben“" in t
               for t in [w.value for w in at.warning])
    assert any("Für beliebige Startzustände ist die Aussage falsch" in t for t in texte)
    spalten = at.columns
    mit_zusage = [i for i, sp in enumerate(spalten) if any(SATZ.zusage_kurz() in m.value for m in sp.markdown)]
    mit_daneben = [i for i, sp in enumerate(spalten) if any("Direkt daneben" in w.value for w in sp.warning)]
    assert mit_zusage and mit_daneben and mit_daneben[0] == mit_zusage[0] + 1


def test_annahmen_in_der_app_stehen_woertlich_in_der_readme():
    at = start()
    assert any(m.value.strip() == C.ANNAHMEN_MARKDOWN.strip() for m in at.markdown)
    assert C.ANNAHMEN_MARKDOWN.strip() in (ROOT / "README.md").read_text(encoding="utf-8")


def test_achsentypen_und_legende():
    at = start()
    arten = []
    for diagramm in at.get("plotly_chart"):
        spec = json.loads(diagramm.proto.spec)
        achse = spec["layout"].get("xaxis", {})
        if achse.get("title", {}).get("text") == "Fahrzeuge N":
            arten.append(achse.get("type"))
            assert spec["layout"]["legend"]["yref"] == "container" and spec["layout"]["legend"]["yanchor"] == "top"
        assert spec["layout"].get("xaxis", {}).get("fixedrange") is True
    assert arten == ["category", "category"]
