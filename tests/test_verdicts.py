"""Verdikte als reine Funktionen: Schwellen, Zahlen im Text und Grammatik bei 0, 1 und mehr, an handgesetzten Zeilen."""

import pytest

import ring_kern as K
import vkv_constants as C
import vkv_evaluation as E


def test_zahl_und_anzahl():
    assert E.zahl(1234.56) == "1 234,6" and E.zahl(-0.04) == "0,0" and E.zahl(2, 0, True) == "+2"
    assert [E.anzahl(i, "Lauf", "Läufe") for i in (0, 1, 2)] == ["0 Läufe", "1 Lauf", "2 Läufe"]


def test_durchsatz_von_hand():
    # 10 Fertigzeiten im Abstand von 100 Ticks: zwischen Rang 1 und Rang 9 liegen 8 Container in 800 Ticks = 1 je 100 Ticks
    zeiten = [100 * i for i in range(10)]
    assert E.durchsatz_je_stunde(zeiten) == pytest.approx(3600 * 300 / 100)
    assert E.durchsatz_je_stunde([5]) == 0.0


def test_verlust_von_hand():
    assert E.verlust_prozent(75.0, 100.0) == pytest.approx(25.0) and E.verlust_prozent(108.0, 100.0) == pytest.approx(-8.0)
    assert E.verlust_prozent(None, 100.0) is None


def test_voraussetzung_verletzt_heisst_zusage_gilt_nicht_und_nie_steht():
    for regel in C.REGEL_NAMEN:
        for n, z in ((18, 18), (24, 18)):
            art, text = E.verdict_voraussetzung(regel, n, z)
            assert art == "warning" and "Die Zusage gilt hier nicht" in text and "Das heißt nicht, dass jeder Lauf stehen bleibt" in text
    assert E.verdict_voraussetzung("fenster", 17, 18)[0] == "info"


@pytest.mark.parametrize("regel,wort", [("fenster", "Für die gewählte Regel gilt die Zusage"), ("nie_warten", "gilt die Zusage"),
                                        ("zulassung", "gilt die Zusage"), ("flaeche", "gilt die Zusage"),
                                        ("reservierung", "Zusatz"), ("aufloesen", "**keine Zusage**"), ("warten", "**keine Zusage**")])
def test_voraussetzung_je_regel(regel, wort):
    art, text = E.verdict_voraussetzung(regel, 12, 34)
    assert wort in text and art == ("warning" if regel == "warten" else "info")
    if regel in ("fenster", "nie_warten", "zulassung", "flaeche", "reservierung"):
        assert "Daraus folgt nicht, dass dieser Lauf endet." in text


def ausgang(a, uebergaben=300):
    return E.verdict_ausgang(a, uebergaben=uebergaben, gesamt=300, belegte_zellen=18, zellen_zahl=18, letzte_s=1234.4)


def test_ausgaenge_werden_getrennt_und_ein_abbruch_ist_weder_erfolg_noch_stillstand():
    assert ausgang(K.FERTIG)[0] == "success" and "300 von 300 Containern" in ausgang(K.FERTIG)[1]
    art, text = ausgang(K.STILLSTAND, 74)
    assert art == "error" and "18 von 18 Spurzellen" in text and "74 von 300" in text
    assert ausgang(K.KREISFAHRT, 5)[0] == "error"
    art, text = ausgang(K.ABBRUCH, 5)
    assert art == "warning" and "weder als Erfolg noch als Stillstand" in text


def test_preis_nie_ohne_flaeche():
    text = E.verdict_preis(4.321, 3, 0, 5, 0.25, "aufloesen")[1]
    assert "**4,3 %**" in text and "**Notfläche:** bis zu 3 Fahrzeuge" in text and "Eingriffe: 5" in text and "0,25" in text
    text = E.verdict_preis(-2.0, 0, 1, 0, 0.0, "zulassung")[1]
    assert "**2,0 % schneller**" in text and "**Parkfläche:** bis zu 1 Fahrzeug gleichzeitig" in text and "Eingriffe" not in text
    text = E.verdict_preis(None, 0, 0, 0, 1.0, "warten")[1]
    assert "Kein Durchsatz" in text and "Keine Fläche neben der Spur belegt" in text
    assert "**Bereitstellfläche:** bis zu 2 Fahrzeuge" in E.verdict_preis(1.0, 2, 0, 0, 0.0, "flaeche")[1]


def rz(verlust=None, ohne=0, stillstand=0, abbruch=0, flaeche=0, wie=0, raten=None, eingriffe=0):
    return {"laeufe": 4, K.FERTIG: 4 - ohne, K.STILLSTAND: stillstand, K.KREISFAHRT: ohne - stillstand - abbruch, K.ABBRUCH: abbruch,
            "verlust": verlust, "max_flaeche": flaeche, "wie_fenster": wie, "raten": raten or [1.0] * 4, "eingriffe": eingriffe}


def test_vergleich_ueber_seeds_zaehlt_ohne_rangliste():
    zeilen = {r: rz() for r in C.REGEL_NAMEN}
    zeilen["warten"] = rz(ohne=1, stillstand=1)
    art, text = E.verdict_vergleich(zeilen)
    assert art == "info" and "1 Lauf von 4 ohne Ende" in text and "jeder zu Ende" in text
    zeilen["aufloesen"] = rz(ohne=2, abbruch=2)
    art, text = E.verdict_vergleich(zeilen)
    assert art == "warning" and "Auflösen: 2" in text
    assert "beste" not in text.lower()


