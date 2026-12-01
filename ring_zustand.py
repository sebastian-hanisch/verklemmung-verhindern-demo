"""Zeitloses Ringmodell: In jedem Zustand darf jeder mögliche Schritt als nächster geschehen.

Es gibt keine Uhr, keine Dauern und keine Vorfahrt. Alles, was im zeitlichen Modell unter irgendwelchen Dauern geschehen kann, ist
hier ein möglicher Weg; die nächste Brücke ist frei wählbar. Das Modell benutzt keinen Code aus `ring_kern.py` und dient als zweiter
Rechenweg: Jeder Schritt eines zeitlichen Laufs muss hier erlaubt sein.

Aussagen aus diesem Modell:
* „ohne Schritt“: In einem Zustand ist nichts mehr möglich, obwohl das Ende nicht erreicht ist.
* „Käfig“: Zustände, von denen aus **kein** Weg mehr zum Ende führt (auch dann, wenn immer noch Schritte möglich sind).

Fahrzeug: `(lage, ort, ziel, bruecke, k, block, phase)`
  lage  SPUR (ort = Zelle) | PLATZ (ort = Station, Warteplatz belegt) | HOF (neben der Spur an Station ort, ohne Platz)
        | PARKT (an Station ort, ohne Auftrag) | WEG
  ziel  Station, zu der das Fahrzeug unterwegs ist (Brücken 0..q-1, Blöcke q..q+b-1)
  k     Containernummer (beim Löschen -1, bis die Brücke übergibt)
  phase auf der Spur OFFEN | VORBEI (fährt weiter) | WILL (wartet auf einen Platz); neben der Spur BEDIENUNG | AUSFAHRT
Zustand: `(fahrzeuge sortiert, uebergeben je Brücke, vergeben je Brücke, bereit je Brücke)`
"""

from collections import deque
from dataclasses import dataclass

SPUR, PLATZ, HOF, PARKT, WEG = range(5)
OFFEN, VORBEI, WILL, BEDIENUNG, AUSFAHRT = range(5)
WEG_FAHRZEUG = (WEG, 0, -1, -1, -1, -1, OFFEN)


@dataclass(frozen=True)
class Fall:
    zellen: int
    brueckenzellen: tuple
    blockzellen: tuple
    plaetze: int
    je_bruecke: int
    fahrzeuge: int
    regel: str = "warten"          # "warten" | "weiter" (an voller Station eine Runde weiterfahren)
    grenze: int = 0                # Auftragsgrenze L je Brücke, 0 = ohne
    gruppe: int = 1                # Spielraum in der Ladefolge
    betrieb: str = "laden"         # "laden" | "loeschen"
    blockplan: tuple | None = None # blockplan[q][k]; None: Block je Auftrag frei wählbar

    @property
    def q(self):
        return len(self.brueckenzellen)

    @property
    def b(self):
        return len(self.blockzellen)

    def zelle(self, station):
        return self.brueckenzellen[station] if station < self.q else self.blockzellen[station - self.q]


def fahrzeug(lage, ort, ziel=-1, bruecke=-1, k=-1, block=-1, phase=OFFEN):
    return (lage, ort, ziel, bruecke, k, block, phase)


# ---------------------------------------------------------------------- Auftragsvergabe


def zulaessige_bruecken(fall, uebergeben, vergeben):
    """(offen, zulässig): Brücken mit unvergebenen Containern, davon die mit weniger als L unterwegs."""
    offen = [x for x in range(fall.q) if vergeben[x] < fall.je_bruecke]
    if not fall.grenze:
        return offen, offen
    return offen, [x for x in offen if vergeben[x] - uebergeben[x] < fall.grenze]


def _bloecke(fall, x, k):
    return range(fall.b) if fall.blockplan is None else (fall.blockplan[x][k],)


