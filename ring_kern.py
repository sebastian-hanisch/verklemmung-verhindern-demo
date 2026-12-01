"""Ereignisdiskreter Einbahnring: Containerbrücken, Fahrzeuge, Blockkräne. Zeiten in ganzen Ticks zu 1/300 s.

Vorrangregel: Ereignisse werden nach (Zeit, Rang der Ereignisart, laufende Nummer) behandelt. Was ein Ereignis unmittelbar auslöst
(eine freie Zelle, ein freier Platz wird weitergegeben), geschieht innerhalb dieses Ereignisses.

Der Kern zieht keine Zufallszahlen: Er bekommt die Aufträge fertig als `Auftraege`. Was an einer vollen Station geschieht, entscheidet
eine **Regel** (Schnittstelle `Regel`). Die Datei hängt von keinem anderen Modul dieser Demo ab.

Vier Ausgänge eines Laufs (Funktion `endzustand`), die getrennt erkannt und gezählt werden:
  FERTIG      alle Container übergeben und kein Fahrzeug hat noch einen Auftrag
  STILLSTAND  außer der Überwachung ist die Ereignisliste leer: Es kann nie mehr etwas geschehen
  KREISFAHRT  Fahrzeuge fahren, aber jede Brücke mit offenen Containern ist nachweislich für immer zu (`bruecke_zu`)
  ABBRUCH     eine Zeit- oder Schrittgrenze hat den Lauf beendet, ohne dass einer der Nachweise oben vorliegt
"""

import heapq
from collections import deque
from dataclasses import dataclass, field
from fractions import Fraction

TICKS_JE_S = 300
UEBERGABE_TICKS = 20 * TICKS_JE_S               # Brücke und Fahrzeug gemeinsam
UMSCHLAG_TICKS = 30 * TICKS_JE_S                # Blockkran und Fahrzeug gemeinsam
KRANFAHRT_TICKS = 480                           # 1,6 s je Stellplatzabstand
UEBERWACHUNG_TICKS = 3600 * TICKS_JE_S          # 3 600 s ohne Übergabe
GESCHWINDIGKEIT_M_S = 6
ABSTAND_BRUECKEN_M, ABSTAND_BLOECKE_M, VERBINDUNG_M = 60, 80, 150
STELLPLAETZE = 30
UNBEGRENZT = 10**6

LADEN, LOESCHEN = "laden", "loeschen"
NIMM, WARTE, WEITER, FLAECHE = "nimm", "warte", "weiter", "flaeche"
FERTIG, STILLSTAND, KREISFAHRT, ABBRUCH = "fertig", "stillstand", "kreisfahrt", "abbruch"

# Rang der Ereignisarten (kleiner zuerst bei gleicher Zeit)
R_UEBERGABE_ENDE, R_BRUECKE_BEREIT, R_KRAN_GIBT_FREI, R_KRAN_FREI, R_ZELLE_ENDE, R_PLATZ_NUTZBAR, R_UEBERWACHUNG = 0, 1, 2, 3, 4, 5, 9


@dataclass(frozen=True, kw_only=True)
class Konfig:
    q: int = 3                      # Containerbrücken
    b: int = 4                      # Stapelblöcke, je ein Blockkran
    n: int = 12                     # Fahrzeuge
    je_bruecke: int = 100           # Container je Brücke
    betrieb: str = LADEN
    s: int = 2                      # Warteplätze je Station neben der Spur
    zellenlaenge: int = 20          # m, ein Fahrzeug je Zelle
    gruppe: int = 1                 # Spielraum in der Ladefolge (nur Laden)
    spur_begrenzt: bool = True      # False: Vergleichsring ohne Zellenbelegung
    max_ereignisse: int = 3_000_000
    fenster_ticks: int = UEBERWACHUNG_TICKS


@dataclass(frozen=True)
class Auftraege:
    """Alle Zufallsgrößen je Container, `[brücke][k]`, Zeiten in ganzen Ticks."""

    schiff: tuple          # Schiffsseite der Brücke
    allein: tuple          # Blockkran allein
    stellplatz: tuple      # Stellplatz im Block, 0..29
    block: tuple           # Quellblock (Laden) bzw. Zielblock (Löschen)


@dataclass(frozen=True)
class Geometrie:
    zellen: int
    station_zelle: tuple   # Station -> Zelle; Stationen 0..q-1 sind Brücken, q..q+b-1 Blöcke


def abschnitt_zellen(meter, zellenlaenge):
    """Zellen eines Abschnitts: Meter / Zellenlänge, zur nächsten ganzen Zahl gerundet (genau die Hälfte: zur geraden), mindestens 1."""
    return max(1, round(Fraction(meter, zellenlaenge)))


