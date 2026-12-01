"""Die Schutzregeln dieser Demo, je Entscheidung eine kleine Funktion, darüber je Regel eine Klasse für die Schnittstelle `ring_kern.Regel`.

Bezeichnungen: `k` Containernummer eines Fahrzeugs, `h` Zahl der an seiner Brücke schon übergebenen Container (die Brücke übernimmt als
nächstes Container `h`), `s` Warteplätze je Station. Alle Container zählen ab 0.

Die Auftragsgrenze L = s kommt aus `vkl_regeln.MitAuftragsgrenze` (byte-gleiche Kopie)."""

from ring_kern import FLAECHE, NIMM, TICKS_JE_S, WARTE, WEITER, Regel
from vkl_regeln import MitAuftragsgrenze, Warten, Weiterfahren

WARTEN, FENSTER, NIE_WARTEN, ZULASSUNG, BEREITSTELL, RESERVIERUNG, AUFLOESEN = (
    "warten", "fenster", "nie_warten", "zulassung", "flaeche", "reservierung", "aufloesen")
VORBEI = "vorbei"       # nur als Gegenbeispiel: an keiner Station auf der Spur warten, ohne Fenster
REGELN = (WARTEN, FENSTER, NIE_WARTEN, ZULASSUNG, BEREITSTELL, RESERVIERUNG, AUFLOESEN)
ALLE_REGELN = REGELN + (VORBEI,)


# ---------------------------------------------------------------------- Einheiten


def im_fenster(k, h, s):
    """Fenster: Container k darf an die Brücke, wenn k < h + s."""
    return k < h + s


def zugang_fenster(k, h, s, platz_frei):
    """Fensterregel an der Brücke: außerhalb des Fensters weiterfahren; sonst den freien Platz nehmen oder auf der Spur warten."""
    if not im_fenster(k, h, s):
        return WEITER
    return NIMM if platz_frei else WARTE


def zugang_nie_warten(k, h, s, platz_frei, an_bruecke):
    """Nie warten: Platz nehmen nur, wenn er frei ist und (an Brücken) der Container im Fenster ist; sonst weiterfahren."""
    if an_bruecke and not im_fenster(k, h, s):
        return WEITER
    return NIMM if platz_frei else WEITER


def zugang_flaeche(k, h, s, platz_frei):
    """Bereitstellfläche an der Brücke: außerhalb des Fensters oder ohne freien Platz auf die Fläche, sonst Platz nehmen."""
    return NIMM if platz_frei and im_fenster(k, h, s) else FLAECHE


def naechster_auf_flaeche(nummern, h, s):
    """Nachrücken: die kleinste Containernummer auf der Fläche, die im Fenster ist, sonst None."""
    passend = [k for k in nummern if im_fenster(k, h, s)]
    return min(passend) if passend else None


def frei_nach_einfahrt(s, belegt):
    """Reservierung: Plätze, die nach einer Einfahrt noch frei wären; `belegt` zählt alle belegten Plätze der Brücke."""
    return s - belegt - 1


def fehlende_fruehere(k, h, anwesend):
    """Reservierung: Zahl der Containernummern j mit h <= j < k, deren Fahrzeug nicht da ist.

    „Da“ sind die Fahrzeuge, die auf einem Platz auf die Übergabe warten, und das in der laufenden Übergabe."""
    return sum(1 for j in range(h, k) if j not in anwesend)


def zugang_reservierung(k, h, s, belegt, anwesend):
    """Reservierung an der Brücke: einfahren nur, wenn danach für jeden früheren fehlenden Container ein Platz bleibt."""
    frei = frei_nach_einfahrt(s, belegt)
    return NIMM if frei >= 0 and frei >= fehlende_fruehere(k, h, anwesend) else WEITER


def erkenne(wartende, h, s, uebergabe_laeuft):
    """Erkennen: Läuft keine Übergabe, warten mindestens s Fahrzeuge und bringt keines den Container h, dann ist das Fahrzeug mit
    der höchsten Containernummer zu räumen (Rückgabe: seine Nummer), sonst None."""
    if uebergabe_laeuft or len(wartende) < s or h in wartende:
        return None
    return max(wartende)


