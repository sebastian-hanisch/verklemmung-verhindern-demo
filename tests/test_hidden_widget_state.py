"""Der ausgeblendete Regler der Räumzeit: Nach dem Wiedereinblenden zeigt er den Wert, mit dem die App rechnet."""

from streamlit.testing.v1 import AppTest

from conftest import ROOT

APP = str(ROOT / "app.py")


def start(params=None):
    at = AppTest.from_file(APP, default_timeout=300)
    for k, v in (params or {}).items():
        at.query_params[k] = v
    at.run()
    assert not at.exception
    return at


def beschreibung(at):
    return next(c.value for c in at.caption if "3 Brücken zu je 100 Containern" in c.value)


def test_preset_setzt_die_verborgene_raeumzeit_mit():
    at = start()
    at.sidebar.selectbox(key="regel_select").set_value("aufloesen").run()
    at.sidebar.selectbox(key="tau_select").set_value(180).run()
    assert "Räumzeit 180 s" in beschreibung(at)
    at.sidebar.button(key="preset_Kleine Flotte: gleich").click().run()
    assert not at.exception and "Räumzeit" not in beschreibung(at)
    at.sidebar.selectbox(key="regel_select").set_value("aufloesen").run()
    assert at.sidebar.selectbox(key="tau_select").value == 60 and "Räumzeit 60 s" in beschreibung(at)


def test_permalink_mit_verborgener_raeumzeit():
    at = start({"regel": "fenster", "tau": "0"})
    assert "Räumzeit" not in beschreibung(at)
    at.sidebar.selectbox(key="regel_select").set_value("aufloesen").run()
    wert = at.sidebar.selectbox(key="tau_select").value
    assert wert in (0, 60) and f"Räumzeit {wert} s" in beschreibung(at)


def test_permalink_mit_aufloesen():
    at = start({"regel": "aufloesen", "tau": "180", "n": "99", "s": "1"})
    assert at.sidebar.selectbox(key="tau_select").value == 180 and at.sidebar.slider(key="n_slider").value == 24
    assert "Räumzeit 180 s" in beschreibung(at) and "24 Fahrzeuge" in beschreibung(at)
