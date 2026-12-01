"""Zeitloses Ringmodell mit allen Schutzregeln (nur Laden): In jedem Zustand darf jeder mögliche Schritt als nächster geschehen.

Erweiterung der unveränderten Datei `ring_zustand.py` um Fenster, nie warten, Bereitstellfläche, Reservierung, Erkennen und Auflösen
und um eine beliebige Vergabefolge (nur als Gegenbeispiel). Die Bedingungen der Regeln stehen hier **ein zweites Mal**, aus der
Beschreibung der Regeln; diese Datei benutzt weder `vkv_regeln.py` noch `ring_kern.py`. So fällt auf, wenn eine Regel im zeitlichen
Lauf eine andere ist (`vkv_uebersetzung.py`).

Zusätzlich zu den Lagen aus `ring_zustand.py`:
  FLAECHE  (ort = Brücke) neben der Spur ohne Platz: Bereitstellfläche bzw. Notfläche
  SPERRE   (ort = Brücke) kein Fahrzeug, sondern ein geräumter, noch nicht nutzbarer Platz; er zählt als belegt

Vorrang an einem freien Platz gilt, wo die Regel ihn vorschreibt, als Bedingung des Schritts (kleinste Nummer rückt nach; beim Auflösen
zuerst der fällige Container der Notfläche, dann wer auf der Spur wartet). Sonst ist jede Reihenfolge erlaubt.

**Wann entschieden wird**, ist auf zwei Arten abgebildet:
* Grundform: Einfahren in die Zielzelle und die Entscheidung dort sind zwei Schritte; dazwischen kann beliebig viel geschehen. So wird ein
  Zeitlauf übersetzt, denn der Kern entscheidet erst am Ende der Zellenzeit.
* `entscheidung_beim_einfahren`: Die Entscheidung (auch „weiterfahren“) steht schon mit dem Einfahren fest, ein einziger Schritt. Nur für
  die vollständige Suche: Eine Aussage, die nur wegen der Aufschiebbarkeit gilt, fällt so auf."""

from dataclasses import dataclass

import ring_zustand as RZ
from ring_zustand import AUSFAHRT, BEDIENUNG, HOF, OFFEN, PARKT, PLATZ, SPUR, VORBEI, WEG, WILL

FLAECHE, SPERRE = 5, 6

REGELN = ("warten", "fenster", "nie_warten", "zulassung", "flaeche", "reservierung", "aufloesen", "vorbei")


@dataclass(frozen=True)
class Fall(RZ.Fall):
    beliebige_folge: bool = False      # Gegenbeispiel: Container einer Brücke in beliebiger Folge vergeben (vergeben = Bitmaske)
    entscheidung_beim_einfahren: bool = False


def fall(regel, zellen, brueckenzellen, blockzellen, plaetze, je_bruecke, fahrzeuge, grenze=None, beliebige_folge=False, blockplan=None,
         entscheidung_beim_einfahren=False):
    """Ein Fall; bei „zulassung“ ist die Auftragsgrenze ohne Angabe L = s."""
    if regel not in REGELN:
        raise ValueError(f"unbekannte Regel: {regel}")
    if grenze is None:
        grenze = plaetze if regel == "zulassung" else 0
    if beliebige_folge and grenze:
        raise ValueError("beliebige Vergabefolge nur ohne Auftragsgrenze")
    return Fall(zellen=zellen, brueckenzellen=tuple(brueckenzellen), blockzellen=tuple(blockzellen), plaetze=plaetze,
                je_bruecke=je_bruecke, fahrzeuge=fahrzeuge, regel=regel, grenze=grenze, gruppe=1, betrieb="laden",
                blockplan=blockplan, beliebige_folge=beliebige_folge, entscheidung_beim_einfahren=entscheidung_beim_einfahren)


# ---------------------------------------------------------------------- Auftragsvergabe


def vergeben_zahl(f, vergeben, x):
    return bin(vergeben[x]).count("1") if f.beliebige_folge else vergeben[x]