def tau_ticks(tau_s):
    """Räumzeit in Ticks: So lange bleibt der geräumte Platz noch gesperrt."""
    return int(tau_s) * TICKS_JE_S


def rueckkehr(notflaeche, h, s, spur_wartet):
    """Wer bekommt einen frei gewordenen Brückenplatz beim Auflösen?

    Zuerst das Fahrzeug der Notfläche mit dem Container h; sonst das, das auf der Spur wartet; sonst das Fahrzeug der Notfläche mit der
    kleinsten Nummer im Fenster. Rückgabe: ("not", k), ("spur",) oder None."""
    if h in notflaeche:
        return ("not", h)
    if spur_wartet:
        return ("spur",)
    k = naechster_auf_flaeche(notflaeche, h, s)
    return None if k is None else ("not", k)


# ---------------------------------------------------------------------- Regeln über die Schnittstelle des Kerns


def _ist_bruecke(sim, station):
    return station < sim.k.q


class Fenster(Regel):
    """Fensterregel; an Blöcken wie die Grundregel."""

    def zugang(self, sim, v, station):
        if not _ist_bruecke(sim, station):
            return NIMM if sim.platz_ist_frei(station) else WARTE
        return zugang_fenster(v.container, sim.bruecken[station].uebergeben, sim.k.s, sim.platz_ist_frei(station))


class NieWarten(Regel):
    """Fensterregel; an keiner Station wird auf der Spur gewartet."""

    def zugang(self, sim, v, station):
        an_bruecke = _ist_bruecke(sim, station)
        h = sim.bruecken[station].uebergeben if an_bruecke else 0
        return zugang_nie_warten(v.container, h, sim.k.s, sim.platz_ist_frei(station), an_bruecke)


class _MitFlaeche(Regel):
    """Gemeinsames Nachrücken von einer Fläche neben der Brücke auf freie Plätze."""

    def _nummern(self, sim, bruecke):
        return {sim.fahrzeuge[nr].container: nr for nr in sim.flaeche[bruecke]}

    def _hole(self, sim, bruecke, k):
        sim.von_flaeche(sim.fahrzeuge[self._nummern(sim, bruecke)[k]], bruecke)

    def nachruecken(self, sim, bruecke):
        """Solange ein Platz frei ist und auf der Fläche Fahrzeuge im Fenster stehen, nimmt das mit der kleinsten Nummer einen Platz."""
        while sim.platz_ist_frei(bruecke):
            k = naechster_auf_flaeche(self._nummern(sim, bruecke), sim.bruecken[bruecke].uebergeben, sim.k.s)
            if k is None:
                return
            self._hole(sim, bruecke, k)


class Bereitstellflaeche(_MitFlaeche):
    """Wer an der Brücke noch nicht darf oder keinen Platz findet, wartet neben der Spur und rückt nach."""

    def __init__(self):
        # wie oft ein Fahrzeug über welchen Anlass nachgerückt ist (Zweig-Tests)
        self.zweige = {"platz_frei": 0, "nach_uebergabe": 0}

    def _rueckt(self, sim, bruecke, anlass):
        vorher = len(sim.flaeche[bruecke])
        self.nachruecken(sim, bruecke)
        self.zweige[anlass] += max(0, vorher - len(sim.flaeche[bruecke]))

    def zugang(self, sim, v, station):
        if not _ist_bruecke(sim, station):
            return NIMM if sim.platz_ist_frei(station) else WARTE
        return zugang_flaeche(v.container, sim.bruecken[station].uebergeben, sim.k.s, sim.platz_ist_frei(station))

    def platz_frei(self, sim, station):
        if not _ist_bruecke(sim, station):
            return False
        self._rueckt(sim, station, "platz_frei")
        return True

    def nach_uebergabe(self, sim, bruecke):
        self._rueckt(sim, bruecke, "nach_uebergabe")