def ring_geometrie(q, b, zellenlaenge):
    """Einbahnring: die Brücken in Fahrtrichtung, eine Verbindung, die Blöcke, eine Verbindung zurück zu Zelle 0."""
    stationen, pos = [], 0
    for i in range(q):
        stationen.append(pos)
        pos += abschnitt_zellen(ABSTAND_BRUECKEN_M if i < q - 1 else VERBINDUNG_M, zellenlaenge)
    for i in range(b):
        stationen.append(pos)
        pos += abschnitt_zellen(ABSTAND_BLOECKE_M if i < b - 1 else VERBINDUNG_M, zellenlaenge)
    return Geometrie(pos, tuple(stationen))


def zellenzeit(zellenlaenge):
    """Fahrzeit durch eine Zelle in Ticks (bei 6 m/s: 500 / 1 000 / 2 000 Ticks für 10 / 20 / 40 m)."""
    return zellenlaenge * (TICKS_JE_S // GESCHWINDIGKEIT_M_S)       # 300 Ticks/s bei 6 m/s: 50 Ticks je Meter


def ereignis_schluessel(zeit, rang, nummer):
    """Vorrangregel: erst die Zeit, dann der Rang der Ereignisart, dann die laufende Nummer."""
    return (zeit, rang, nummer)


def waehle_bruecke(kandidaten, unterwegs, wege):
    """Unter den zulässigen Brücken die mit den wenigsten Containern unterwegs, dann der kürzere Weg, dann die kleinere Nummer."""
    return min(kandidaten, key=lambda i: (unterwegs[i], wege[i], i))


def endzustand(alles_erledigt, ereignisse_offen, alle_offenen_zu, faehrt, schrittgrenze=False):
    """Einordnung eines beendeten Laufs. Eine Grenze allein ergibt nie Stillstand oder Kreisfahrt."""
    if alles_erledigt:
        return FERTIG
    if schrittgrenze:
        return ABBRUCH
    if not ereignisse_offen:
        return STILLSTAND
    if alle_offenen_zu and faehrt:
        return KREISFAHRT
    return ABBRUCH


class Regel:
    """Schnittstelle für alles, was an Plätzen, bei der Vergabe und nach Übergaben entschieden wird.

    Die Grundform ist „auf der Spur warten“. `raeumt_plaetze = True` muss jede Regel setzen, die Fahrzeuge von Plätzen nimmt:
    Dann ist eine volle Brücke nicht mehr für immer zu, und `bruecke_zu` gilt nicht."""

    raeumt_plaetze = False

    def zugang(self, sim, v, station):
        """Antwort für ein Fahrzeug am Ende seiner Zellenzeit in der Zielzelle: NIMM, WARTE, WEITER oder FLAECHE."""
        return NIMM if sim.platz_ist_frei(station) else WARTE

    def darf_vergeben(self, sim, bruecke):
        """Darf von dieser Brücke jetzt ein weiterer Container vergeben werden?"""
        return True

    def nach_uebergabe(self, sim, bruecke):
        """Nach jeder Übergabe an einer Brücke (nach der neuen Vergabe)."""

    def platz_frei(self, sim, station):
        """Ein Platz wird frei. True, wenn die Regel ihn selbst vergeben hat."""
        return False

    def ankunft_bruecke(self, sim, v, bruecke):
        """Ein Fahrzeug hat einen Platz an einer Brücke genommen."""

    def platz_nutzbar(self, sim, station):
        """Ereignis mit Rang 5: ein geräumter Platz ist wieder nutzbar."""
        sim.platz_freigeben(station)


@dataclass
class Fahrzeug:
    nr: int
    ort: int                      # letzte Station
    frisch: bool = True           # steht noch am Startblock und ist nie gefahren
    zelle: int | None = None
    platz: int | None = None      # Station, an der es einen Warteplatz belegt
    ziel: int | None = None
    bruecke: int = -1             # Brücke des Auftrags, -1 ohne Auftrag
    container: int = -1           # Containernummer, -1 solange unbekannt (Löschen vor der Übergabe)
    wartet: tuple | None = None   # worauf es wartet; None: es fährt oder wird bedient
    zustand: str = "aktiv"        # "aktiv" | "parkt" | "flaeche" | "weg"
    runden: int = 0


@dataclass
class Bruecke:
    nr: int
    bereit: bool = False
    in_uebergabe: int | None = None          # Fahrzeugnummer
    uebergeben: int = 0
    vergeben: int = 0
    unterwegs: int = 0                       # vergeben und noch nicht übergeben
    wartende: dict = field(default_factory=dict)   # Fahrzeugnummer -> Containernummer, in Ankunftsfolge
    erledigt: set = field(default_factory=set)     # übergebene Containernummern


@dataclass
class Blockkran:
    belegt: bool = False
    stellplatz: int = 0
    schlange: deque = field(default_factory=deque)


@dataclass
class Ergebnis:
    ausgang: str
    ende_ticks: int
    grund: str                      # "leer" | "zeitgrenze" | "schrittgrenze"
    uebergaben: int
    gesamt: int
    letzte_uebergabe: int
    abschluesse: list               # je Container: Zeitpunkt, an dem er fertig ist (Laden: Übergabe + Schiffsseite)
    ereignisse: int
    runden: int
    zu_ticks: int | None            # erste Brücke für immer zu (Laden)
    zu_bruecke: int | None
    uebergaben_bei_zu: int | None
    geschlossen: tuple              # am Ende für immer geschlossene Brücken
    max_unterwegs: int
    ueber_s_nach_vergabeende: bool | None   # beim ersten "mehr als s unterwegs": hatte eine Brücke schon alles vergeben?
    bewegungen_nach_letzter: int    # Zellenwechsel nach der letzten Übergabe
    zaehler: dict
    protokoll: list | None


class Ring:
    def __init__(self, konfig, auftraege, regel=None, protokoll=False, beobachter=None):
        if konfig.betrieb not in (LADEN, LOESCHEN):
            raise ValueError(f"unbekannter Betrieb: {konfig.betrieb}")
        if konfig.gruppe < 1 or konfig.s < 1 or konfig.n < 0:
            raise ValueError("Gruppe und Plätze mindestens 1, Fahrzeuge nicht negativ")
        self.k = konfig
        self.a = auftraege
        self.regel = regel if regel is not None else Regel()
        self.beobachter = beobachter
        self.geo = ring_geometrie(konfig.q, konfig.b, konfig.zellenlaenge)
        self.tau = zellenzeit(konfig.zellenlaenge)
        self.t = 0
        self.liste = []                 # Ereignisliste (Heap)
        self.nummer = 0
        self.offene_ereignisse = 0      # ohne Überwachung
        self.zellen = [None] * self.geo.zellen          # Zelle -> Fahrzeugnummer
        self.durchfahrt = {}            # Zelle -> Fahrzeug in der Zelle davor, das hineinwill
        self.ausfahrt = {}              # Zelle -> Schlange der Fahrzeuge, die von neben der Spur hineinwollen
        stationen = konfig.q + konfig.b
        self.halter = [[] for _ in range(stationen)]    # Station -> Fahrzeuge auf Plätzen (None: gerade geräumt, noch nicht nutzbar)
        self.platzschlange = [deque() for _ in range(stationen)]
        self.flaeche = [[] for _ in range(stationen)]
        self.bruecken = [Bruecke(i) for i in range(konfig.q)]
        self.kraene = [Blockkran() for _ in range(konfig.b)]
        self.fahrzeuge = [Fahrzeug(i, konfig.q + i % konfig.b) for i in range(konfig.n)]
        self.geparkt = deque()
        self.abschluesse = []
        self.letzte_uebergabe = 0
        self.ereignisse = 0
        self.bewegungen_nach_letzter = 0
        self.zu_ticks = self.zu_bruecke = self.uebergaben_bei_zu = None
        self.max_unterwegs = 0
        self.ueber_s_nach_vergabeende = None
        self.neu_wartend = []           # Knoten ("F", nr) / ("B", q), die im laufenden Ereignis zu warten begannen
        self.protokoll = [] if protokoll else None
        self.zaehler = dict.fromkeys(("warten_auf_platz", "weiterfahren", "geparkt", "geweckt", "durchfahrt_wartet",
                                      "ausfahrt_wartet", "durchfahrt_vor_ausfahrt", "nachruecken_auf_platz",
                                      "ausser_der_reihe", "startankunft", "ausgeschieden", "auf_flaeche"), 0)

    # ------------------------------------------------------------------ Ereignisliste

    def plane(self, zeit, rang, art, *daten):
        self.nummer += 1
        heapq.heappush(self.liste, (ereignis_schluessel(zeit, rang, self.nummer), art, daten))
        if rang != R_UEBERWACHUNG:
            self.offene_ereignisse += 1

    def log(self, art, *daten):
        if self.protokoll is not None:
            self.protokoll.append((self.t, art) + daten)

    # ------------------------------------------------------------------ Spur und Plätze

    def folgezelle(self, zelle):
        return (zelle + 1) % self.geo.zellen

    def weg_ticks(self, von_station, nach_station):
        """Fahrzeit ohne Stau von Station zu Station (vorwärts auf dem Ring)."""
        return ((self.geo.station_zelle[nach_station] - self.geo.station_zelle[von_station]) % self.geo.zellen) * self.tau

    def platz_ist_frei(self, station):
        return len(self.halter[station]) < self.k.s

    def zelle_anfordern(self, v, c, durchfahrt):
        """Eine Zelle wird nur betreten, wenn sie frei ist; sonst wartet das Fahrzeug (Durchfahrt oder Ausfahrt)."""
        if self.k.spur_begrenzt and self.zellen[c] is not None:
            if durchfahrt:
                self.durchfahrt[c] = v.nr
                v.wartet = ("zelle", c)
                self.zaehler["durchfahrt_wartet"] += 1
            else:
                self.ausfahrt.setdefault(c, deque()).append(v.nr)
                v.wartet = ("ausfahrt", c)
                self.zaehler["ausfahrt_wartet"] += 1
            self.neu_wartend.append(("F", v.nr))
            return
        self.betrete_zelle(v, c)

    def betrete_zelle(self, v, c):
        """Einfahren; erst danach werden die verlassene Zelle bzw. der verlassene Platz frei."""
        alte_zelle, alter_platz = v.zelle, v.platz
        if self.k.spur_begrenzt:
            self.zellen[c] = v.nr
        v.zelle, v.platz, v.wartet, v.frisch = c, None, None, False
        self.bewegungen_nach_letzter += 1
        self.log("ausfahrt" if alte_zelle is None else "fahrt", v.nr, c)
        self.plane(self.t + self.tau, R_ZELLE_ENDE, "zelle_ende", v.nr)
        if alte_zelle is not None:
            self.zelle_freigeben(alte_zelle)
        if alter_platz is not None:
            self.halter[alter_platz].remove(v.nr)
            self.platz_freigeben(alter_platz)

    def zelle_freigeben(self, c):
        """Eine freie Zelle bekommt zuerst das Fahrzeug aus der Zelle davor, sonst die älteste wartende Ausfahrt."""
        if not self.k.spur_begrenzt:
            return
        self.zellen[c] = None
        nr = self.durchfahrt.pop(c, None)
        if nr is not None:
            if self.ausfahrt.get(c):
                self.zaehler["durchfahrt_vor_ausfahrt"] += 1
        elif self.ausfahrt.get(c):
            nr = self.ausfahrt[c].popleft()
        if nr is not None:
            self.betrete_zelle(self.fahrzeuge[nr], c)

    def platz_nehmen(self, v, station, art="platz"):
        """Von der Spur auf einen Warteplatz: Der Platz zählt als belegt, die Zelle wird sofort frei, dann ist das Fahrzeug angekommen."""
        if len(self.halter[station]) >= self.k.s:
            raise RuntimeError("kein freier Platz")
        self.halter[station].append(v.nr)
        zelle = v.zelle
        v.platz, v.zelle, v.ort, v.wartet = station, None, station, None
        self.log(art, v.nr, station)
        if zelle is not None:
            self.zelle_freigeben(zelle)
        self.angekommen(v)

    def platz_freigeben(self, station):
        """Ein freier Platz geht an das Fahrzeug, das an dieser Station am längsten auf der Spur darauf wartet."""
        if self.regel.platz_frei(self, station):
            return
        if self.platzschlange[station] and self.platz_ist_frei(station):
            self.zaehler["nachruecken_auf_platz"] += 1
            self.platz_nehmen(self.fahrzeuge[self.platzschlange[station].popleft()], station)

    def zellenzeit_endet(self, v):
        """Am Ziel entscheidet die Regel über den Zugang, sonst will das Fahrzeug in die nächste Zelle."""
        if v.zelle != self.geo.station_zelle[v.ziel]:
            self.zelle_anfordern(v, self.folgezelle(v.zelle), durchfahrt=True)
            return
        station = v.ziel
        aktion = self.regel.zugang(self, v, station)
        if aktion == NIMM:
            self.platz_nehmen(v, station, art="ankunft_platz")
        elif aktion == WARTE:
            v.wartet = ("platz", station)
            self.platzschlange[station].append(v.nr)
            self.zaehler["warten_auf_platz"] += 1
            self.log("ankunft_will", v.nr, station)
            self.neu_wartend.append(("F", v.nr))
        elif aktion == WEITER:
            v.runden += 1
            self.zaehler["weiterfahren"] += 1
            self.log("ankunft_vorbei", v.nr, station)
            self.zelle_anfordern(v, self.folgezelle(v.zelle), durchfahrt=True)
        elif aktion == FLAECHE:
            self.auf_flaeche(v, station)
        else:
            raise ValueError(f"unbekannte Antwort der Regel: {aktion}")

    # ------------------------------------------------------------------ Fläche neben der Spur (nur für Regeln, die sie benutzen)

    def auf_flaeche(self, v, station):
        """Das Fahrzeug verlässt die Spur auf eine unbegrenzte Fläche neben der Station."""
        zelle = v.zelle
        v.zelle, v.ort, v.zustand, v.wartet = None, station, "flaeche", ("flaeche", station)
        self.flaeche[station].append(v.nr)
        self.zaehler["auf_flaeche"] += 1
        self.log("flaeche", v.nr, station)
        if zelle is not None:
            self.zelle_freigeben(zelle)

    def von_flaeche(self, v, station):
        """Von der Fläche auf einen freien Warteplatz."""
        self.flaeche[station].remove(v.nr)
        v.zustand = "aktiv"
        self.platz_nehmen(v, station, art="von_flaeche")

    def raeume_platz(self, v, verzoegerung):
        """Ein wartendes Fahrzeug von seinem Brückenplatz auf die Fläche setzen; der Platz ist erst nach `verzoegerung` Ticks nutzbar."""
        station = v.platz
        self.bruecken[station].wartende.pop(v.nr)
        self.halter[station][self.halter[station].index(v.nr)] = None
        v.platz, v.zustand, v.wartet = None, "flaeche", ("flaeche", station)
        self.flaeche[station].append(v.nr)
        self.log("geraeumt", v.nr, station)
        self.plane(self.t + verzoegerung, R_PLATZ_NUTZBAR, "platz_nutzbar", station)

    def _platz_nutzbar(self, station):
        self.halter[station].remove(None)
        self.regel.platz_nutzbar(self, station)

    # ------------------------------------------------------------------ Aufträge

    def offene_bruecken(self):
        """Brücken mit noch nicht vergebenen Containern."""
        return [i for i, br in enumerate(self.bruecken) if br.vergeben < self.k.je_bruecke]

    def zulaessige_bruecken(self):
        return [i for i in self.offene_bruecken() if self.regel.darf_vergeben(self, i)]

    def entscheide_auftrag(self, v):
        """("auftrag", q, k, block) | ("parkt",) | ("weg",) für ein freies Fahrzeug."""
        if not self.offene_bruecken():
            return ("weg",)
        kandidaten = self.zulaessige_bruecken()
        if not kandidaten:
            return ("parkt",)
        wege = {i: self.weg_ticks(v.ort, i) for i in kandidaten}
        q = waehle_bruecke(kandidaten, [br.unterwegs for br in self.bruecken], wege)
        k = self.bruecken[q].vergeben
        return ("auftrag", q, k, self.a.block[q][k] if self.k.betrieb == LADEN else -1)

    def buche_auftrag(self, v, entscheidung):
        """Zähler und Fahrzeugdaten setzen, noch ohne Bewegung."""
        v.bruecke = v.container = -1
        v.ziel = None
        if entscheidung[0] != "auftrag":
            return
        _, q, k, blk = entscheidung
        br = self.bruecken[q]
        br.vergeben += 1
        br.unterwegs += 1
        v.bruecke = q
        if self.k.betrieb == LADEN:
            v.container, v.ziel = k, self.k.q + blk
        else:
            v.ziel = q
        if br.unterwegs > self.max_unterwegs:
            self.max_unterwegs = br.unterwegs
        if br.unterwegs > self.k.s and self.ueber_s_nach_vergabeende is None:
            self.ueber_s_nach_vergabeende = any(b.vergeben >= self.k.je_bruecke for b in self.bruecken)

    def fuehre_auftrag_aus(self, v, entscheidung):
        if entscheidung[0] == "parkt":
            self.parke(v)
        elif entscheidung[0] == "weg":
            self.ausscheiden(v)
        else:
            self.fahre_los(v)

    def vergib(self, v):
        entscheidung = self.entscheide_auftrag(v)
        self.buche_auftrag(v, entscheidung)
        self.log("auftrag", v.nr, entscheidung)
        self.fuehre_auftrag_aus(v, entscheidung)

    def _platz_verlassen(self, v):
        """Ein Fahrzeug ohne Fahrt gibt seinen Platz frei."""
        station, v.platz = v.platz, None
        if station is not None:
            self.halter[station].remove(v.nr)
            self.platz_freigeben(station)

    def parke(self, v):
        """Ohne zulässigen Auftrag neben der Spur parken."""
        v.zustand, v.wartet = "parkt", ("parkt",)
        self.geparkt.append(v.nr)
        self.zaehler["geparkt"] += 1
        self._platz_verlassen(v)

    def ausscheiden(self, v):
        """Nichts mehr zu vergeben: Das Fahrzeug verlässt das System."""
        v.zustand, v.wartet = "weg", None
        self.zaehler["ausgeschieden"] += 1
        self._platz_verlassen(v)

    def wecke_geparkte(self):
        """Geparkte in der Reihenfolge ihres Parkens bedienen, solange ein Auftrag zulässig ist oder nichts mehr zu vergeben ist."""
        while self.geparkt and (self.zulaessige_bruecken() or not self.offene_bruecken()):
            v = self.fahrzeuge[self.geparkt.popleft()]
            v.zustand, v.wartet = "aktiv", None
            entscheidung = self.entscheide_auftrag(v)
            self.buche_auftrag(v, entscheidung)
            self.zaehler["geweckt"] += 1
            self.log("aufwecken", v.nr, entscheidung)
            self.fuehre_auftrag_aus(v, entscheidung)

    def fahre_los(self, v):
        """Von neben der Spur zum Ziel; die Ausfahrt führt in die Zelle hinter der Station. Startregel: erstes Ziel am Startblock."""
        if v.ort == v.ziel:
            if not v.frisch:
                raise RuntimeError("Ziel gleich Ort ist nur beim ersten Auftrag möglich")
            v.frisch = False
            self.zaehler["startankunft"] += 1
            self.angekommen(v)
            return
        self.zelle_anfordern(v, self.folgezelle(self.geo.station_zelle[v.ort]), durchfahrt=False)

    def angekommen(self, v):
        v.ort = v.ziel
        if v.ziel < self.k.q:
            br = self.bruecken[v.ziel]
            br.wartende[v.nr] = v.container
            v.wartet = ("uebergabe", br.nr)
            self.versuche_uebergabe(br.nr)
            if v.wartet is not None and v.wartet[0] == "uebergabe":
                self.neu_wartend.append(("F", v.nr))
            self.regel.ankunft_bruecke(self, v, br.nr)
            self.merke_geschlossen(br.nr)
        else:
            blk = v.ziel - self.k.q
            v.wartet = ("kran", blk)
            self.kraene[blk].schlange.append(v.nr)
            self.kran_beginnt(blk)

    # ------------------------------------------------------------------ Brücken

    def laufende_gruppe(self, q):
        """Nummern der Container, die die Brücke als nächste übernehmen darf (Laden)."""
        br, g = self.bruecken[q], self.k.gruppe
        anfang = br.uebergeben // g * g
        return [k for k in range(anfang, min(anfang + g, self.k.je_bruecke)) if k not in br.erledigt]

    def bruecke_zu(self, q):
        """Nachweis „für immer zu“ (nur Laden): Alle s Plätze halten Fahrzeuge, die auf die Übergabe warten, und keines davon bringt
        einen Container der laufenden Gruppe. Ein Platz wird erst nach der Übergabe seines Fahrzeugs frei, und die setzt eine
        Übergabe aus der laufenden Gruppe voraus, deren Fahrzeug keinen Platz bekommt."""
        br = self.bruecken[q]
        if self.k.betrieb != LADEN or self.regel.raeumt_plaetze or br.uebergeben >= self.k.je_bruecke:
            return False
        if br.in_uebergabe is not None or len(br.wartende) < self.k.s:
            return False
        gruppe = br.uebergeben // self.k.gruppe
        return all(k // self.k.gruppe != gruppe for k in br.wartende.values())

    def merke_geschlossen(self, q):
        if self.zu_ticks is None and self.bruecke_zu(q):
            self.zu_ticks, self.zu_bruecke = self.t, q
            self.uebergaben_bei_zu = sum(br.uebergeben for br in self.bruecken)
            self.log("bruecke_zu", q)

    def bruecke_wird_bereit(self, q):
        self.bruecken[q].bereit = True
        self.log("bereit", q)
        self.versuche_uebergabe(q)

    def versuche_uebergabe(self, q):
        """Laden: die kleinste wartende Nummer der laufenden Gruppe; Löschen: das am längsten wartende Fahrzeug."""
        br = self.bruecken[q]
        if not br.bereit or br.in_uebergabe is not None or br.uebergeben >= self.k.je_bruecke:
            return
        if self.k.betrieb == LADEN:
            gruppe = br.uebergeben // self.k.gruppe
            passend = [(k, nr) for nr, k in br.wartende.items() if k // self.k.gruppe == gruppe]
            if not passend:
                self.neu_wartend.append(("B", q))
                return
            k, nr = min(passend)
            if k != br.uebergeben:
                self.zaehler["ausser_der_reihe"] += 1
        else:
            if not br.wartende:
                self.neu_wartend.append(("B", q))
                return
            nr = next(iter(br.wartende))
            k = br.uebergeben
        br.wartende.pop(nr)
        br.in_uebergabe = nr
        v = self.fahrzeuge[nr]
        v.wartet = None
        v.container = k
        self.log("uebergabe_start", nr, q, k)
        self.plane(self.t + UEBERGABE_TICKS, R_UEBERGABE_ENDE, "uebergabe_ende", nr, q, k)

    def uebergabe_endet(self, nr, q, k):
        br, v = self.bruecken[q], self.fahrzeuge[nr]
        br.in_uebergabe, br.bereit = None, False
        br.uebergeben += 1
        br.unterwegs -= 1
        br.erledigt.add(k)
        self.letzte_uebergabe = self.t
        self.bewegungen_nach_letzter = 0
        if self.k.betrieb == LADEN:
            fertig = self.t + self.a.schiff[q][k]
            self.abschluesse.append(fertig)
            if br.uebergeben < self.k.je_bruecke:
                self.plane(fertig, R_BRUECKE_BEREIT, "bereit", q)
            entscheidung = self.entscheide_auftrag(v)
            self.buche_auftrag(v, entscheidung)
            self.log("uebergabe_ende", nr, q, k, entscheidung)
            self.fuehre_auftrag_aus(v, entscheidung)
            self.wecke_geparkte()
        else:
            self.abschluesse.append(self.t)
            if br.uebergeben < self.k.je_bruecke:
                self.plane(self.t + self.a.schiff[q][br.uebergeben], R_BRUECKE_BEREIT, "bereit", q)
            v.container = k
            v.ziel = self.k.q + self.a.block[q][k]
            self.log("uebergabe_ende", nr, q, k, ("block", v.ziel - self.k.q))
            self.fahre_los(v)
        self.regel.nach_uebergabe(self, q)
        self.merke_geschlossen(q)

    # ------------------------------------------------------------------ Blockkräne

    def kran_zeiten(self, nr, blk):
        """(Ticks bis das Fahrzeug fertig ist, Ticks bis der Kran frei ist) ab Beginn der Bedienung."""
        v, kran = self.fahrzeuge[nr], self.kraene[blk]
        k = v.container
        platz = self.a.stellplatz[v.bruecke][k]
        fahrt = KRANFAHRT_TICKS * abs(platz - kran.stellplatz)
        allein = self.a.allein[v.bruecke][k]
        if self.k.betrieb == LADEN:
            dauer = fahrt + allein + UMSCHLAG_TICKS
            return dauer, dauer, platz
        fahrzeug_frei = fahrt + UMSCHLAG_TICKS
        return fahrzeug_frei, fahrzeug_frei + allein, platz

    def kran_beginnt(self, blk):
        """Der freie Blockkran nimmt das Fahrzeug, das am längsten wartet."""
        kran = self.kraene[blk]
        if kran.belegt or not kran.schlange:
            return
        nr = kran.schlange.popleft()
        gibt_frei, frei, platz = self.kran_zeiten(nr, blk)
        kran.belegt, kran.stellplatz = True, platz
        self.fahrzeuge[nr].wartet = None
        self.log("kran_start", nr, blk, self.t + gibt_frei, self.t + frei)
        self.plane(self.t + gibt_frei, R_KRAN_GIBT_FREI, "kran_gibt_frei", nr, blk)
        self.plane(self.t + frei, R_KRAN_FREI, "kran_frei", blk)

    def kran_gibt_frei(self, nr, blk):
        v = self.fahrzeuge[nr]
        if self.k.betrieb == LADEN:
            v.ziel = v.bruecke
            self.log("kran", nr, blk, None)
            self.fahre_los(v)
        else:
            entscheidung = self.entscheide_auftrag(v)
            self.buche_auftrag(v, entscheidung)
            self.log("kran", nr, blk, entscheidung)
            self.fuehre_auftrag_aus(v, entscheidung)

    def kran_ist_frei(self, blk):
        self.kraene[blk].belegt = False
        self.log("kran_frei", blk)
        self.kran_beginnt(blk)

    # ------------------------------------------------------------------ Ablauf

    def starte(self):
        """Zeit 0: erste Bereit-Zeitpunkte der Brücken vormerken, dann die Fahrzeuge der Nummer nach mit Aufträgen versorgen."""
        for q in range(self.k.q):
            erste = 0 if self.k.betrieb == LADEN else self.a.schiff[q][0]
            self.plane(erste, R_BRUECKE_BEREIT, "bereit", q)
        for v in self.fahrzeuge:
            self.vergib(v)
        self.plane(self.k.fenster_ticks, R_UEBERWACHUNG, "ueberwachung")
        if self.beobachter is not None:
            self.beobachter.nach_ereignis(self)
        self.neu_wartend.clear()

    def behandle(self, art, daten):
        if art == "zelle_ende":
            self.zellenzeit_endet(self.fahrzeuge[daten[0]])
        elif art == "uebergabe_ende":
            self.uebergabe_endet(*daten)
        elif art == "bereit":
            self.bruecke_wird_bereit(*daten)
        elif art == "kran_gibt_frei":
            self.kran_gibt_frei(*daten)
        elif art == "kran_frei":
            self.kran_ist_frei(*daten)
        elif art == "platz_nutzbar":
            self._platz_nutzbar(*daten)
        else:
            raise ValueError(art)

    def alles_erledigt(self):
        """Alle Container übergeben, und kein Fahrzeug hat noch einen Auftrag."""
        return (all(br.uebergeben >= self.k.je_bruecke for br in self.bruecken)
                and all(v.bruecke < 0 for v in self.fahrzeuge))

    def geschlossene_bruecken(self):
        return tuple(q for q in range(self.k.q) if self.bruecke_zu(q))

    def alle_offenen_zu(self):
        offen = [q for q in range(self.k.q) if self.bruecken[q].uebergeben < self.k.je_bruecke]
        return bool(offen) and all(self.bruecke_zu(q) for q in offen)

    def faehrt(self):
        """Mindestens ein Fahrzeug ist auf der Spur in Bewegung, und seit der letzten Übergabe gab es Zellenwechsel."""
        return self.bewegungen_nach_letzter > 0 and any(v.zelle is not None and v.wartet is None for v in self.fahrzeuge)

    def laufe(self):
        self.starte()
        grund = "leer"
        while self.offene_ereignisse:
            (zeit, rang, _), art, daten = heapq.heappop(self.liste)
            if rang == R_UEBERWACHUNG:
                faellig = self.letzte_uebergabe + self.k.fenster_ticks
                if zeit >= faellig:
                    self.t = zeit
                    grund = "zeitgrenze"
                    break
                self.plane(faellig, R_UEBERWACHUNG, "ueberwachung")
                continue
            self.offene_ereignisse -= 1
            self.t = zeit
            self.behandle(art, daten)
            self.ereignisse += 1
            if self.beobachter is not None:
                self.beobachter.nach_ereignis(self)
            self.neu_wartend.clear()
            if self.ereignisse >= self.k.max_ereignisse and self.offene_ereignisse:
                grund = "schrittgrenze"
                break
        return self.ergebnis(grund)

    def ergebnis(self, grund):
        ausgang = endzustand(self.alles_erledigt(), self.offene_ereignisse > 0, self.alle_offenen_zu(), self.faehrt(),
                             schrittgrenze=grund == "schrittgrenze")
        return Ergebnis(
            ausgang=ausgang, ende_ticks=self.t, grund=grund,
            uebergaben=sum(br.uebergeben for br in self.bruecken), gesamt=self.k.q * self.k.je_bruecke,
            letzte_uebergabe=self.letzte_uebergabe, abschluesse=sorted(self.abschluesse), ereignisse=self.ereignisse,
            runden=sum(v.runden for v in self.fahrzeuge), zu_ticks=self.zu_ticks, zu_bruecke=self.zu_bruecke,
            uebergaben_bei_zu=self.uebergaben_bei_zu, geschlossen=self.geschlossene_bruecken(),
            max_unterwegs=self.max_unterwegs, ueber_s_nach_vergabeende=self.ueber_s_nach_vergabeende,
            bewegungen_nach_letzter=self.bewegungen_nach_letzter, zaehler=dict(self.zaehler), protokoll=self.protokoll)


def simuliere(konfig, auftraege, regel=None, **kw):
    return Ring(konfig, auftraege, regel, **kw).laufe()
