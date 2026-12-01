"""Auswertung: ein Lauf als Datensatz, Zusammenfassung vieler Läufe und die Verdikte als reine Funktionen."""

from collections import Counter
from dataclasses import dataclass, replace

import ring_kern as K
import ring_pruefer as P
import vkv_constants as C
import vkv_pruefer as VP
import vkv_regeln as R
import vkv_satz as SATZ
from vkv_ring import SchutzRing
from vkv_zufall import ziehe_auftraege

AUSGANG_NAMEN = {K.FERTIG: "läuft durch", K.STILLSTAND: "Stillstand", K.KREISFAHRT: "ausweglose Kreisfahrt",
                 K.ABBRUCH: "Abbruch ohne Befund"}


@dataclass(frozen=True)
class Settings:
    regel: str = C.DEFAULT_REGEL
    n: int = C.DEFAULT_N
    s: int = C.DEFAULT_S
    tau: int = C.DEFAULT_TAU            # Räumzeit in Sekunden, wirkt nur beim Erkennen und Auflösen
    zelle: int = C.DEFAULT_ZELLE
    seed: int = C.DEFAULT_SEED
    spur_begrenzt: bool = True          # False nur für den Vergleichsring ohne Kapazitätsgrenze


def wirksam(s: Settings) -> Settings:
    """Die Räumzeit gibt es nur beim Erkennen und Auflösen."""
    return s if s.regel == R.AUFLOESEN else replace(s, tau=0)


def ohne_kapazitaet(s: Settings) -> Settings:
    """Vergleichsring: keine Zellenbelegung, beliebig viele Plätze, sonst gleich (dieselben Aufträge)."""
    return Settings(regel=R.WARTEN, n=s.n, s=K.UNBEGRENZT, tau=0, zelle=s.zelle, seed=s.seed, spur_begrenzt=False)


def konfig(s: Settings) -> K.Konfig:
    return K.Konfig(q=C.BRUECKEN, b=C.BLOECKE, je_bruecke=C.JE_BRUECKE, n=s.n, s=s.s, zellenlaenge=s.zelle,
                    spur_begrenzt=s.spur_begrenzt)


def auftraege(s: Settings) -> K.Auftraege:
    return ziehe_auftraege(s.seed, C.BRUECKEN, C.JE_BRUECKE, C.BLOECKE)


def zellen(zellenlaenge) -> int:
    return K.ring_geometrie(C.BRUECKEN, C.BLOECKE, zellenlaenge).zellen


def rechne(s: Settings, protokoll=False, beobachter=None):
    """Ein Lauf. Gibt (Simulator, Ergebnis, Regelobjekt) zurück."""
    s = wirksam(s)
    regel = R.baue_regel(s.regel, s.s, s.tau)
    sim = SchutzRing(konfig(s), auftraege(s), regel, protokoll=protokoll, beobachter=beobachter)
    return sim, sim.laufe(), regel


def durchsatz_je_stunde(abschluesse) -> float:
    """Container je Stunde zwischen 10 % und 90 % der fertigen Container (sortierte Fertigzeiten in Ticks)."""
    c = sorted(abschluesse)
    lo, hi = len(c) // 10, len(c) * 9 // 10
    if hi <= lo or c[hi] == c[lo]:
        return 0.0
    return (hi - lo) * 3600 * K.TICKS_JE_S / (c[hi] - c[lo])


def verlust_prozent(rate, referenz):
    """Durchsatzverlust gegen die Referenz in Prozent; negativ, wenn der Lauf schneller war."""
    return None if rate is None or not referenz else 100.0 * (1.0 - rate / referenz)


def kennzahlen(s: Settings) -> dict:
    """Ein Lauf als flacher Datensatz."""
    sim, e, regel = rechne(s)
    eingriffe = getattr(regel, "eingriffe", 0)
    return {
        "seed": s.seed, "ausgang": e.ausgang, "grund": e.grund, "uebergaben": e.uebergaben, "gesamt": e.gesamt,
        "rate": durchsatz_je_stunde(e.abschluesse) if e.ausgang == K.FERTIG else None,
        "abschluesse": tuple(e.abschluesse), "runden_je_container": e.runden / e.gesamt, "runden": e.runden,
        "max_flaeche": sim.max_flaeche, "max_bereitstell_not": sim.max_flaeche_art["flaeche"],
        "max_geparkt": sim.max_flaeche_art["parkt"], "eingriffe": eingriffe, "eingriffe_je_100": 100.0 * eingriffe / e.gesamt,
        "belegte_zellen": sum(z is not None for z in sim.zellen), "zellen": sim.geo.zellen,
        "letzte_s": e.letzte_uebergabe / K.TICKS_JE_S,
    }