class Reservierung(Regel):
    """Einfahrt nur, wenn danach für jeden früheren fehlenden Container ein Platz bleibt; an Brücken nie auf der Spur warten."""

    def zugang(self, sim, v, station):
        if not _ist_bruecke(sim, station):
            return NIMM if sim.platz_ist_frei(station) else WARTE
        br = sim.bruecken[station]
        anwesend = set(br.wartende.values())
        if br.in_uebergabe is not None:
            anwesend.add(br.uebergeben)             # die laufende Übergabe ist immer die von Container h
        return zugang_reservierung(v.container, br.uebergeben, sim.k.s, len(sim.halter[station]), anwesend)


class Aufloesen(_MitFlaeche):
    """Erkennen und Auflösen: Zugang wie beim Warten auf der Spur; blockieren s Wartende den nächsten Container, wird einer geräumt."""

    raeumt_plaetze = True

    def __init__(self, tau_s=60):
        if tau_s < 0:
            raise ValueError("Räumzeit nicht negativ")
        self.tau_s = int(tau_s)
        self.eingriffe = 0
        # welcher Weg wie oft einen freien Platz an der Brücke vergeben hat (Zweig-Tests)
        self.zweige = {"faellig": 0, "spur": 0, "fenster": 0, "nach_uebergabe": 0}

    def zugang(self, sim, v, station):
        return NIMM if sim.platz_ist_frei(station) else WARTE

    def pruefe(self, sim, bruecke):
        """Die Prüfung nach jeder Ankunft und nach jeder Übergabe an dieser Brücke."""
        br = sim.bruecken[bruecke]
        k = erkenne(set(br.wartende.values()), br.uebergeben, sim.k.s, br.in_uebergabe is not None)
        if k is None:
            return
        nr = next(nr for nr, nummer in br.wartende.items() if nummer == k)
        self.eingriffe += 1
        sim.raeume_platz(sim.fahrzeuge[nr], tau_ticks(self.tau_s))

    def ankunft_bruecke(self, sim, v, bruecke):
        self.pruefe(sim, bruecke)

    def platz_frei(self, sim, station):
        if not _ist_bruecke(sim, station):
            return False
        if not sim.platz_ist_frei(station):
            return True
        schlange = sim.platzschlange[station]
        wer = rueckkehr(set(self._nummern(sim, station)), sim.bruecken[station].uebergeben, sim.k.s, bool(schlange))
        if wer is None:
            return True
        if wer[0] == "not":
            self.zweige["faellig" if wer[1] == sim.bruecken[station].uebergeben else "fenster"] += 1
            self._hole(sim, station, wer[1])
        else:
            self.zweige["spur"] += 1
            sim.zaehler["nachruecken_auf_platz"] += 1
            sim.platz_nehmen(sim.fahrzeuge[schlange.popleft()], station)
        return True

    def nach_uebergabe(self, sim, bruecke):
        vorher = len(sim.flaeche[bruecke])
        self.nachruecken(sim, bruecke)
        self.zweige["nach_uebergabe"] += max(0, vorher - len(sim.flaeche[bruecke]))
        self.pruefe(sim, bruecke)


def baue_regel(name, s, tau_s=60, grenze=None):
    """Regel zum Namen; bei „zulassung“ ist die Auftragsgrenze L = s (`grenze` nur für das Gegenbeispiel L = s + 1)."""
    if name == WARTEN:
        return Warten()
    if name == VORBEI:
        return Weiterfahren()
    if name == FENSTER:
        return Fenster()
    if name == NIE_WARTEN:
        return NieWarten()
    if name == ZULASSUNG:
        return MitAuftragsgrenze(Warten(), s if grenze is None else grenze)
    if name == BEREITSTELL:
        return Bereitstellflaeche()
    if name == RESERVIERUNG:
        return Reservierung()
    if name == AUFLOESEN:
        return Aufloesen(tau_s)
    raise ValueError(f"unbekannte Regel: {name}")
