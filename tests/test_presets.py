"""Presets: Vollständigkeit, gültige Werte, Standard-Preset gleich Standardeinstellung, Permalink-Einpassung."""

import vkv_constants as C
import vkv_evaluation as E
import vkv_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP) and len(C.PRESETS) == 6
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_in_den_reglergrenzen():
    for preset in C.PRESETS.values():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            assert P.gueltig(spec, preset[key]) == preset[key]


def test_standard_preset_ist_die_standardeinstellung():
    standard = next(iter(C.PRESETS.values()))
    assert E.Settings(**standard) == E.Settings()


def test_setting_specs_decken_jeden_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_alle_presets_benutzen_den_vorab_festgelegten_zufalls_seed():
    assert {p["seed"] for p in C.PRESETS.values()} == {C.DEFAULT_SEED} == {35}


def test_permalink_werte_werden_eingepasst():
    spec = P.SETTING_SPECS
    assert P.gueltig(spec["n_slider"], "99") == 24 and P.gueltig(spec["n_slider"], "0") == 1
    assert P.gueltig(spec["s_slider"], "abc") is None
    assert P.gueltig(spec["regel_select"], "aufloesen") == "aufloesen" and P.gueltig(spec["regel_select"], "bankier") is None
    assert P.gueltig(spec["tau_select"], "180") == 180 and P.gueltig(spec["tau_select"], "7") is None
    assert P.gueltig(spec["zelle_select"], "30") is None


def test_die_raeumzeit_wirkt_nur_beim_aufloesen():
    assert E.wirksam(E.Settings(regel="fenster", tau=180)).tau == 0
    assert E.wirksam(E.Settings(regel="aufloesen", tau=180)).tau == 180