# ---------------------------------------------------------------------- Abnahmekriterien der Presets


def preset_befund(name, seed=None) -> dict:
    """Das Abnahmekriterium eines Presets, auf die gezeigte Einstellung mit dem Zufalls-Seed `seed` angewandt.

    Rückgabe: {"erfuellt": bool, ...Messgrößen}. Die Kriterien standen im Plan der Demo, bevor gemessen wurde."""
    s = Settings(**C.PRESETS[name])
    if seed is not None:
        s = replace(s, seed=seed)
    s = wirksam(s)
    hier = kennzahlen(s)

    def mit(regel, tau=0):
        return kennzahlen(replace(s, regel=regel, tau=tau))

    if name == "Fensterregel: dieser Lauf endet":
        warten = mit(R.WARTEN)
        ok = hier["ausgang"] == K.FERTIG and hier["uebergaben"] == 300 and warten["ausgang"] == K.STILLSTAND
        return {"erfuellt": ok, "uebergaben": hier["uebergaben"], "warten_ausgang": warten["ausgang"],
                "warten_uebergaben": warten["uebergaben"]}
    if name == "L = s: hoher Preis":
        fenster = mit(R.FENSTER)
        unter = None if hier["rate"] is None or fenster["rate"] is None else 100.0 * (1.0 - hier["rate"] / fenster["rate"])
        return {"erfuellt": unter is not None and unter >= 15.0, "unter_fenster": unter}
    if name == "Große Flotte: räumen statt abweisen":
        fenster = mit(R.FENSTER)
        mehr = None if hier["rate"] is None or fenster["rate"] is None else 100.0 * (hier["rate"] / fenster["rate"] - 1.0)
        return {"erfuellt": mehr is not None and mehr > 0 and hier["eingriffe"] > 0, "mehr_als_fenster": mehr,
                "eingriffe": hier["eingriffe"]}
    if name == "Ein Warteplatz: die Fläche zählt":
        fenster = mit(R.FENSTER)
        mehr = None if hier["rate"] is None or fenster["rate"] is None else 100.0 * (hier["rate"] / fenster["rate"] - 1.0)
        return {"erfuellt": mehr is not None and mehr >= 5.0 and hier["max_flaeche"] > 0, "mehr_als_fenster": mehr,
                "flaeche": hier["max_flaeche"]}
    if name == "Kleine Flotte: gleich":
        andere = [mit(R.ZULASSUNG), mit(R.BEREITSTELL), mit(R.AUFLOESEN, C.DEFAULT_TAU)]
        gleich = [x["abschluesse"] == hier["abschluesse"] for x in andere]
        return {"erfuellt": hier["ausgang"] == K.FERTIG and all(gleich), "gleich": gleich}
    if name == "Der Ring ist zu kurz":
        ok = hier["ausgang"] == K.STILLSTAND and hier["belegte_zellen"] == hier["zellen"] == 18
        return {"erfuellt": ok, "ausgang": hier["ausgang"], "belegt": hier["belegte_zellen"], "zellen": hier["zellen"],
                "uebergaben": hier["uebergaben"]}
    raise ValueError(f"Preset ohne Kriterium: {name}")


def preset_zaehlung(name, seeds=C.MESS_SEEDS) -> int:
    """Bei wie vielen der festen Zufalls-Seeds erfüllt die Einstellung des Presets sein Kriterium?"""
    return sum(preset_befund(name, seed)["erfuellt"] for seed in seeds)


# ---------------------------------------------------------------------- viele Läufe


def mittel(werte):
    werte = [w for w in werte if w is not None]
    return sum(werte) / len(werte) if werte else None