def auftraege(f, ort, frisch, uebergeben, vergeben):
    """Alle möglichen Folgen für ein freies Fahrzeug an Station `ort`: Liste (neues Fahrzeug, neue Vergabe)."""
    if not f.beliebige_folge:
        return RZ.auftraege(f, ort, frisch, uebergeben, vergeben)
    offen = [x for x in range(f.q) if vergeben_zahl(f, vergeben, x) < f.je_bruecke]
    if not offen:
        return [(RZ.WEG_FAHRZEUG, vergeben)]
    aus = []
    for x in offen:
        for k in range(f.je_bruecke):
            if vergeben[x] >> k & 1:
                continue
            neu = vergeben[:x] + (vergeben[x] | 1 << k,) + vergeben[x + 1:]
            for blk in range(f.b):
                ziel = f.q + blk
                phase = BEDIENUNG if (frisch and ziel == ort) else AUSFAHRT
                aus.append((RZ.fahrzeug(HOF, ort, ziel, x, k, blk, phase), neu))
    return aus


def startzustaende(f):
    """Startregel der Demo: Fahrzeug i steht neben der Spur an Block i mod b; die Fahrzeuge werden der Nummer nach versorgt."""
    null = (0,) * f.q
    stufe = {((), null)}
    for i in range(f.fahrzeuge):
        ort = f.q + i % f.b
        naechste = set()
        for fz, vergeben in stufe:
            for neu, vergeben2 in auftraege(f, ort, True, null, vergeben):
                naechste.add((tuple(sorted(fz + (neu,))), vergeben2))
        stufe = naechste
    return sorted((fz, null, vergeben, (False,) * f.q) for fz, vergeben in stufe)


# ---------------------------------------------------------------------- Bedingungen der Regeln


def _fenster(f, k, uebergeben, x):
    return k < uebergeben[x] + f.plaetze


def _belegung(f, zustand):
    """(belegte Plätze je Station samt gesperrter, Flächenfahrzeuge je Station, Station mit auf der Spur Wartendem)."""
    plaetze = [0] * (f.q + f.b)
    flaeche = [[] for _ in range(f.q + f.b)]
    will = set()
    for v in zustand[0]:
        if v[0] in (PLATZ, SPERRE):
            plaetze[v[1]] += 1
        elif v[0] == FLAECHE:
            flaeche[v[1]].append(v)
        elif v[0] == SPUR and v[6] == WILL:
            will.add(v[2])
    return plaetze, flaeche, will


def _wartende_an(zustand, x):
    """Fahrzeuge auf einem Platz der Brücke x, die auf die Übergabe warten."""
    return [v for v in zustand[0] if v[0] == PLATZ and v[1] == x and v[6] == BEDIENUNG]


def ankunft(f, zustand, v, plaetze):
    """Die Entscheidung am Ende der Zellenzeit in der Zielzelle: das neue Fahrzeugtupel."""
    _, ort, ziel, x, k, blk, _ = v
    uebergeben = zustand[1]
    bruecke = ziel < f.q
    frei = plaetze[ziel] < f.plaetze
    platz = RZ.fahrzeug(PLATZ, ziel, ziel, x, k, blk, BEDIENUNG)
    will = (SPUR, ort, ziel, x, k, blk, WILL)
    vorbei = (SPUR, ort, ziel, x, k, blk, VORBEI)
    flaeche = RZ.fahrzeug(FLAECHE, ziel, ziel, x, k, blk, OFFEN)
    frueh = bruecke and not _fenster(f, k, uebergeben, ziel)
    if f.regel in ("warten", "zulassung", "aufloesen"):
        return platz if frei else will
    if f.regel == "vorbei":
        return platz if frei else vorbei
    if f.regel == "fenster":
        if frueh:
            return vorbei
        return platz if frei else will
    if f.regel == "nie_warten":
        return platz if frei and not frueh else vorbei
    if f.regel == "flaeche":
        if bruecke:
            return platz if frei and not frueh else flaeche
        return platz if frei else will
    if f.regel == "reservierung":
        if not bruecke:
            return platz if frei else will
        da = {w[4] for w in _wartende_an(zustand, ziel)}
        rest = f.plaetze - plaetze[ziel] - 1
        fehlend = [j for j in range(uebergeben[ziel], k) if j not in da]
        return platz if rest >= 0 and rest >= len(fehlend) else vorbei
    raise ValueError(f.regel)


# ---------------------------------------------------------------------- Schritte


