"""Verladen auf einem Einbahnring mit Schutzregeln (Zweitumsetzung allein nach SPEC.md).

Bauart:
* Kalender: je Zeitpunkt ein Fach, darin je Rang eine FIFO-Liste. Die "laufende Nummer"
  steckt in der Reihenfolge der Liste.
* Alles, was etwas weiteres auslösen kann, ist ein Generator. "yield teil(...)" heißt:
  teil mit allen Folgen vollständig ausführen, dann hier weitermachen. Ein eigener Stapel
  (Methode _ausfuehren) ersetzt die Rekursion.

Die Wahl an unklaren Stellen steht in UNKLARHEITEN.md (Nummern U1, U2, ...).
"""

from collections import deque
from fractions import Fraction
from heapq import heappop, heappush

TICKS_JE_SEKUNDE = 300
TICKS_JE_METER = 50                      # 6 m/s
UEBERGABE = 20 * TICKS_JE_SEKUNDE
KRAN_UEBERGABE = 30 * TICKS_JE_SEKUNDE
KRAN_JE_STELLPLATZ = 480
STILLSTAND = 3600 * TICKS_JE_SEKUNDE

R_UEBERGABE_ENDE, R_BRUECKE_BEREIT, R_KRAN_GIBT_FREI, R_KRAN_FREI = 0, 1, 2, 3
R_ZELLENZEIT, R_GERAEUMT = 4, 5

REGELN = ("warten", "fenster", "nie_warten", "zulassung", "flaeche",
          "reservierung", "aufloesen")


class Kalender:
    def __init__(self):
        self.faecher = {}                # Zeit -> {Rang: deque}
        self.zeiten = []                 # Haufen der belegten Zeitpunkte

    def vormerken(self, zeit, rang, schritt, wert):
        if zeit not in self.faecher:
            self.faecher[zeit] = {}
            heappush(self.zeiten, zeit)
        self.faecher[zeit].setdefault(rang, deque()).append((schritt, wert))

    def naechste_zeit(self):
        return self.zeiten[0] if self.zeiten else None

    def holen(self):
        zeit = self.zeiten[0]
        fach = self.faecher[zeit]
        rang = min(fach)
        eintrag = fach[rang].popleft()
        if not fach[rang]:
            del fach[rang]
        if not fach:
            del self.faecher[zeit]
            heappop(self.zeiten)
        return eintrag


class Fahrzeug:
    def __init__(self, nr, standort):
        self.nr = nr
        self.standort = standort         # letzte Station
        self.ziel = None                 # Zielstation
        self.auftrag = None              # (Brücke, Containernummer)
        self.zelle = None                # None: neben der Spur
        self.platz = None                # Station, deren Warteplatz es belegt
        self.will_weiter = False         # steht in der Spur und will in die nächste Zelle