def fasse_zusammen(zeilen, referenz, fenster) -> dict:
    """Eine Rasterzelle. `referenz`: Durchsatz ohne Kapazitätsgrenze je Seed; `fenster`: Datensätze der Fensterregel je Seed."""
    ausgaenge = Counter(z["ausgang"] for z in zeilen)
    verluste = [verlust_prozent(z["rate"], ref) for z, ref in zip(zeilen, referenz)]
    gueltig = [v for v in verluste if v is not None]
    return {
        "laeufe": len(zeilen), K.FERTIG: ausgaenge[K.FERTIG], K.STILLSTAND: ausgaenge[K.STILLSTAND],
        K.KREISFAHRT: ausgaenge[K.KREISFAHRT], K.ABBRUCH: ausgaenge[K.ABBRUCH],
        "verlust": mittel(verluste), "verlust_min": min(gueltig) if gueltig else None,
        "verlust_max": max(gueltig) if gueltig else None,
        "raten": [z["rate"] for z in zeilen],
        "runden_je_container": mittel([z["runden_je_container"] for z in zeilen]),
        "max_flaeche": max(z["max_flaeche"] for z in zeilen),
        "max_bereitstell_not": max(z["max_bereitstell_not"] for z in zeilen),
        "max_geparkt": max(z["max_geparkt"] for z in zeilen),
        "eingriffe_je_100": mittel([z["eingriffe_je_100"] for z in zeilen]),
        "eingriffe": sum(z["eingriffe"] for z in zeilen),
        "wie_fenster": sum(z["abschluesse"] == f["abschluesse"] for z, f in zip(zeilen, fenster)),
        "spur_voll": sum(z["ausgang"] != K.FERTIG and z["belegte_zellen"] == z["zellen"] for z in zeilen),
    }


def nicht_fertig(zelle) -> int:
    return zelle["laeufe"] - zelle[K.FERTIG]


def daneben_zahlen(ring, mini, s=2):
    """Zahlen zum Gegenbeispiel neben der Zusage: `mini` aus dem Mini-Ring, dazu der Zeitlauf aus dem vorgerechneten Raster
    (`ring[(N)]`: Rasterzellen mit `vorbei` bei s Plätzen). `ab_n`: kleinste Flotte, ab der in keiner gemessenen Flotte ein Lauf
    zu Ende kam (None, wenn auch bei der größten Läufe enden)."""
    flotten = sorted(ring)
    ab = None
    for n in reversed(flotten):
        if ring[n]["vorbei"][K.FERTIG]:
            break
        ab = n
    gezeigt = [n for n in flotten if ab is not None and n >= ab]
    return {"zustaende": mini["zustaende"], "im_kaefig": mini["im_kaefig"], "kaefig_ab": mini["kaefig_ab"], "s": s, "ab_n": ab,
            "flotten": flotten, "laeufe": ring[flotten[0]]["vorbei"]["laeufe"],
            "nicht_fertig": sum(nicht_fertig(ring[n]["vorbei"]) for n in gezeigt),
            "kreisfahrten": sum(ring[n]["vorbei"][K.KREISFAHRT] for n in gezeigt),
            "davor": [(n, nicht_fertig(ring[n]["vorbei"])) for n in flotten if n not in gezeigt and nicht_fertig(ring[n]["vorbei"])]}


def paar(raten_a, raten_b):
    """Gepaart je Auftragssatz: (a mit mehr Durchsatz, gleich, verglichene Läufe) – nur Seeds, bei denen beide zu Ende kamen."""
    paare = [(a, b) for a, b in zip(raten_a, raten_b) if a is not None and b is not None]
    return sum(a > b for a, b in paare), sum(a == b for a, b in paare), len(paare)


