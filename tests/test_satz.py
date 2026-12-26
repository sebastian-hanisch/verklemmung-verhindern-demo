"""Der Wortlaut der Zusage: genau dieser Satz, mit Startbedingung und dem Gegenbeispiel direkt daneben, und nirgends eine weiter
gehende Zusage."""

import re

import pytest

import vkv_constants as C
import vkv_evaluation as E
import vkv_satz as SATZ
from conftest import ROOT

SCHWACH = "Es gibt keinen Zustand mit offenen Containern ohne möglichen Schritt."

# Formulierungen, die mehr zusagen würden als die Zusage oben
ZU_WEIT = (r"noch zu Ende bringen", r"noch beenden lässt", r"zu Ende bringen", r"Ende bleibt erreichbar", r"bleibt das Ende erreichbar",
         r"[Aa]us jedem[^.]{0,60}Zustand", r"[Vv]on jedem[^.]{0,60}Zustand[^.]{0,80}Ende", r"Lücke wandert", r"durch Induktion",
         r"kann[^.„]{0,30}immer[^.]{0,30}zu Ende")

ZAHLEN = {"zustaende": 197, "im_kaefig": 58, "kaefig_ab": 2, "s": 2, "ab_n": 9, "flotten": [6, 9, 12], "laeufe": 100,
          "nicht_fertig": 200, "kreisfahrten": 200}


def zu_weit(text):
    return [m for muster in ZU_WEIT for m in re.findall(muster, text)]


def alle_zusage_texte():
    return [SATZ.zusage_text(), SATZ.zusage_kurz(), SATZ.start_text(), SATZ.daneben_text(ZAHLEN), SATZ.nicht_ausgesagt(),
            SATZ.fenster_unnoetig_text(), SATZ.einordnung(), SATZ.literatur(), SATZ.HERKUNFT, SATZ.PARKHINWEIS,
            *[t for _, t in SATZ.beweis_bilder()], *[v for _, v in SATZ.VORAUSSETZUNGEN],
            *[E.verdict_voraussetzung(r, 12, 34)[1] for r in C.REGEL_NAMEN]]


def test_kein_text_sagt_mehr_zu():
    for text in alle_zusage_texte():
        assert zu_weit(text) == [], (zu_weit(text), text[:200])
    assert SATZ.zusage_kurz() == SCHWACH and f"> **{SCHWACH}**" in SATZ.zusage_text()


def test_readme_und_quelltexte_sagen_nicht_mehr_zu():
    for name in ("README.md", "app.py", "vkv_satz.py", "vkv_evaluation.py", "vkv_constants.py", "vkv_gegenbeispiele.py"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert zu_weit(text) == [], (name, zu_weit(text))


def test_kann_nicht_stehen_bleiben_nur_als_verneinte_folgerung():
    texte = alle_zusage_texte() + [(ROOT / n).read_text(encoding="utf-8") for n in ("README.md", "app.py")]
    gefunden = 0
    for text in texte:
        for m in re.finditer("kann nicht stehen bleiben", text):
            gefunden += 1
            davor = text[max(0, m.start() - 60):m.start()]
            assert "**nicht** „" in davor or "nicht „" in davor, davor
    assert gefunden >= 1


def test_das_gegenbeispiel_steht_mit_warnung_bei_der_zusage():
    text = SATZ.daneben_text(ZAHLEN)
    assert "Vorbeifahren ohne Fenster" in text and "gilt auch für diese Regel" in text
    assert "folgt deshalb **nicht** „kann nicht stehen bleiben“" in text
    assert "58 der 197 Zustände" in text and "nach 2 Schritten" in text and "ab N = 9" in text
    assert "alle 200 nicht beendeten Läufe sind ausweglose Kreisfahrten" in text
    andere = SATZ.daneben_text({**ZAHLEN, "kreisfahrten": 199})
    assert "von 200 nicht beendeten Läufen sind 199" in andere


def test_die_zusage_nennt_den_startzustand_und_dass_sie_sonst_falsch_ist():
    assert "vom Startzustand dieser Demo aus erreichbar" in SATZ.zusage_text()
    start = SATZ.start_text()
    for stueck in ("alle Warteplätze sind leer", "neben der Spur an Block i modulo Blockzahl", "ohne Platz und ohne Zelle",
                   "mehr als s Fahrzeuge", "Für beliebige Startzustände ist die Aussage falsch"):
        assert stueck in start
    assert "andere Startzustände" in SATZ.nicht_ausgesagt()


def test_voraussetzungen_v1_bis_v8_mit_den_ergaenzungen():
    assert [k for k, _ in SATZ.VORAUSSETZUNGEN] == [f"V{i}" for i in range(1, 9)]
    v = dict(SATZ.VORAUSSETZUNGEN)
    assert "1 ≤ N < Z" in v["V2"] and "im selben Schritt" in v["V3"]
    assert "beladen" in v["V4"] and "Ausfahrzelle" in v["V8"] and "sobald ein Auftrag zulässig ist" in v["V8"]


def test_die_begruendung_hat_drei_bilder():
    bilder = SATZ.beweis_bilder()
    assert [t.split(" – ")[0] for t, _ in bilder] == ["Bild 1", "Bild 2", "Bild 3"]
    assert "beladen auf einen Brückenplatz" in bilder[0][1] and "Ausfahrzelle" in bilder[1][1]
    assert "{h, …, h + s − 1}" in bilder[0][1]


def test_herkunft_sagt_nur_was_stimmt():
    assert "KI-gestützt erstellt" in SATZ.HERKUNFT and "zusätzlich von einem zweiten KI-Helfer derselben Modellfamilie gegengelesen" in SATZ.HERKUNFT
    assert "nicht fachlich begutachtet" in SATZ.HERKUNFT and "Reservierung war nicht Teil des Gegenlesens" in SATZ.HERKUNFT
    for verboten in ("selbst entwickelt", "eigener Beweis", "eigenen Beweis", " neu bewiesen"):
        assert verboten not in " ".join(alle_zusage_texte())


def test_einordnung():
    text = SATZ.einordnung()
    assert "Neuheit beanspruchen wir nicht" in text and "nicht, dass jeder Lauf endet" in text
    for quelle in ("Puente", "Versaci", "Roscoe", "RFC 626"):
        assert quelle in text and quelle in SATZ.literatur()
    assert "Yeh" not in text + SATZ.literatur()
    assert all(stufe in SATZ.literatur() for stufe in ("**Teile**", "**Volltext**"))
    assert "Kurzfassung" not in SATZ.literatur()      # keine Quelle, von der nur die Kurzfassung gelesen wurde


@pytest.mark.parametrize("regel", list(C.REGEL_NAMEN))
def test_verdikt_voraussetzung_sagt_nicht_mehr_zu(regel):
    assert zu_weit(E.verdict_voraussetzung(regel, 12, 34)[1]) == []
