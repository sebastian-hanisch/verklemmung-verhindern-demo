"""Zufall: die vektorisierte Fassung gegen die skalare Vorlage `vkv_rng` (decimal), Ströme je Zweck und Brücke, Aufträge."""

import decimal

import numpy as np
import pytest

import vkv_rng
import vkv_zufall as F

CTX = decimal.Context(prec=45)


def ulp_abstand(a, b):
    """Zahl der darstellbaren Gleitkommazahlen zwischen a und b (gleiches Vorzeichen vorausgesetzt)."""
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    assert np.all(np.signbit(a) == np.signbit(b))
    return np.abs(np.abs(a).view(np.int64) - np.abs(b).view(np.int64))


def test_splitmix64_startwerte():
    """Veröffentlichte erste Ausgabe von SplitMix64 mit Zustand 0."""
    assert vkv_rng.SplitMix64(0).next_u64() == 0xE220A8397B1DCDAF


@pytest.mark.parametrize("zustand", [0, 1, 35, 2**63 + 12345, 2**64 - 1])
def test_gleichverteilung_ist_bitgleich_zur_vorlage(zustand):
    ref = vkv_rng.SplitMix64(zustand)
    assert F.gleichverteilt(zustand, 500).tolist() == [ref.random() for _ in range(500)]


def test_logarithmus_hoechstens_ein_ulp():
    x = 1.0 - F.gleichverteilt(7, 3000)
    x = np.concatenate([x, [1.0, 2.0**-53, 1.0 - 2.0**-53, 1e-12, 0.5, 0.75, 1.4142135623730951]])
    ref = np.array([vkv_rng.exact_log(float(v)) for v in x])
    assert ulp_abstand(F.vln(x)[ref != 0], ref[ref != 0]).max() <= 1
    assert F.vln(np.array([1.0]))[0] == 0.0


def test_kosinus_hoechstens_ein_ulp():
    x = np.concatenate([2.0 * np.pi * F.gleichverteilt(8, 600), 2.0 * np.pi * np.array([0.0, 0.25, 0.5, 0.75, 0.125, 0.999999])])
    ref = np.array([vkv_rng.exact_cos(float(v)) for v in x])
    assert ulp_abstand(F.vcos(x), ref).max() <= 1


def test_exponentialfunktion_hoechstens_ein_ulp():
    x = F.LOG_STREUUNG * (F.gleichverteilt(9, 3000) * 12.0 - 6.0) - 0.5 * F.LOG_VAR
    ref = np.array([float(CTX.exp(decimal.Decimal(float(v)))) for v in x])
    assert ulp_abstand(F.vexp(x), ref).max() <= 1


def test_konstante_der_lognormalverteilung():
    assert F.LOG_VAR == vkv_rng.exact_log(1.0625) and F.CV == 0.25


def test_exponentielle_werte_gegen_die_vorlage():
    zustand = F.strom_zustand(35, F.KETTE_DAUER, 0)
    ref = vkv_rng.SplitMix64(zustand)
    erwartet = np.array([ref.expovariate(1.0) for _ in range(2000)])
    assert ulp_abstand(F.standard_exponential(F.gleichverteilt(zustand, 2000)), erwartet).max() <= 1


def test_lognormale_werte_gegen_die_vorlage():
    """Box-Muller wie `normal()` der Vorlage, dann Exponentialfunktion; die Rundungen addieren sich auf wenige ulp."""
    zustand = F.strom_zustand(35, F.SCHIFF, 1)
    ref = vkv_rng.SplitMix64(zustand)
    erwartet = np.array([float(CTX.exp(decimal.Decimal(F.LOG_STREUUNG * ref.normal() - 0.5 * F.LOG_VAR))) for _ in range(300)])
    u = F.gleichverteilt(zustand, 600)
    assert ulp_abstand(F.standard_lognormal(u[0::2], u[1::2]), erwartet).max() <= 6


def test_ticks_gleich_der_vorlage_und_zeiten_der_auftraege():
    """Auf Ticks gerundet liefern Vorlage und vektorisierte Fassung dieselben Zeiten."""
    a = F.ziehe_auftraege(35)
    for bruecke in range(3):
        for zweck, mittel, feld in ((F.SCHIFF, 80.0, a.schiff), (F.ALLEIN, 60.0, a.allein)):
            ref = vkv_rng.SplitMix64(F.strom_zustand(35, zweck, bruecke))
            werte = [mittel * float(CTX.exp(decimal.Decimal(F.LOG_STREUUNG * ref.normal() - 0.5 * F.LOG_VAR))) for _ in range(100)]
            assert F.ticks(np.array(werte)).tolist() == list(feld[bruecke])


def test_ticks_rundung_und_mindestwert():
    assert F.ticks(np.array([0.0, 1.0, 1 / 600, 2.5 / 300, 80.0])).tolist() == [1, 300, 1, 3, 24000]


def test_stroeme_je_zweck_bruecke_und_seed_verschieden():
    zustaende = [F.strom_zustand(s, z, q) for s in range(30) for z in (F.SCHIFF, F.ALLEIN, F.STELLPLATZ, F.BLOCK, F.KETTE_DAUER,
                 F.KETTE_WIEDERHOLUNG) for q in range(4)]
    assert len(set(zustaende)) == len(zustaende)
    with pytest.raises(ValueError):
        F.strom_zustand(1, 1, F.JE_ZWECK)


def test_die_k_te_zahl_haengt_am_container_nicht_an_der_anzahl():
    kurz, lang = F.ziehe_auftraege(4, 3, 20, 4), F.ziehe_auftraege(4, 3, 100, 4)
    for feld in ("schiff", "allein", "stellplatz"):
        assert getattr(kurz, feld) == tuple(z[:20] for z in getattr(lang, feld)), feld


def test_dieselben_zeiten_bei_anderer_blockzahl():
    a, b = F.ziehe_auftraege(4, 3, 100, 4), F.ziehe_auftraege(4, 3, 100, 6)
    assert (a.schiff, a.allein, a.stellplatz) == (b.schiff, b.allein, b.stellplatz)


@pytest.mark.parametrize("seed", [0, 35, 999999])
def test_jeder_block_gleich_oft_und_stellplaetze_im_bereich(seed):
    a = F.ziehe_auftraege(seed)
    alle = [x for z in a.block for x in z]
    assert [alle.count(b) for b in range(4)] == [75] * 4
    stell = [x for z in a.stellplatz for x in z]
    assert min(stell) >= 0 and max(stell) <= 29 and len(set(stell)) > 20
    assert a.block != F.ziehe_auftraege(seed + 1).block


def test_mittel_und_variationskoeffizient():
    werte = np.array([x for s in range(300) for z in F.ziehe_auftraege(s).schiff for x in z]) / 300
    assert werte.mean() == pytest.approx(80.0, rel=0.005)
    assert werte.std() / werte.mean() == pytest.approx(0.25, abs=0.005)
    allein = np.array([x for s in range(300) for z in F.ziehe_auftraege(s).allein for x in z]) / 300
    assert allein.mean() == pytest.approx(60.0, rel=0.005)