def raster_gruppe(n, s, zellenlaenge=C.DEFAULT_ZELLE, varianten=C.VARIANTEN, seeds=C.MESS_SEEDS):
    """Alle Regelfassungen für eine Flotte und Platzzahl über dieselben Seeds: {Schlüssel: Rasterzelle}.

    Der erste Datensatz jeder Zelle steht vollständig dabei, damit ein Test ihn nachrechnen kann."""
    referenz = [kennzahlen(ohne_kapazitaet(Settings(n=n, s=s, zelle=zellenlaenge, seed=seed)))["rate"] for seed in seeds]
    fenster = [kennzahlen(Settings(regel=R.FENSTER, n=n, s=s, tau=0, zelle=zellenlaenge, seed=seed)) for seed in seeds]
    aus = {}
    for schluessel in varianten:
        regel, tau = C.VARIANTE[schluessel]
        if regel == R.FENSTER:
            zeilen = fenster
        else:
            zeilen = [kennzahlen(Settings(regel=regel, n=n, s=s, tau=tau, zelle=zellenlaenge, seed=seed)) for seed in seeds]
        zelle = fasse_zusammen(zeilen, referenz, fenster)
        zelle["referenz_rate"] = mittel(referenz)
        zelle["erster_lauf"] = {k: v for k, v in zeilen[0].items() if k != "abschluesse"}
        aus[schluessel] = zelle
    return aus


# ---------------------------------------------------------------------- der gezeigte Lauf


@dataclass
class Analyse:
    settings: Settings
    sim: object
    ergebnis: K.Ergebnis
    regel: object
    verletzungen: list
    rate: float | None
    referenz_rate: float | None
    daten: dict

    @property
    def eingriffe(self):
        return getattr(self.regel, "eingriffe", 0)

    @property
    def verlust(self):
        return verlust_prozent(self.rate, self.referenz_rate)


def analyse(s: Settings) -> Analyse:
    """Ein Lauf mit Protokoll, geprüft (Spurprüfer, Regelprüfer, Invarianten nach jedem Ereignis), samt Vergleichsring."""
    s = wirksam(s)
    beobachter = VP.SatzBeobachter(s.regel)
    sim, e, regel = rechne(s, protokoll=True, beobachter=beobachter)
    k = sim.k
    verletzungen = P.pruefe(e.protokoll, q=k.q, b=k.b, je_bruecke=k.je_bruecke, s=k.s, zellenlaenge=k.zellenlaenge, betrieb=k.betrieb,
                            gruppe=1, n=k.n, auftraege=sim.a, spur_begrenzt=True)
    verletzungen += VP.pruefe_regel(e.protokoll, s.regel, q=k.q, b=k.b, s=k.s, n=k.n, tau_s=s.tau)
    verletzungen += beobachter.verletzungen
    _, ref, _ = rechne(ohne_kapazitaet(s))
    daten = {
        "belegte_zellen": sum(z is not None for z in sim.zellen), "zellen": sim.geo.zellen, "max_flaeche": sim.max_flaeche,
        "max_bereitstell_not": sim.max_flaeche_art["flaeche"], "max_geparkt": sim.max_flaeche_art["parkt"],
        "runden_je_container": e.runden / e.gesamt,
    }
    return Analyse(s, sim, e, regel, verletzungen, durchsatz_je_stunde(e.abschluesse) if e.ausgang == K.FERTIG else None,
                   durchsatz_je_stunde(ref.abschluesse), daten)


def uebergabezeiten(e: K.Ergebnis) -> tuple:
    """(Zeit, Brücke, Container) je Übergabeende; braucht ein Protokoll."""
    return tuple((x[0], x[3], x[4]) for x in e.protokoll if x[1] == "uebergabe_ende")


def vergleich_seeds(s: Settings, seeds=C.VERGLEICH_SEEDS) -> dict:
    """Alle Regeln der Auswahl für die eingestellte Flotte, Platzzahl und Zellenlänge über 20 feste Seeds."""
    tau_auf = s.tau if s.regel == R.AUFLOESEN else C.DEFAULT_TAU
    referenz = [kennzahlen(ohne_kapazitaet(replace(s, seed=seed)))["rate"] for seed in seeds]
    fenster = [kennzahlen(Settings(R.FENSTER, s.n, s.s, 0, s.zelle, seed)) for seed in seeds]
    aus = {}
    for regel in R.REGELN:
        zeilen = fenster if regel == R.FENSTER else [
            kennzahlen(Settings(regel, s.n, s.s, tau_auf if regel == R.AUFLOESEN else 0, s.zelle, seed)) for seed in seeds]
        aus[regel] = fasse_zusammen(zeilen, referenz, fenster)
    return aus


# ---------------------------------------------------------------------- Texte


