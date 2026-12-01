"""Gegenprobe: Jeder Schritt eines zeitlichen Laufs muss im zeitlosen Modell (`vkv_zustand`) erlaubt sein.

Aus dem Protokoll wird Eintrag für Eintrag der Zustand des zeitlosen Modells fortgeschrieben. Für jeden Eintrag muss es dort einen
Schritt gleichen Namens für dasselbe Fahrzeug geben, der zum protokollierten Ergebnis führt. Weil das zeitlose Modell die Bedingungen
der Regeln selbst enthält, fällt so auf, wenn eine Regel im zeitlichen Lauf eine andere ist. Am Ende eines Stillstands darf das zeitlose
Modell keinen Schritt mehr kennen: So fiele auch ein vergessenes Aufwecken oder Nachrücken auf."""

from dataclasses import dataclass

import ring_zustand as RZ
import vkv_zustand as Z
from ring_pruefer import _stationszellen

OHNE_SCHRITT = ("uebergabe_start", "kran_start", "kran_frei", "bruecke_zu", "kern_entsteht", "auftrag")


@dataclass
class Probe:
    fehler: str | None            # erste Abweichung, sonst None
    schritte: int                 # nachvollzogene Schritte
    zustand: tuple | None         # Endzustand des zeitlosen Modells
    fall: Z.Fall
    weitere_schritte: int | None  # Zahl möglicher Schritte im Endzustand


def fall_aus(konfig, auftraege, regel, grenze=None):
    stationen, zellen = _stationszellen(konfig.q, konfig.b, konfig.zellenlaenge)
    return Z.fall(regel, zellen, stationen[:konfig.q], stationen[konfig.q:], konfig.s, konfig.je_bruecke, konfig.n, grenze=grenze,
                  blockplan=auftraege.block)


def _nach_auftrag(fall, lage, ort, entscheidung, frisch=False):
    """Fahrzeugtupel, das nach einer protokollierten Entscheidung an Station `ort` entstehen muss."""
    if entscheidung[0] == "parkt":
        return RZ.fahrzeug(RZ.PARKT, ort)
    if entscheidung[0] == "weg":
        return RZ.WEG_FAHRZEUG
    _, q, k, blk = entscheidung
    ziel = fall.q + blk
    phase = RZ.BEDIENUNG if (frisch and ziel == ort) else RZ.AUSFAHRT
    return RZ.fahrzeug(lage, ort, ziel, q, k, blk, phase)


def uebersetze(konfig, auftraege, protokoll, regel, grenze=None):
    """Das Protokoll eines Laufs mit Laden im zeitlosen Modell nachvollziehen."""
    fall = fall_aus(konfig, auftraege, regel, grenze)
    fz = {}
    null = (0,) * fall.q
    vergeben = null
    start = [e for e in protokoll if e[1] == "auftrag"]
    if [e[2] for e in start] != list(range(fall.fahrzeuge)):
        return Probe("Startvergabe nicht der Nummer nach", 0, None, fall, None)
    for i, eintrag in enumerate(start):
        ort = fall.q + i % fall.b
        moeglich = Z.auftraege(fall, ort, True, null, vergeben)
        soll = _nach_auftrag(fall, RZ.HOF, ort, eintrag[3], frisch=True)
        passend = [(v, a) for v, a in moeglich if v == soll]
        if not passend:
            return Probe(f"Startvergabe {eintrag[3]} für Fahrzeug {i} im zeitlosen Modell nicht möglich", 0, None, fall, None)
        fz[i], vergeben = passend[0]
    zustand = (tuple(sorted(fz.values())), null, vergeben, (False,) * fall.q)
    schritte = 0

    for eintrag in protokoll:
        art, daten = eintrag[1], eintrag[2:]
        if art in OHNE_SCHRITT:
            continue
        soll = alt = None
        nr = None
        if art == "bereit":
            name, alt = "bereit", daten[0]
        elif art == "platz_nutzbar":
            name, alt = "nutzbar", daten[0]
        else:
            nr = daten[0]
            alt = fz[nr]
            if art in ("fahrt", "ausfahrt"):
                name = art
                soll = (RZ.SPUR, daten[1]) + alt[2:6] + (RZ.OFFEN,)
            elif art in ("ankunft_platz", "platz", "von_flaeche"):
                name = {"ankunft_platz": "ankunft", "platz": "platz", "von_flaeche": "nachruecken"}[art]
                soll = (RZ.PLATZ, daten[1]) + alt[2:6] + (RZ.BEDIENUNG,)
            elif art in ("ankunft_will", "ankunft_vorbei"):
                name = "ankunft"
                soll = alt[:6] + (RZ.WILL if art == "ankunft_will" else RZ.VORBEI,)
            elif art == "flaeche":
                name = "ankunft"
                soll = (Z.FLAECHE, daten[1]) + alt[2:6] + (RZ.OFFEN,)
            elif art == "geraeumt":
                name = "raeumen"
                soll = (Z.FLAECHE, daten[1]) + alt[2:6] + (RZ.OFFEN,)
            elif art == "uebergabe_ende":
                name = "uebergabe"
                _, q, k, entscheidung = daten
                soll = _nach_auftrag(fall, RZ.PLATZ, q, entscheidung)
            elif art == "kran":
                name = "kran"
                soll = alt[:2] + (alt[3], alt[3], alt[4], alt[5], RZ.AUSFAHRT)
            elif art == "aufwecken":
                name = "aufwecken"
                soll = _nach_auftrag(fall, RZ.HOF, alt[1], daten[1], frisch=alt[1] >= fall.q)
            else:
                return Probe(f"Eintrag ohne Entsprechung: {art}", schritte, zustand, fall, None)
        treffer = None
        ohne_fahrzeug = name in ("bereit", "nutzbar")
        for n2, alt2, neu2, z2 in Z.nachfolger(fall, zustand):
            if n2 == name and alt2 == alt and (ohne_fahrzeug or neu2 == soll):
                treffer = z2
                break
        if treffer is None:
            return Probe(f"Schritt {art} {daten} bei t={eintrag[0]} ist im zeitlosen Modell nicht erlaubt", schritte, zustand, fall, None)
        zustand = treffer
        if nr is not None:
            fz[nr] = soll
        schritte += 1
    return Probe(None, schritte, zustand, fall, sum(1 for _ in Z.nachfolger(fall, zustand)))


def zaehler_passen(probe, sim):
    """Stimmen die Zähler der Brücken am Ende in beiden Modellen überein?"""
    _, uebergeben, vergeben, _ = probe.zustand
    return (list(uebergeben) == [br.uebergeben for br in sim.bruecken]
            and list(vergeben) == [br.vergeben for br in sim.bruecken])
