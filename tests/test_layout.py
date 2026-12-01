"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden Regler aus SETTING_SPECS mit dem Preset). Der Test unten stellt
sicher, dass wirklich JEDER Regler der Seitenleiste dort steht: sonst bliebe das Preset trotz Änderung markiert."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import vkv_constants as C
import vkv_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    """Button-Typ je Preset-Name (die Preset-Buttons der Seitenleiste)."""
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} steht nicht in der Seitenleiste")


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)  # die ersten Buttons der Seitenleiste
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))  # das Stylesheet setzt an der Klasse des Containers an
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    typen = _typen(_app())
    assert [name for name, typ in typen.items() if typ == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


def test_jeder_regler_der_seitenleiste_steht_in_setting_specs():
    at = _app()
    gesehen = set()
    for name in (None, "Große Flotte: räumen statt abweisen"):          # mit und ohne den Regler der Räumzeit
        if name:
            at.sidebar.button(key=f"preset_{name}").click().run()
        gesehen |= {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    assert gesehen == set(P.SETTING_SPECS)


# Ein Wert je Regler, der in keinem Preset mit sonst gleichen Einstellungen vorkommt
ANDERS = {"regel_select": "nie_warten", "n_slider": 13, "s_slider": 3, "tau_select": 180, "zelle_select": 10, "seed_input": 36}


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(state_key):
    at = _app()
    start = "Große Flotte: räumen statt abweisen" if state_key == "tau_select" else next(iter(C.PRESETS))
    at.sidebar.button(key=f"preset_{start}").click().run()
    assert _typen(at)[start] == "primary"
    _regler(at, state_key).set_value(ANDERS[state_key]).run()
    assert not at.exception
    assert "primary" not in _typen(at).values()
    # erneutes Anklicken markiert wieder
    at.sidebar.button(key=f"preset_{start}").click().run()
    assert _typen(at)[start] == "primary"


def test_die_raeumzeit_bleibt_erhalten_wenn_der_regler_verschwindet():
    at = _app()
    at.sidebar.selectbox(key="regel_select").set_value("aufloesen").run()
    assert at.sidebar.selectbox(key="tau_select").value == 60
    at.sidebar.selectbox(key="tau_select").set_value(180).run()
    at.sidebar.selectbox(key="regel_select").set_value("fenster").run()
    assert "tau_select" not in {w.key for w in at.sidebar.selectbox}
    at.sidebar.selectbox(key="regel_select").set_value("aufloesen").run()
    assert not at.exception and at.sidebar.selectbox(key="tau_select").value == 180


def test_ein_verborgener_regler_zaehlt_nicht_fuer_die_hervorhebung():
    at = _app()
    at.sidebar.selectbox(key="regel_select").set_value("aufloesen").run()
    at.sidebar.selectbox(key="tau_select").set_value(180).run()
    at.sidebar.selectbox(key="regel_select").set_value("fenster").run()
    standard = next(iter(C.PRESETS))
    assert _typen(at)[standard] == "primary"