def auftraege(fall, ort, frisch, uebergeben, vergeben):
    """Alle möglichen Folgen für ein freies Fahrzeug an Station `ort`: (neues Fahrzeug, neue Vergabezähler).

    `frisch`: das Fahrzeug steht noch an seinem Startblock und ist nie gefahren; liegt sein erstes Ziel dort, ist es angekommen."""
    offen, zulaessig = zulaessige_bruecken(fall, uebergeben, vergeben)
    if not offen:
        return [(WEG_FAHRZEUG, vergeben)]
    if not zulaessig:
        return [(fahrzeug(PARKT, ort), vergeben)]
    aus = []
    for x in zulaessig:
        neu = vergeben[:x] + (vergeben[x] + 1,) + vergeben[x + 1:]
        if fall.betrieb == "laden":
            k = vergeben[x]
            for blk in _bloecke(fall, x, k):
                ziel = fall.q + blk
                phase = BEDIENUNG if (frisch and ziel == ort) else AUSFAHRT
                aus.append((fahrzeug(HOF, ort, ziel, x, k, blk, phase), neu))
        else:
            aus.append((fahrzeug(HOF, ort, x, x, -1, -1, AUSFAHRT), neu))
    return aus


def startzustaende(fall):
    """Fahrzeug i steht neben der Spur an Block i mod b; die Fahrzeuge werden der Reihe nach mit jeder möglichen Zuteilung versorgt."""
    null = (0,) * fall.q
    stufe = {((), null)}
    for i in range(fall.fahrzeuge):
        ort = fall.q + i % fall.b
        naechste = set()
        for fz, vergeben in stufe:
            for neu, vergeben2 in auftraege(fall, ort, True, null, vergeben):
                naechste.add((tuple(sorted(fz + (neu,))), vergeben2))
        stufe = naechste
    return sorted((fz, null, vergeben, (False,) * fall.q) for fz, vergeben in stufe)


# ---------------------------------------------------------------------- Belegung


def belegte_zellen(zustand):
    return {v[1] for v in zustand[0] if v[0] == SPUR}


def plaetze_belegt(fall, zustand):
    zahl = [0] * (fall.q + fall.b)
    for v in zustand[0]:
        if v[0] == PLATZ:
            zahl[v[1]] += 1
    return zahl


def _ersetze(zustand, alt, neu, uebergeben=None, vergeben=None, bereit=None):
    fz = list(zustand[0])
    fz.remove(alt)
    fz.append(neu)
    return (tuple(sorted(fz)),
            zustand[1] if uebergeben is None else uebergeben,
            zustand[2] if vergeben is None else vergeben,
            zustand[3] if bereit is None else bereit)


# ---------------------------------------------------------------------- Schritte


def schritt_bereit(fall, zustand):
    """Eine Brücke mit offenen Containern wird bereit."""
    fz, uebergeben, vergeben, bereit = zustand
    for x in range(fall.q):
        if not bereit[x] and uebergeben[x] < fall.je_bruecke:
            yield "bereit", x, None, (fz, uebergeben, vergeben, bereit[:x] + (True,) + bereit[x + 1:])


def schritt_spur(fall, zustand, v, belegt, plaetze):
    """Ein Fahrzeug auf der Spur: am Ziel entscheiden, auf den Platz nachrücken oder eine Zelle weiterfahren."""
    lage, ort, ziel, x, k, blk, phase = v
    if phase == OFFEN and ort == fall.zelle(ziel):
        if plaetze[ziel] < fall.plaetze:
            neu = fahrzeug(PLATZ, ziel, ziel, x, k, blk, BEDIENUNG)
        elif fall.regel == "warten":
            neu = (lage, ort, ziel, x, k, blk, WILL)
        else:
            neu = (lage, ort, ziel, x, k, blk, VORBEI)
        yield "ankunft", v, neu, _ersetze(zustand, v, neu)
        return
    if phase == WILL:
        if plaetze[ziel] < fall.plaetze:
            neu = fahrzeug(PLATZ, ziel, ziel, x, k, blk, BEDIENUNG)
            yield "platz", v, neu, _ersetze(zustand, v, neu)
        return
    naechste = (ort + 1) % fall.zellen
    if naechste not in belegt:
        neu = (SPUR, naechste, ziel, x, k, blk, OFFEN)
        yield "fahrt", v, neu, _ersetze(zustand, v, neu)