def schritt_spur(f, zustand, v, belegt, plaetze, flaeche):
    _, ort, ziel, x, k, blk, phase = v
    if phase == OFFEN and ort == f.zelle(ziel):
        neu = ankunft(f, zustand, v, plaetze)
        yield "ankunft", v, neu, RZ._ersetze(zustand, v, neu)
        return
    if phase == WILL:
        faellig_auf_flaeche = f.regel == "aufloesen" and ziel < f.q and any(w[4] == zustand[1][ziel] for w in flaeche[ziel])
        if plaetze[ziel] < f.plaetze and not faellig_auf_flaeche:
            neu = RZ.fahrzeug(PLATZ, ziel, ziel, x, k, blk, BEDIENUNG)
            yield "platz", v, neu, RZ._ersetze(zustand, v, neu)
        return
    naechste = (ort + 1) % f.zellen
    if naechste not in belegt:
        neu = (SPUR, naechste, ziel, x, k, blk, OFFEN)
        yield "fahrt", v, neu, RZ._ersetze(zustand, v, neu)


def schritt_nachruecken(f, zustand, plaetze, flaeche, will):
    """Von der Fläche auf einen freien Platz: nur das Fahrzeug mit der kleinsten Nummer im Fenster; beim Auflösen hat der fällige
    Container Vorrang vor der Spur, jeder andere kommt erst dran, wenn niemand auf der Spur auf den Platz wartet."""
    for x in range(f.q):
        if not flaeche[x] or plaetze[x] >= f.plaetze:
            continue
        passend = [v for v in flaeche[x] if _fenster(f, v[4], zustand[1], x)]
        if not passend:
            continue
        v = min(passend, key=lambda w: w[4])
        if f.regel == "aufloesen" and v[4] != zustand[1][x] and x in will:
            continue
        neu = RZ.fahrzeug(PLATZ, x, x, v[3], v[4], v[5], BEDIENUNG)
        yield "nachruecken", v, neu, RZ._ersetze(zustand, v, neu)


def schritt_raeumen(f, zustand):
    """Erkennen und Auflösen: Warten an einer Brücke mindestens s Fahrzeuge und keines mit dem nächsten Container, geht das mit der
    höchsten Nummer auf die Notfläche; sein Platz ist bis zum Schritt „nutzbar“ gesperrt."""
    if f.regel != "aufloesen":
        return
    for x in range(f.q):
        wartend = _wartende_an(zustand, x)
        if len(wartend) < f.plaetze or any(v[4] == zustand[1][x] for v in wartend):
            continue
        v = max(wartend, key=lambda w: w[4])
        neu = RZ.fahrzeug(FLAECHE, x, x, v[3], v[4], v[5], OFFEN)
        liste = list(zustand[0])
        liste.remove(v)
        liste += [neu, (SPERRE, x, -1, -1, -1, -1, OFFEN)]
        yield "raeumen", v, neu, (tuple(sorted(liste)),) + zustand[1:]


def schritt_nutzbar(f, zustand):
    """Ein geräumter Platz wird nutzbar (im zeitlosen Modell jederzeit)."""
    for x in sorted({v[1] for v in zustand[0] if v[0] == SPERRE}):
        liste = list(zustand[0])
        liste.remove((SPERRE, x, -1, -1, -1, -1, OFFEN))
        yield "nutzbar", x, None, (tuple(liste),) + zustand[1:]


def schritt_uebergabe(f, zustand, v):
    """Eine bereite Brücke übernimmt nur den Container mit der nächsten Nummer."""
    x, k = v[1], v[4]
    fz, uebergeben, vergeben, bereit = zustand
    if not bereit[x] or k != uebergeben[x]:
        return
    h2 = uebergeben[:x] + (uebergeben[x] + 1,) + uebergeben[x + 1:]
    r2 = bereit[:x] + (False,) + bereit[x + 1:]
    for neu, vergeben2 in auftraege(f, x, False, h2, vergeben):
        if neu[0] == HOF:
            neu = (PLATZ,) + neu[1:]              # es behält den Platz, bis es ausgefahren ist
        yield "uebergabe", v, neu, RZ._ersetze(zustand, v, neu, uebergeben=h2, vergeben=vergeben2, bereit=r2)


def schritt_aufwecken(f, zustand, v):
    ort = v[1]
    for neu, vergeben in auftraege(f, ort, ort >= f.q, zustand[1], zustand[2]):
        if neu[0] != PARKT:
            yield "aufwecken", v, neu, RZ._ersetze(zustand, v, neu, vergeben=vergeben)


def entscheide_sofort(f, schritt):
    """Fährt ein Fahrzeug mit diesem Schritt in die Zelle seiner Zielstation, fällt die Entscheidung im selben Schritt."""
    name, alt, neu, z2 = schritt
    if name not in ("fahrt", "ausfahrt") or neu[1] != f.zelle(neu[2]):
        return schritt
    entschieden = ankunft(f, z2, neu, _belegung(f, z2)[0])
    return name, alt, entschieden, RZ._ersetze(z2, neu, entschieden)


