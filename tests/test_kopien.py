"""Die übernommenen Dateien sind byte-gleich zu ihren Quellen: der Prüfwert steht hier, und liegt die Quelle daneben (lokaler
Projektordner), wird zusätzlich Byte für Byte verglichen. Verglichen wird mit Zeilenenden LF."""

import hashlib

import pytest

from conftest import ROOT

KOPIEN = {
    "ring_kern.py": ("verklemmung-demo/ring_kern.py", "8f9956fa7d004a88800979f95d91ced5ada3f18295e997a5ce4d9aa96b85b5be"),
    "ring_pruefer.py": ("verklemmung-demo/ring_pruefer.py", "1ab6fc23a39b9e26ac8a8d3dffd8d30ac5270fd3bada1571d60749a2dad50e70"),
    "ring_zustand.py": ("verklemmung-demo/ring_zustand.py", "b85fe9a0ea23fa0013d5b5d39f58acf4bd486607460e69b25f6d54e5565c86b5"),
    "vkl_regeln.py": ("verklemmung-demo/vkl_regeln.py", "803ec9a656c447138eb867b23a61378f3530abb9f9df8b4ed97e3f14a7f16f13"),
    "tests/referenz/ring_blind7.py": ("ereignissimulation-planung/bau/pruefung7/blind/ring_blind7.py",
                                      "024bf484ff0a18a71fc43ceae50e794f4060561dbf8d6037ea28d438fef2420c"),
}


def _bytes(pfad):
    return pfad.read_bytes().replace(b"\r\n", b"\n")


@pytest.mark.parametrize("name", list(KOPIEN))
def test_kopie_hat_den_pruefwert_der_quelle(name):
    assert hashlib.sha256(_bytes(ROOT / name)).hexdigest() == KOPIEN[name][1]


@pytest.mark.parametrize("name", list(KOPIEN))
def test_kopie_ist_byte_gleich_zur_quelle_falls_vorhanden(name):
    quelle = ROOT.parent / KOPIEN[name][0]
    if not quelle.exists():
        pytest.skip("Quelle liegt nicht daneben")
    assert _bytes(ROOT / name) == _bytes(quelle)