def schritt_ausfahrt(fall, zustand, v, belegt):
    """Ein Fahrzeug neben der Spur fährt in die Zelle hinter seiner Station ein; ein belegter Platz wird dabei frei."""
    ort = v[1]
    zelle = (fall.zelle(ort) + 1) % fall.zellen
    if zelle not in belegt:
        neu = (SPUR, zelle, v[2], v[3], v[4], v[5], OFFEN)
        yield "ausfahrt", v, neu, _ersetze(zustand, v, neu)


def schritt_block(fall, zustand, v):
    """Der Blockkran bedient ein wartendes Fahrzeug (Laden: beladen; Löschen: entladen, danach neuer Auftrag)."""
    lage, ort, ziel, x, k, blk, phase = v
    if fall.betrieb == "laden":
        neu = (lage, ort, x, x, k, blk, AUSFAHRT)
        yield "kran", v, neu, _ersetze(zustand, v, neu)
        return
    for neu, vergeben in auftraege(fall, ort, False, zustand[1], zustand[2]):
        if neu[0] == HOF and lage == PLATZ:
            neu = (PLATZ,) + neu[1:]                       # es behält den Platz, bis es ausgefahren ist
        yield "kran", v, neu, _ersetze(zustand, v, neu, vergeben=vergeben)


def schritt_uebergabe(fall, zustand, v):
    """Eine bereite Brücke übernimmt (Laden: nur aus der laufenden Gruppe) bzw. übergibt (Löschen: an jedes wartende Fahrzeug)."""
    lage, x, ziel, bruecke, k, blk, phase = v
    fz, uebergeben, vergeben, bereit = zustand
    if not bereit[x]:
        return
    h2 = uebergeben[:x] + (uebergeben[x] + 1,) + uebergeben[x + 1:]
    r2 = bereit[:x] + (False,) + bereit[x + 1:]
    if fall.betrieb == "laden":
        if k // fall.gruppe != uebergeben[x] // fall.gruppe:
            return
        for neu, a2 in auftraege(fall, x, False, h2, vergeben):
            if neu[0] == HOF:
                neu = (PLATZ,) + neu[1:]
            yield "uebergabe", v, neu, _ersetze(zustand, v, neu, uebergeben=h2, vergeben=a2, bereit=r2)
    else:
        nummer = uebergeben[x]
        for block in _bloecke(fall, x, nummer):
            neu = (PLATZ, x, fall.q + block, x, nummer, block, AUSFAHRT)
            yield "uebergabe", v, neu, _ersetze(zustand, v, neu, uebergeben=h2, bereit=r2)


def schritt_aufwecken(fall, zustand, v):
    """Ein geparktes Fahrzeug bekommt einen Auftrag oder verlässt das System."""
    ort = v[1]
    frisch = fall.betrieb == "laden" and ort >= fall.q      # nach einer Übergabe parkt man an einer Brücke, nie an einem Block
    for neu, vergeben in auftraege(fall, ort, frisch, zustand[1], zustand[2]):
        if neu[0] != PARKT:
            yield "aufwecken", v, neu, _ersetze(zustand, v, neu, vergeben=vergeben)


def nachfolger(fall, zustand):
    """Alle möglichen Schritte: (Name, altes Fahrzeug bzw. Brücke, neues Fahrzeug, neuer Zustand)."""
    yield from schritt_bereit(fall, zustand)
    belegt = belegte_zellen(zustand)
    plaetze = plaetze_belegt(fall, zustand)
    gesehen = set()
    for v in zustand[0]:
        if v in gesehen:                                    # gleiche Fahrzeuge, gleiche Schritte
            continue
        gesehen.add(v)
        lage, phase = v[0], v[6]
        if lage == SPUR:
            yield from schritt_spur(fall, zustand, v, belegt, plaetze)
        elif lage in (PLATZ, HOF) and phase == AUSFAHRT:
            yield from schritt_ausfahrt(fall, zustand, v, belegt)
        elif lage in (PLATZ, HOF) and phase == BEDIENUNG:
            if v[1] >= fall.q:
                yield from schritt_block(fall, zustand, v)
            else:
                yield from schritt_uebergabe(fall, zustand, v)
        elif lage == PARKT:
            yield from schritt_aufwecken(fall, zustand, v)