def nachfolger(f, zustand):
    """Alle möglichen Schritte: (Name, altes Fahrzeug bzw. Brücke, neues Fahrzeug, neuer Zustand)."""
    if f.entscheidung_beim_einfahren:
        for schritt in grundschritte(f, zustand):
            yield entscheide_sofort(f, schritt)
    else:
        yield from grundschritte(f, zustand)


def grundschritte(f, zustand):
    yield from RZ.schritt_bereit(f, zustand)
    belegt = {v[1] for v in zustand[0] if v[0] == SPUR}
    plaetze, flaeche, will = _belegung(f, zustand)
    gesehen = set()
    for v in zustand[0]:
        if v in gesehen:
            continue
        gesehen.add(v)
        lage, phase = v[0], v[6]
        if lage == SPUR:
            yield from schritt_spur(f, zustand, v, belegt, plaetze, flaeche)
        elif lage in (PLATZ, HOF) and phase == AUSFAHRT:
            yield from RZ.schritt_ausfahrt(f, zustand, v, belegt)
        elif lage in (PLATZ, HOF) and phase == BEDIENUNG:
            if v[1] >= f.q:
                yield from RZ.schritt_block(f, zustand, v)
            else:
                yield from schritt_uebergabe(f, zustand, v)
        elif lage == PARKT:
            yield from schritt_aufwecken(f, zustand, v)
        elif lage not in (WEG, FLAECHE, SPERRE):
            raise ValueError(f"unbekannte Lage: {v}")
    yield from schritt_nachruecken(f, zustand, plaetze, flaeche, will)
    yield from schritt_raeumen(f, zustand)
    yield from schritt_nutzbar(f, zustand)


def am_ende(f, zustand):
    return all(h >= f.je_bruecke for h in zustand[1])


# ---------------------------------------------------------------------- vollständige Suche


def erkunde(f, grenze=20_000, start=None):
    """Vollständige Breitensuche ab den Startzuständen der Demo (oder ab `start`). None, wenn mehr als `grenze` Zustände entstehen
    (keine Aussage).

    Ergebnis: `ring_zustand.Graph`; `ohne_schritt` sind die Zustände mit offenen Containern ohne möglichen Schritt, `kaefig` die
    Zustände, von denen aus kein Weg mehr zum Ende führt."""
    zustaende = startzustaende(f) if start is None else list(start)
    if len(zustaende) > grenze:
        return None
    nummer = {z: i for i, z in enumerate(zustaende)}
    herkunft = [-1] * len(zustaende)
    kanten, ende = [], []
    i = 0
    while i < len(zustaende):
        z = zustaende[i]
        if am_ende(f, z):
            ende.append(i)
        liste = []
        for _, _, _, z2 in nachfolger(f, z):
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
    return RZ.Graph(zustaende, kanten, herkunft, ende, RZ.rueckwaerts_erreichbar(kanten, ende))


def kuerzester_weg_ohne_schritt(f, grenze=2_000_000):
    """Breitensuche bis zum ersten Zustand mit offenen Containern ohne Schritt: Liste der Zustände vom Start dorthin.

    None, wenn es bis zur Grenze keinen gibt; dann sagt der zweite Rückgabewert, ob die Suche vollständig war."""
    start = startzustaende(f)
    vor = {z: None for z in start}
    liste = list(start)
    i = 0
    while i < len(liste):
        z = liste[i]
        hat = False
        for _, _, _, z2 in nachfolger(f, z):
            hat = True
            if z2 not in vor:
                vor[z2] = z
                liste.append(z2)
        if not hat and not am_ende(f, z):
            weg = [z]
            while vor[weg[-1]] is not None:
                weg.append(vor[weg[-1]])
            return weg[::-1], True
        i += 1
        if len(liste) > grenze:
            return None, False
    return None, True


def pruefe_fall(f, grenze):
    """Zählungen eines Falls: vollständig, Zustände, ohne Schritt, im Käfig, Käfig ohne einen einzigen Zustand ohne Schritt."""
    g = erkunde(f, grenze)
    if g is None:
        return {"vollstaendig": False}
    tot, kaefig = len(g.ohne_schritt), len(g.kaefig)
    return {"vollstaendig": True, "zustaende": len(g.zustaende), "ohne_schritt": tot, "kaefig": kaefig}