def zahl(x, stellen=1, vorzeichen=False) -> str:
    """Deutsche Schreibweise mit Dezimalkomma und Leerzeichen zwischen den Tausendern; nie „-0“."""
    if round(x, stellen) == 0:
        x = 0.0
    text = f"{x:+,.{stellen}f}" if vorzeichen else f"{x:,.{stellen}f}"
    return text.replace(",", " ").replace(".", ",")


def anzahl(n, einzahl, mehrzahl) -> str:
    """„1 Übergabe“, „0 Übergaben“, „7 Übergaben“."""
    return f"{zahl(n, 0)} {einzahl if n == 1 else mehrzahl}"


def verdict_voraussetzung(regel, n, zellen_zahl):
    """Gilt die Zusage für diese Einstellung? Eine verletzte Voraussetzung heißt „Zusage gilt hier nicht“, nie „steht“."""
    if n >= zellen_zahl:
        return "warning", (f"**Voraussetzung N < Z verletzt** (N = {n}, Z = {zellen_zahl}): **Die Zusage gilt hier nicht.** Das heißt "
                           "nicht, dass jeder Lauf stehen bleibt; was dieser Lauf tut, zeigt nur der Lauf selbst.")
    kopf = f"N = {n} ist kleiner als Z = {zellen_zahl}, und die Container werden in Ladefolge vergeben. "
    schluss = " Gemeint sind die vom Startzustand dieser Demo aus erreichbaren Zustände im zeitlosen Modell."
    schluss += " **Daraus folgt nicht, dass dieser Lauf endet.**"
    if regel in SATZ.REGELN_MIT_ZUSAGE:
        return "info", kopf + f"Für die gewählte Regel gilt die Zusage: {SATZ.zusage_kurz()}" + schluss
    if regel == SATZ.REGEL_ZUSATZ:
        return "info", kopf + f"Für die Reservierung lässt sich die Zusage übertragen (Zusatz): {SATZ.zusage_kurz()}" + schluss
    if regel == R.AUFLOESEN:
        return "info", kopf + ("Für „Erkennen und Auflösen“ gibt es **keine Zusage**. Unten steht nur, was die vollständige Suche in "
                               "kleinen Ringen gezählt hat, und was die Läufe zeigen.")
    return "warning", kopf + ("Für „auf der Spur warten“ gibt es **keine Zusage**. Ein Gegenbeispiel mit einem Zustand ohne Schritt "
                              "steht im Reiter „Eine Voraussetzung weglassen“.")


def verdict_ausgang(ausgang, *, uebergaben, gesamt, belegte_zellen, zellen_zahl, letzte_s):
    """Was der gezeigte Lauf getan hat. Ein Abbruch zählt weder als Erfolg noch als Stillstand."""
    stand = f"{zahl(uebergaben, 0)} von {anzahl(gesamt, 'Container', 'Containern')} übergeben"
    if ausgang == K.FERTIG:
        return "success", (f"**Dieser Lauf kommt zu Ende:** {stand}, die letzte Übergabe nach {zahl(letzte_s, 0)} s. Das ist ein "
                           "Befund über diesen einen Lauf.")
    if ausgang == K.STILLSTAND:
        return "error", (f"**Stillstand:** {stand}. Die Ereignisliste ist leer, es kann nie wieder etwas geschehen. "
                         f"{belegte_zellen} von {zellen_zahl} Spurzellen sind belegt.")
    if ausgang == K.KREISFAHRT:
        return "error", (f"**Ausweglose Kreisfahrt:** {stand}. Fahrzeuge fahren weiter, aber jede Brücke mit offenen Containern ist "
                         "nachweislich für immer zu.")
    return "warning", (f"**Abbruch ohne Befund:** {stand}. Eine Zeit- oder Schrittgrenze hat den Lauf beendet (3 600 s ohne Übergabe "
                       "oder die Schrittgrenze). Weder ein Stillstand noch eine ausweglose Kreisfahrt ist nachgewiesen; dieser Ausgang "
                       "zählt weder als Erfolg noch als Stillstand.")