def am_ende(fall, zustand):
    """Alle Container übergeben; beim Löschen außerdem jedes Fahrzeug ohne Auftrag."""
    if any(h < fall.je_bruecke for h in zustand[1]):
        return False
    return fall.betrieb == "laden" or all(v[0] in (PARKT, WEG) for v in zustand[0])


# ---------------------------------------------------------------------- Suche


@dataclass
class Graph:
    zustaende: list          # Nummer -> Zustand, in Reihenfolge der Breitensuche
    nachfolger: list         # Nummer -> Liste der Nummern
    herkunft: list           # Nummer -> Vorgänger in der Breitensuche (-1 bei Startzuständen)
    ende: list               # Nummern der Endzustände
    ende_erreichbar: list    # Nummer -> bool

    @property
    def ohne_schritt(self):
        """Zustände ohne möglichen Schritt, die nicht das Ende sind."""
        return [i for i, n in enumerate(self.nachfolger) if not n and not self.ende_erreichbar[i]]

    @property
    def kaefig(self):
        """Zustände, von denen aus das Ende unerreichbar ist."""
        return [i for i, gut in enumerate(self.ende_erreichbar) if not gut]

    def weg_zu(self, nummer):
        """Kürzester Weg (Nummern) von einem Startzustand zu diesem Zustand."""
        weg = [nummer]
        while self.herkunft[weg[-1]] >= 0:
            weg.append(self.herkunft[weg[-1]])
        return weg[::-1]


def rueckwaerts_erreichbar(nachfolger_listen, ziele):
    """Welche Nummern haben einen Weg zu einem der Ziele? Breitensuche auf den umgedrehten Kanten."""
    vorgaenger = [[] for _ in nachfolger_listen]
    for i, liste in enumerate(nachfolger_listen):
        for j in liste:
            vorgaenger[j].append(i)
    gut = [False] * len(nachfolger_listen)
    offen = deque(ziele)
    for z in ziele:
        gut[z] = True
    while offen:
        j = offen.popleft()
        for i in vorgaenger[j]:
            if not gut[i]:
                gut[i] = True
                offen.append(i)
    return gut


def erkunde(fall, grenze=20_000, start=None):
    """Vollständige Breitensuche ab den Startzuständen (oder ab `start`). None, wenn mehr als `grenze` Zustände entstehen."""
    anfang = startzustaende(fall) if start is None else list(start)
    nummer = {z: i for i, z in enumerate(anfang)}
    zustaende, herkunft = list(anfang), [-1] * len(anfang)
    kanten, ende = [], []
    i = 0
    while i < len(zustaende):
        z = zustaende[i]
        if am_ende(fall, z):
            ende.append(i)
        liste = []
        for _, _, _, z2 in nachfolger(fall, z):
            j = nummer.get(z2)
            if j is None:
                j = len(zustaende)
                if j >= grenze:
                    return None
                nummer[z2] = j
                zustaende.append(z2)
                herkunft.append(i)
            liste.append(j)
        kanten.append(sorted(set(liste)))
        i += 1
    return Graph(zustaende, kanten, herkunft, ende, rueckwaerts_erreichbar(kanten, ende))


def weg_in_den_kreis(graph):
    """Für Fälle mit Käfig: kürzester Weg in den Käfig und danach weiter, bis sich ein Zustand wiederholt.

    Gibt (Weg als Nummernliste, Stelle, ab der der wiederholte Zustand schon vorkam) zurück; (None, None) ohne Käfig.
    Hat ein Zustand auf dem Weg keinen Nachfolger, endet der Weg dort mit Stelle None."""
    kaefig = graph.kaefig
    if not kaefig:
        return None, None
    weg = graph.weg_zu(kaefig[0])
    gesehen = {z: i for i, z in enumerate(weg)}
    while True:
        liste = graph.nachfolger[weg[-1]]
        if not liste:
            return weg, None
        neu = [j for j in liste if j not in gesehen]
        # zuerst Schritte, bei denen sich nicht nur eine Brücke bereit meldet
        fahrend = [j for j in neu if graph.zustaende[j][0] != graph.zustaende[weg[-1]][0]]
        if neu:
            j = (fahrend or neu)[0]
            gesehen[j] = len(weg)
            weg.append(j)
        else:
            j = liste[0]
            weg.append(j)
            return weg, gesehen[j]