class Ring:
    def __init__(self, cfg, jobs):
        if cfg["regel"] not in REGELN:
            raise ValueError("unbekannte Regel: %r" % (cfg["regel"],))
        self.regel = cfg["regel"]
        self.q, self.b, self.n = cfg["q"], cfg["b"], cfg["n"]
        self.je = cfg["je_bruecke"]
        self.s = cfg["s"]
        # U8: tau_s darf gebrochen sein und wird auf ganze Ticks gerundet (nur "aufloesen").
        self.tau = (round(cfg["tau_s"] * TICKS_JE_SEKUNDE)
                    if self.regel == "aufloesen" else 0)
        self.jobs = jobs
        self._ring_bauen(cfg["zellenlaenge"])

        stationen = self.q + self.b
        self.in_zelle = [None] * self.zellen
        self.ausfahrt = [deque() for _ in range(self.zellen)]
        self.belegt = [0] * stationen
        self.spur_wartet = [deque() for _ in range(stationen)]
        # Brücken
        self.bereit = [False] * self.q
        self.aktiv = [None] * self.q     # Fahrzeug der laufenden Übergabe
        self.h = [0] * self.q
        self.vergeben = [0] * self.q
        self.unterwegs = [0] * self.q
        self.wartend = [{} for _ in range(self.q)]   # Nummer -> Fahrzeug am Platz
        self.daneben = [{} for _ in range(self.q)]   # Fläche bzw. Notfläche
        # Blockkräne
        self.kran_schlange = [deque() for _ in range(self.b)]
        self.kran_besetzt = [False] * self.b
        self.kran_ort = [0] * self.b

        self.parkschlange = deque()
        self.fahrzeuge = []
        self.kalender = Kalender()
        self.jetzt = 0
        self.letzte_uebergabe = 0
        self.abschluesse = []
        self.runden = 0
        self.eingriffe = 0
        self.auf_flaechen = 0
        self.max_flaeche = 0

    def _ring_bauen(self, laenge):
        def abschnitt(meter):
            return max(1, round(Fraction(meter, laenge)))

        bruecken = [i * abschnitt(60) for i in range(self.q)]
        block0 = bruecken[-1] + abschnitt(150)
        bloecke = [block0 + j * abschnitt(80) for j in range(self.b)]
        self.zellen = bloecke[-1] + abschnitt(150)
        self.stationszelle = bruecken + bloecke
        self.station_bei = {z: st for st, z in enumerate(self.stationszelle)}
        self.zellenzeit = laenge * TICKS_JE_METER

    # ------------------------------------------------------------------ Ablauf

    def lauf(self):
        self._ausfuehren(self._start())
        while True:
            zeit = self.kalender.naechste_zeit()
            # U1: Ereignisse genau an der Grenze zählen noch (Überwachung hat Rang 9).
            if zeit is None or zeit > self.letzte_uebergabe + STILLSTAND:
                break
            self.jetzt = zeit
            schritt, wert = self.kalender.holen()
            self._ausfuehren(schritt(wert))
        fertig = (len(self.abschluesse) == self.q * self.je
                  and all(f.auftrag is None for f in self.fahrzeuge))
        return dict(fertig=fertig, uebergaben=len(self.abschluesse),
                    abschluesse=sorted(self.abschluesse), runden=self.runden,
                    eingriffe=self.eingriffe, max_flaeche=self.max_flaeche)

    def _ausfuehren(self, schritt):
        stapel = [schritt]
        while stapel:
            teil = next(stapel[-1], None)
            if teil is None:
                stapel.pop()
            else:
                stapel.append(teil)

    def _in(self, dauer, rang, schritt, wert):
        self.kalender.vormerken(self.jetzt + dauer, rang, schritt, wert)

    def _start(self):
        for br in range(self.q):
            self._in(0, R_BRUECKE_BEREIT, self._bruecke_bereit, br)
        for i in range(self.n):
            f = Fahrzeug(i, self.q + i % self.b)
            self.fahrzeuge.append(f)
            yield self._neuer_auftrag(f, am_start=True)

    # -------------------------------------------------------------------- Spur

    def _einfahren(self, f, zelle):
        assert self.in_zelle[zelle] is None
        alte_zelle, alter_platz = f.zelle, f.platz
        self.in_zelle[zelle] = f
        f.zelle, f.platz, f.will_weiter = zelle, None, False
        self._in(self.zellenzeit, R_ZELLENZEIT, self._zellenzeit_ende, f)
        if alte_zelle is not None:
            yield self._zelle_freigeben(alte_zelle)
        if alter_platz is not None:
            yield self._platz_frei(alter_platz)

    def _zelle_freigeben(self, zelle):
        self.in_zelle[zelle] = None
        davor = self.in_zelle[(zelle - 1) % self.zellen]
        if davor is not None and davor.will_weiter:
            yield self._einfahren(davor, zelle)
        elif self.ausfahrt[zelle]:
            yield self._einfahren(self.ausfahrt[zelle].popleft(), zelle)

    def _weiterfahren(self, f):
        ziel = (f.zelle + 1) % self.zellen
        if self.in_zelle[ziel] is None:
            yield self._einfahren(f, ziel)
        else:
            f.will_weiter = True

    def _ausfahren(self, f):
        zelle = (self.stationszelle[f.standort] + 1) % self.zellen     # U2
        if self.in_zelle[zelle] is None:
            yield self._einfahren(f, zelle)
        else:
            self.ausfahrt[zelle].append(f)

    def _zellenzeit_ende(self, f):
        station = self.station_bei.get(f.zelle)
        if station != f.ziel:
            yield self._weiterfahren(f)
            return
        was = self._entscheide(f, station)
        if was == "nehmen":
            yield self._nehmen(f, station)
        elif was == "warten":
            self.spur_wartet[station].append(f)
        elif was == "weiter":
            self.runden += 1
            yield self._weiterfahren(f)
        else:                                       # Fläche (nur an Brücken)
            br, k = f.auftrag
            zelle, f.zelle = f.zelle, None
            self.daneben[br][k] = f
            self._flaeche_zaehlen(+1)
            yield self._zelle_freigeben(zelle)

    # ------------------------------------------------------------------ Regeln

    def _entscheide(self, f, station):
        frei = self.belegt[station] < self.s
        if station < self.q:
            k = f.auftrag[1]
            ausserhalb = k >= self.h[station] + self.s
            if self.regel == "reservierung":
                return self._reservierung(station, k)
            if self.regel == "flaeche":
                return "flaeche" if ausserhalb or not frei else "nehmen"
            if self.regel in ("fenster", "nie_warten") and ausserhalb:
                return "weiter"
        if frei:
            return "nehmen"
        return "weiter" if self.regel == "nie_warten" else "warten"

    def _reservierung(self, br, k):
        rest = self.s - self.belegt[br] - 1
        if rest < 0:
            return "weiter"
        laufend = self.aktiv[br].auftrag[1] if self.aktiv[br] is not None else None
        fehlend = sum(1 for j in range(self.h[br], k)
                      if j not in self.wartend[br] and j != laufend)
        return "nehmen" if rest >= fehlend else "weiter"

    def _darf_vergeben(self, br):
        return self.regel != "zulassung" or self.unterwegs[br] < self.s

    # ------------------------------------------------------------------ Plätze

    def _flaeche_zaehlen(self, delta):
        self.auf_flaechen += delta
        self.max_flaeche = max(self.max_flaeche, self.auf_flaechen)

    def _nehmen(self, f, station):
        self.belegt[station] += 1
        zelle, f.zelle = f.zelle, None
        f.platz = station
        yield self._zelle_freigeben(zelle)
        yield self._ankunft(f, station)

    def _platz_frei(self, station):
        self.belegt[station] -= 1
        if station < self.q:
            if self.regel == "flaeche":
                yield self._von_daneben_nachruecken(station)
                return
            if self.regel == "aufloesen":
                yield self._platz_vergeben_aufloesen(station)
                return
        if self.spur_wartet[station]:
            yield self._nehmen(self.spur_wartet[station].popleft(), station)

    def _platz_vergeben_aufloesen(self, br):
        # U5: gilt für jeden frei werdenden Platz, auch beim Verlassen des Systems.
        passend = [k for k in self.daneben[br] if k < self.h[br] + self.s]
        if self.h[br] in self.daneben[br]:
            yield self._platz_von_daneben(br, self.h[br])
        elif self.spur_wartet[br]:
            yield self._nehmen(self.spur_wartet[br].popleft(), br)
        elif passend:
            yield self._platz_von_daneben(br, min(passend))

    def _von_daneben_nachruecken(self, br):
        while self.belegt[br] < self.s:
            passend = [k for k in self.daneben[br] if k < self.h[br] + self.s]
            if not passend:
                break
            yield self._platz_von_daneben(br, min(passend))

    def _platz_von_daneben(self, br, k):
        f = self.daneben[br].pop(k)
        self._flaeche_zaehlen(-1)
        self.belegt[br] += 1
        f.platz = br
        yield self._ankunft(f, br)                  # U6: zählt als Ankunft

    def _pruefen(self, br):
        wartend = self.wartend[br]
        if (self.aktiv[br] is None and len(wartend) >= self.s
                and self.h[br] not in wartend):
            k = max(wartend)
            f = wartend.pop(k)
            f.platz = None                          # der Platz bleibt gezählt
            self.daneben[br][k] = f
            self._flaeche_zaehlen(+1)               # U9: ab der Räumung
            self.eingriffe += 1
            self._in(self.tau, R_GERAEUMT, self._geraeumter_platz_nutzbar, br)
        return
        yield                                       # macht die Methode zum Generator

    def _geraeumter_platz_nutzbar(self, br):
        yield self._platz_frei(br)

    # ------------------------------------------------------- Ankunft und Kräne

    def _ankunft(self, f, station):
        f.standort = station
        if station < self.q:
            self.wartend[station][f.auftrag[1]] = f
            self._uebergabe_versuchen(station)
            if self.regel == "aufloesen":
                yield self._pruefen(station)
        else:
            block = station - self.q
            self.kran_schlange[block].append(f)
            self._kran_beginnen(block)

    def _kran_beginnen(self, block):
        if self.kran_besetzt[block] or not self.kran_schlange[block]:
            return
        f = self.kran_schlange[block].popleft()
        br, k = f.auftrag
        ort = self.jobs["stellplatz"][br][k]
        dauer = (KRAN_JE_STELLPLATZ * abs(ort - self.kran_ort[block])
                 + self.jobs["allein"][br][k] + KRAN_UEBERGABE)
        self.kran_ort[block] = ort
        self.kran_besetzt[block] = True
        self._in(dauer, R_KRAN_GIBT_FREI, self._kran_gibt_frei, f)
        self._in(dauer, R_KRAN_FREI, self._kran_frei, block)

    def _kran_gibt_frei(self, f):
        f.ziel = f.auftrag[0]
        yield self._ausfahren(f)

    def _kran_frei(self, block):
        self.kran_besetzt[block] = False
        self._kran_beginnen(block)
        return
        yield

    # ----------------------------------------------------- Brücke und Aufträge

    def _bruecke_bereit(self, br):
        self.bereit[br] = True
        self._uebergabe_versuchen(br)
        return
        yield

    def _uebergabe_versuchen(self, br):
        if self.bereit[br] and self.aktiv[br] is None and self.h[br] in self.wartend[br]:
            self.aktiv[br] = self.wartend[br].pop(self.h[br])
            self._in(UEBERGABE, R_UEBERGABE_ENDE, self._uebergabe_ende, br)

    def _uebergabe_ende(self, br):
        f, k = self.aktiv[br], self.h[br]
        # 1.
        self.aktiv[br] = None
        self.bereit[br] = False
        self.h[br] += 1
        self.unterwegs[br] -= 1
        f.auftrag = None
        self.letzte_uebergabe = self.jetzt
        # 2.
        schiff = self.jobs["schiff"][br][k]
        self.abschluesse.append(self.jetzt + schiff)
        if self.h[br] < self.je:
            self._in(schiff, R_BRUECKE_BEREIT, self._bruecke_bereit, br)
        # 3.
        yield self._neuer_auftrag(f)
        # 4.
        yield self._geparkte_bedienen()
        # 5.
        if self.regel == "flaeche":
            yield self._von_daneben_nachruecken(br)
        elif self.regel == "aufloesen":
            yield self._von_daneben_nachruecken(br)
            yield self._pruefen(br)

    def _offen_zu_vergeben(self):
        return any(v < self.je for v in self.vergeben)

    def _waehle_bruecke(self, standort):
        von = self.stationszelle[standort]
        kandidaten = [
            (self.unterwegs[br],
             (self.stationszelle[br] - von) % self.zellen * self.zellenzeit,   # U3
             br)
            for br in range(self.q)
            if self.vergeben[br] < self.je and self._darf_vergeben(br)]
        return min(kandidaten)[2] if kandidaten else None

    def _neuer_auftrag(self, f, am_start=False):
        """Auftrag wählen und ausführen: losfahren, parken oder verlassen."""
        br = self._waehle_bruecke(f.standort)
        if br is not None:
            k = self.vergeben[br]
            self.vergeben[br] += 1
            self.unterwegs[br] += 1
            f.auftrag = (br, k)
            f.ziel = self.q + self.jobs["block"][br][k]
            if am_start and f.ziel == f.standort:   # U4: nur zur Zeit 0
                yield self._ankunft(f, f.ziel)
            else:
                yield self._ausfahren(f)
            return
        if self._offen_zu_vergeben():
            self.parkschlange.append(f)
            self._flaeche_zaehlen(+1)
        if f.platz is not None:                     # parken oder verlassen
            platz, f.platz = f.platz, None
            yield self._platz_frei(platz)

    def _geparkte_bedienen(self):
        while self.parkschlange and (
                not self._offen_zu_vergeben()
                or any(self.vergeben[br] < self.je and self._darf_vergeben(br)
                       for br in range(self.q))):
            f = self.parkschlange.popleft()
            self._flaeche_zaehlen(-1)
            yield self._neuer_auftrag(f)


def simulate(cfg, jobs):
    return Ring(cfg, jobs).lauf()


if __name__ == "__main__":
    import random

    zufall = random.Random(1)
    cfg = dict(q=3, b=4, n=12, je_bruecke=12, s=2, zellenlaenge=20, regel="warten", tau_s=30)
    anzahl = (cfg["q"], cfg["je_bruecke"])

    def tabelle(zieh):
        return [[zieh() for _ in range(anzahl[1])] for _ in range(anzahl[0])]

    jobs = dict(schiff=tabelle(lambda: zufall.randrange(9000, 30000)),
                allein=tabelle(lambda: zufall.randrange(0, 30000)),
                stellplatz=tabelle(lambda: zufall.randrange(30)),
                block=tabelle(lambda: zufall.randrange(cfg["b"])))
    for regel in REGELN:
        erg = simulate(dict(cfg, regel=regel), jobs)
        ende = erg["abschluesse"][-1] if erg["abschluesse"] else 0
        print(f"{regel:13s} fertig={erg['fertig']!s:5s} uebergaben={erg['uebergaben']:3d} "
              f"ende={ende:8d} runden={erg['runden']:5d} eingriffe={erg['eingriffe']:3d} "
              f"max_flaeche={erg['max_flaeche']}")