def verdict_preis(verlust, max_bereitstell_not, max_geparkt, eingriffe, runden_je_container, regel):
    """Was die Regel in diesem Lauf gekostet hat; der Verlust nie ohne die Fläche."""
    if verlust is None:
        kopf = "Kein Durchsatz, weil der Lauf nicht zu Ende gekommen ist. "
    elif round(verlust, 1) < 0:
        kopf = (f"Gegen den Ring ohne Kapazitätsgrenze mit denselben Aufträgen ist dieser Lauf **{zahl(-verlust)} % schneller** "
                "(bei einzelnen Läufen kommt das vor). ")
    else:
        kopf = f"Gegen den Ring ohne Kapazitätsgrenze mit denselben Aufträgen verliert dieser Lauf **{zahl(verlust)} %** Durchsatz. "
    teile = []
    if max_bereitstell_not:
        art = "Notfläche" if regel == R.AUFLOESEN else "Bereitstellfläche"
        teile.append(f"**{art}:** bis zu {anzahl(max_bereitstell_not, 'Fahrzeug', 'Fahrzeuge')} gleichzeitig")
    if max_geparkt:
        teile.append(f"**Parkfläche:** bis zu {anzahl(max_geparkt, 'Fahrzeug', 'Fahrzeuge')} gleichzeitig")
    flaeche = "; ".join(teile) if teile else "Keine Fläche neben der Spur belegt"
    rest = f"{flaeche}. Zusatzrunden je Container: {zahl(runden_je_container, 2)}."
    if regel == R.AUFLOESEN:
        rest += f" Eingriffe: {zahl(eingriffe, 0)}."
    return "info", kopf + rest


def verdict_vergleich(zeilen):
    """20 Seeds, alle Regeln: Zählungen, keine Rangliste. `zeilen`: {Regel: Rasterzelle}."""
    schutz = [r for r in zeilen if r != R.WARTEN]
    offen = {r: nicht_fertig(zeilen[r]) for r in schutz if nicht_fertig(zeilen[r])}
    laeufe = zeilen[R.WARTEN]["laeufe"]
    text = (f"**Auf der Spur warten:** {anzahl(nicht_fertig(zeilen[R.WARTEN]), 'Lauf', 'Läufe')} von {laeufe} ohne Ende. ")
    if not offen:
        return "info", text + f"Unter den übrigen {len(schutz)} Regeln kam in diesen {laeufe} Läufen je Regel jeder zu Ende."
    teile = ", ".join(f"{C.REGEL_KURZ[r]}: {x}" for r, x in offen.items())
    return "warning", text + f"Auch unter anderen Regeln blieben Läufe ohne Ende ({teile}, je von {laeufe})."


def ausgaenge_text(zellen_liste):
    summe = {k: sum(z[k] for z in zellen_liste) for k in (K.STILLSTAND, K.KREISFAHRT, K.ABBRUCH)}
    return (f"{anzahl(summe[K.STILLSTAND], 'Stillstand', 'Stillstände')}, "
            f"{anzahl(summe[K.KREISFAHRT], 'Kreisfahrt', 'Kreisfahrten')}, "
            f"{anzahl(summe[K.ABBRUCH], 'Abbruch ohne Befund', 'Abbrüche ohne Befund')}")


def verdict_kosten(je_regel, s):
    """Raster bei s Plätzen: {Variante: {N: Rasterzelle}} für die Regeln der Zusage, die Reservierung und das Auflösen."""
    alle = [z for je_n in je_regel.values() for z in je_n.values()]
    laeufe = sum(z["laeufe"] for z in alle)
    ohne_ende = sum(nicht_fertig(z) for z in alle)
    kopf = (f"Bei {anzahl(s, 'Platz', 'Plätzen')} je Station, {len(je_regel)} Regelfassungen und "
            f"{len(next(iter(je_regel.values())))} Flotten: "
            f"{zahl(laeufe - ohne_ende, 0)} von {zahl(laeufe, 0)} Läufen kamen zu Ende ({ausgaenge_text(alle)}). ")
    teile = []
    for variante, je_n in je_regel.items():
        werte = [z["verlust"] for z in je_n.values() if z["verlust"] is not None]
        flaeche = max(z["max_flaeche"] for z in je_n.values())
        if werte:
            zusatz = f", Fläche bis {flaeche}" if flaeche else ", keine Fläche"
            teile.append(f"{C.VARIANTE_NAMEN[variante]}: {zahl(min(werte))} bis {zahl(max(werte))} %{zusatz}")
    text = kopf + "Mittlerer Verlust über die Flotten – " + "; ".join(teile) + ". Die Verluste gelten nie ohne die Flächenspalte."
    return ("info" if ohne_ende == 0 else "warning"), text


