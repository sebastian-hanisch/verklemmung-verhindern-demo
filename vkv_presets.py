"""Permalink (Begrenzen und Einrasten), Presets, aktives Preset, der ausgeblendete Regler der Räumzeit und Zufalls-Seed-Button."""

import random
from dataclasses import dataclass

import streamlit as st

import vkv_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple | None = None


SETTING_SPECS = {
    "regel_select": SettingSpec("regel", str, C.DEFAULT_REGEL, options=tuple(C.REGEL_NAMEN)),
    "n_slider": SettingSpec("n", int, C.DEFAULT_N, C.N_MIN, C.N_MAX),
    "s_slider": SettingSpec("s", int, C.DEFAULT_S, C.S_MIN, C.S_MAX),
    "tau_select": SettingSpec("tau", int, C.DEFAULT_TAU, options=C.TAUS),
    "zelle_select": SettingSpec("zelle", int, C.DEFAULT_ZELLE, options=C.ZELLENLAENGEN),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
PRESET_KEYS = {"regel": "regel_select", "n": "n_slider", "s": "s_slider", "tau": "tau_select", "zelle": "zelle_select",
               "seed": "seed_input"}

# Die Räumzeit gibt es nur beim Erkennen und Auflösen: Ihr Wert wird unter einem zweiten Schlüssel aufbewahrt, solange der Regler nicht
# gezeichnet wird.
AUSBLENDBAR = {"tau_select": "_kept_tau"}


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def gueltig(spec, value):
    """Wert aus der Adresszeile einpassen: begrenzen bzw. auf eine erlaubte Auswahl prüfen; None, wenn unbrauchbar."""
    try:
        value = spec.caster(value)
    except (ValueError, TypeError):
        return None
    if spec.options is not None:
        return value if value in spec.options else None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def wert(state_key):
    """Der geltende Wert eines Reglers, auch wenn er gerade nicht gezeichnet ist."""
    spec = SETTING_SPECS[state_key]
    if state_key in AUSBLENDBAR:
        return st.session_state.get(state_key, st.session_state.get(AUSBLENDBAR[state_key], spec.default))
    return st.session_state.get(state_key, spec.default)


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key in AUSBLENDBAR:
            continue                      # nie in einem Lauf schreiben, in dem der Regler nicht gezeichnet wird
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def seed_widget(state_key):
    """Unmittelbar vor dem Zeichnen eines ausblendbaren Reglers: den aufbewahrten Wert einsetzen."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(AUSBLENDBAR[state_key], SETTING_SPECS[state_key].default)


def merke_widget(state_key):
    """Nach dem Zeichnen: den Wert für die Zeit ohne Regler aufbewahren."""
    st.session_state[AUSBLENDBAR[state_key]] = st.session_state[state_key]


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = gueltig(spec, qp[spec.url_param])
            if value is None:
                continue
            st.session_state[AUSBLENDBAR.get(state_key, state_key)] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: geltender Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        value = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)
        if state_key in AUSBLENDBAR:
            st.session_state.pop(state_key, None)
            st.session_state[AUSBLENDBAR[state_key]] = value
        else:
            st.session_state[state_key] = value


def aktives_preset():
    """Name des Presets, dessen Werte genau den geltenden Einstellungen entsprechen, sonst None.

    Ohne „Erkennen und Auflösen“ gibt es die Räumzeit nicht; sie zählt dann auf keiner Seite."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        passt = True
        for state_key, spec in SETTING_SPECS.items():
            if state_key in AUSBLENDBAR and wert("regel_select") != "aufloesen":
                continue
            if wert(state_key) != preset.get(preset_key_of.get(state_key), spec.default):
                passt = False
                break
        if passt:
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