def test_kosten_mit_spanne_und_flaeche():
    je = {"fenster": {6: rz(0.1), 12: rz(3.2)}, "flaeche": {6: rz(0.1, flaeche=2), 12: rz(2.0, flaeche=5)}}
    art, text = E.verdict_kosten(je, 1)
    assert art == "info" and "bei 1 Platz je Station".lower() in text.lower() and "Fenster: 0,1 bis 3,2 %, keine Fläche" in text
    assert "Bereitstellfläche: 0,1 bis 2,0 %, Fläche bis 5" in text and "16 von 16 Läufen" in text
    je["fenster"][12] = rz(3.2, ohne=1, abbruch=1)
    art, text = E.verdict_kosten(je, 2)
    assert art == "warning" and "1 Abbruch ohne Befund" in text


def test_vorsprung_von_hand():
    def zelle(**v):
        aus = {k: rz(10.0) for k in E.VORSPRUNG_VARIANTEN}
        for k, w in v.items():
            aus[k] = rz(w)
        return aus

    ganz = {(1, 6): zelle(flaeche=7.9), (1, 9): zelle(flaeche=8.1), (2, 6): zelle(aufloesen60=5.0)}
    assert E.vorsprung_zellen(ganz, E.VORSPRUNG_VARIANTEN) == {(1, 6): "flaeche", (2, 6): "aufloesen60"}
    text = E.verdict_vorsprung(ganz)[1]
    assert "Keine Rangliste" in text and "Bereitstellfläche in 1 Zelle" in text and "zusammen 2 von 3" in text
    assert "In keiner Zelle liegt eine Fassung" in E.verdict_vorsprung({(1, 6): zelle()})[1]


def test_reservierung_gegen_fenster_von_hand():
    ganz = {(1, 6): {"fenster": rz(1.0), "reservierung": rz(1.25, wie=4)}, (1, 9): {"fenster": rz(2.0), "reservierung": rz(1.9, wie=3)}}
    assert E.reservierung_gegen_fenster(ganz) == (pytest.approx(0.25), 1, 2)
    assert "höchstens 0,25 Punkte" in E.verdict_reservierung(ganz)[1] and "in 1 von 2 Zellen" in E.verdict_reservierung(ganz)[1]
    gleich = {k: {"fenster": rz(1.0), "reservierung": rz(1.0, wie=4)} for k in ((1, 6), (1, 9))}
    art, text = E.verdict_reservierung(gleich)
    assert art == "warning" and "keine eigene Regel" in text


def test_aufloesen_ohne_eingriffe_wird_gemeldet():
    def zeile(a, f=3.0, eingriffe=1):
        r = {"fenster": rz(f, raten=[1.0, 1.0, 1.0, 1.0])}
        for v, w in zip(("aufloesen0", "aufloesen60", "aufloesen180"), a):
            r[v] = rz(w, raten=[2.0, 2.0, 0.5, 1.0], eingriffe=eingriffe)
        return r

    art, text = E.verdict_aufloesen({6: zeile((3.0, 3.0, 4.0)), 24: zeile((1.0, 2.0, 5.0))}, 2)
    assert art == "info" and "τ = 0 s: mindestens 0,05 Punkte weniger mittlerer Verlust als die Fensterregel bei 1 von 2 Flotten" in text
    assert "τ = 180 s: mindestens 0,05 Punkte weniger mittlerer Verlust als die Fensterregel bei 0 von 2 Flotten" in text
    assert "bei N = 24 in 2 von 4 Auftragssätzen mehr Durchsatz" in text and "Eingriffe bei τ = 60 s zusammen: 2" in text
    art, text = E.verdict_aufloesen({6: zeile((3.0, 3.0, 4.0), eingriffe=0)}, 1)
    assert art == "warning" and "Ohne Eingriffe" in text and text.startswith("Bei 1 Platz:") and "von 1 Flotte;" in text


def test_gegenbeispiel_texte():
    art, text = E.verdict_gegenbeispiel({"ohne_schritt": True, "schritte": 1, "uebergeben": 0, "gesamt": 3, "zustaende": 153,
                                         "im_kaefig": 40, "kaefig_ab": 1})
    assert art == "error" and "nach 1 Schritt (kürzester Weg)" in text and "0 von 3 Containern" in text and "nach 1 Schritt)" in text
    art, text = E.verdict_gegenbeispiel({"ohne_schritt": True, "schritte": 18, "uebergeben": 2, "gesamt": 6})
    assert "18 Schritten" in text and "Vollständig durchsucht" not in text
    art, text = E.verdict_gegenbeispiel({"ohne_schritt": False, "zustaende": 197, "tote_zustaende": 0, "im_kaefig": 58, "kaefig_ab": 2})
    assert art == "warning" and "keiner mit offenen Containern ohne möglichen Schritt" in text and "58" in text and "nach 2 Schritten" in text


def test_gegenprobe_abbruch_ist_keine_aussage():
    art, text = E.verdict_gegenprobe({"vollstaendig": False}, 20_000)
    assert art == "info" and "**Keine Aussage**" in text and "20 000" in text
    for tot, kaefig, art_soll in ((2, 40, "error"), (0, 58, "warning"), (0, 0, "success")):
        art, text = E.verdict_gegenprobe({"vollstaendig": True, "zustaende": 1, "ohne_schritt": tot, "kaefig": kaefig}, 20_000)
        assert art == art_soll and "1 Zustand." in text and "kein Satz über andere" in text


def test_daneben_zahlen_von_hand():
    def v(fertig, kreis):
        return {"vorbei": {"laeufe": 100, K.FERTIG: fertig, K.KREISFAHRT: kreis}}

    ring = {6: v(82, 18), 9: v(0, 100), 12: v(0, 99)}
    z = E.daneben_zahlen(ring, {"zustaende": 5, "im_kaefig": 2, "kaefig_ab": 1})
    assert (z["ab_n"], z["nicht_fertig"], z["kreisfahrten"], z["flotten"]) == (9, 200, 199, [6, 9, 12])