def vorsprung_zellen(raster, varianten, punkte=2.0):
    """Rasterzellen, in denen eine Fassung beim mittleren Verlust mindestens `punkte` vor allen anderen liegt: {(s, N): Fassung}.

    `raster`: {(s, N): {Variante: Rasterzelle}}."""
    aus = {}
    for ort, je in raster.items():
        werte = sorted((je[v]["verlust"], v) for v in varianten if je[v]["verlust"] is not None)
        if len(werte) >= 2 and werte[1][0] - werte[0][0] >= punkte:
            aus[ort] = werte[0][1]
    return aus


VORSPRUNG_VARIANTEN = ("fenster", "nie_warten", "zulassung", "flaeche", "reservierung", "aufloesen60")


def verdict_vorsprung(ganz, punkte=2.0):
    """Liegt irgendwo eine Fassung deutlich vor allen anderen? `ganz`: {(s, N): {Variante: Rasterzelle}}. Eine Zählung, keine
    Rangliste."""
    vorn = vorsprung_zellen(ganz, VORSPRUNG_VARIANTEN, punkte)
    je = Counter(vorn.values())
    namen = ", ".join(C.VARIANTE_NAMEN[v] for v in VORSPRUNG_VARIANTEN)
    kopf = f"**Keine Rangliste.** Verglichen über {anzahl(len(ganz), 'Zelle', 'Zellen')} (s = 1 bis 4): {namen}. "
    if not vorn:
        return "info", kopf + f"In keiner Zelle liegt eine Fassung um mindestens {zahl(punkte, 0)} Punkte vor allen anderen."
    teile = "; ".join(f"{C.VARIANTE_NAMEN[v]} in {anzahl(x, 'Zelle', 'Zellen')}" for v, x in sorted(je.items(), key=lambda p: -p[1]))
    text = (f"Um mindestens {zahl(punkte, 0)} Punkte beim mittleren Verlust vor allen anderen liegt: {teile} "
            f"(zusammen {len(vorn)} von {len(ganz)}). ")
    groesster = reservierung_gegen_fenster(ganz)[0]
    if groesster < punkte:
        text += (f"Fensterregel und Reservierung liegen nirgends {zahl(punkte, 0)} Punkte auseinander, deshalb kann hier keine der "
                 "beiden allein so weit vorn sein. ")
    return "info", kopf + text + "Flächen kosten in diesem Modell nichts."


def reservierung_gegen_fenster(ganz):
    """(größter Abstand des mittleren Verlusts in Punkten, Zellen mit denselben Fertigzeiten in allen Läufen, Zellen)."""
    abstaende = [abs(je["reservierung"]["verlust"] - je["fenster"]["verlust"]) for je in ganz.values()
                 if je["reservierung"]["verlust"] is not None and je["fenster"]["verlust"] is not None]
    gleich = sum(je["reservierung"]["wie_fenster"] == je["reservierung"]["laeufe"] for je in ganz.values())
    return max(abstaende), gleich, len(ganz)


def verdict_reservierung(ganz):
    groesster, gleich, alle = reservierung_gegen_fenster(ganz)
    if gleich == alle:
        return "warning", ("Reservierung und Fensterregel haben in allen Zellen dieselben Fertigzeiten: In diesem Raster ist die "
                           "Reservierung keine eigene Regel.")
    return "info", (f"**Reservierung gegen Fensterregel:** Der mittlere Verlust unterscheidet sich in {alle} Zellen um höchstens "
                    f"{zahl(groesster, 2)} Punkte; in {gleich} von {alle} Zellen sind alle Läufe auf den Tick gleich.")


SICHTBAR = 0.05            # kleinster Abstand in Punkten, der bei einer Nachkommastelle als Unterschied sichtbar ist


def verdict_aufloesen(zeilen, s):
    """Erkennen und Auflösen gegen die Fensterregel bei s Plätzen: {N: {Variante: Rasterzelle}} (Varianten fenster, aufloesen0/60/180).

    „Kleiner“ heißt: mindestens 0,05 Punkte, also in der Anzeige mit einer Nachkommastelle sichtbar."""
    teile = []
    for variante in ("aufloesen0", "aufloesen60", "aufloesen180"):
        besser = [n for n, je in zeilen.items() if je[variante]["verlust"] is not None and je["fenster"]["verlust"] is not None
                  and je["fenster"]["verlust"] - je[variante]["verlust"] >= SICHTBAR]
        mehr, gleich, m = paar(zeilen[max(zeilen)][variante]["raten"], zeilen[max(zeilen)]["fenster"]["raten"])
        tau = C.VARIANTE[variante][1]
        teile.append(f"τ = {tau} s: mindestens 0,05 Punkte weniger mittlerer Verlust als die Fensterregel bei {len(besser)} von "
                     f"{anzahl(len(zeilen), 'Flotte', 'Flotten')}; bei N = {max(zeilen)} in {mehr} von "
                     f"{anzahl(m, 'Auftragssatz', 'Auftragssätzen')} mehr Durchsatz")
    eingriffe = sum(je["aufloesen60"]["eingriffe"] for je in zeilen.values())
    text = f"Bei {anzahl(s, 'Platz', 'Plätzen')}: " + "; ".join(teile) + f". Eingriffe bei τ = 60 s zusammen: {zahl(eingriffe, 0)}."
    if eingriffe == 0:
        return "warning", text + " **Ohne Eingriffe wäre dies nicht „Erkennen und Auflösen“.**"
    return "info", text


def verdict_gegenbeispiel(bsp_zahlen):
    """Befund eines Mini-Rings."""
    z = bsp_zahlen
    if z["ohne_schritt"]:
        text = (f"**Zustand ohne möglichen Schritt** nach {anzahl(z['schritte'], 'Schritt', 'Schritten')} (kürzester Weg), "
                f"{z['uebergeben']} von {z['gesamt']} Containern übergeben.")
        if "zustaende" in z:
            text += (f" Vollständig durchsucht: {zahl(z['zustaende'], 0)} Zustände, von {zahl(z['im_kaefig'], 0)} aus führt kein Weg "
                     f"mehr zum Ende (der früheste nach {anzahl(z['kaefig_ab'], 'Schritt', 'Schritten')}).")
        return "error", text
    if z["im_kaefig"] == 0:
        return "info", f"Vollständig durchsucht: {zahl(z['zustaende'], 0)} Zustände, kein Fund."
    return "warning", (f"**Nie ohne Schritt, trotzdem verloren:** Von {zahl(z['zustaende'], 0)} Zuständen ist "
                       f"{'keiner' if z['tote_zustaende'] == 0 else zahl(z['tote_zustaende'], 0)} mit offenen Containern ohne möglichen Schritt; von "
                       f"{zahl(z['im_kaefig'], 0)} aus führt aber kein Weg mehr zum Ende, der früheste ist nach "
                       f"{anzahl(z['kaefig_ab'], 'Schritt', 'Schritten')} erreicht.")


def verdict_gegenprobe(ergebnis, grenze):
    """Befund der Live-Suche für einen gewählten Mini-Ring. Ein Abbruch ist keine Aussage."""
    if not ergebnis["vollstaendig"]:
        return "info", (f"**Abgebrochen:** mehr als {zahl(grenze, 0)} erreichbare Zustände. **Keine Aussage** – weder dafür noch "
                        "dagegen. Wählen Sie einen kleineren Ring.")
    tot, kaefig, alle = ergebnis["ohne_schritt"], ergebnis["kaefig"], ergebnis["zustaende"]
    kopf = f"Vollständig durchsucht: {anzahl(alle, 'Zustand', 'Zustände')}. "
    zahlen = (f"Ohne möglichen Schritt bei offenen Containern: **{zahl(tot, 0)}**. Von wo kein Weg mehr zum Ende führt: "
              f"**{zahl(kaefig, 0)}**. ")
    schluss = "Das ist eine Zählung für genau diesen Ring, kein Satz über andere."
    if tot:
        return "error", kopf + zahlen + schluss
    if kaefig:
        return "warning", kopf + zahlen + "Es geht immer weiter, aber nicht überall noch bis zum Ende. " + schluss
    return "success", kopf + zahlen + schluss
