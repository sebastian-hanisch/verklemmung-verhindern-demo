"""Die Gegenbeispiele auf Mini-Ringen: je eine weggelassene Voraussetzung, als Schrittfolge im zeitlosen Modell.

Alle Ringe haben 4 Zellen und 3 Container je Brücke. Für die vier Fälle mit Zustand ohne Schritt ist der gezeigte Weg der kürzeste ab
einem Startzustand (Breitensuche). Für das Vorbeifahren ohne Fenster wird der ganze Zustandsraum durchsucht."""

from dataclasses import dataclass

import ring_zustand as RZ
import vkv_zustand as Z

MINI_JE_BRUECKE = 3

# Name -> (Titel, Was weggelassen ist, Argumente für vkv_zustand.fall)
FAELLE = {
    "warten": ("Fenster weggelassen: auf der Spur warten", "das Fenster (an der Brücke wird ohne Rücksicht auf die Nummer gewartet)",
               dict(regel="warten", zellen=4, brueckenzellen=(0,), blockzellen=(2,), plaetze=1, fahrzeuge=2)),
    "l_plus_1": ("Auftragsgrenze L = s + 1 statt L = s", "die Grenze L ≤ s (hier L = 2 bei einem Platz)",
                 dict(regel="zulassung", zellen=4, brueckenzellen=(0,), blockzellen=(2,), plaetze=1, fahrzeuge=2, grenze=2)),
    "ladefolge": ("Ladefolge weggelassen: Vergabe in beliebiger Folge", "die Vergabe in Ladefolge (Fensterregel, aber Containers werden in "
                  "beliebiger Folge vergeben)",
                  dict(regel="fenster", zellen=4, brueckenzellen=(0,), blockzellen=(2,), plaetze=2, fahrzeuge=1, beliebige_folge=True)),
    "n_gleich_z": ("N = Z statt N < Z: so viele Fahrzeuge wie Zellen", "die Bedingung N < Z (Fensterregel mit 4 Fahrzeugen auf 4 Zellen)",
                   dict(regel="fenster", zellen=4, brueckenzellen=(0, 1), blockzellen=(2,), plaetze=1, fahrzeuge=4)),
    "vorbei": ("Vorbeifahren ohne Fenster: nie ohne Schritt, trotzdem verloren",
               "das Fenster beim Vorbeifahren (an keiner Station wird auf der Spur gewartet)",
               dict(regel="vorbei", zellen=4, brueckenzellen=(0,), blockzellen=(2,), plaetze=1, fahrzeuge=2)),
}
MIT_TOTEM_ZUSTAND = ("warten", "l_plus_1", "ladefolge", "n_gleich_z")


def fall(name):
    kw = dict(FAELLE[name][2])
    return Z.fall(kw.pop("regel"), kw.pop("zellen"), kw.pop("brueckenzellen"), kw.pop("blockzellen"), kw.pop("plaetze"),
                  MINI_JE_BRUECKE, kw.pop("fahrzeuge"), **kw)


def beschreibung(f):
    bruecken = "1 Brücke" if f.q == 1 else f"{f.q} Brücken"
    bloecke = "1 Block" if f.b == 1 else f"{f.b} Blöcke"
    plaetze = "1 Warteplatz" if f.plaetze == 1 else f"{f.plaetze} Warteplätze"
    fz = "1 Fahrzeug" if f.fahrzeuge == 1 else f"{f.fahrzeuge} Fahrzeuge"
    return f"{f.zellen} Zellen, {bruecken}, {bloecke}, {plaetze} je Station, {fz}, {f.je_bruecke} Container je Brücke"


@dataclass
class Gegenbeispiel:
    name: str
    titel: str
    weggelassen: str
    fall: Z.Fall
    weg: list                       # Zustände entlang des gezeigten Wegs
    texte: list                     # Beschreibung je Schritt
    ende_moeglich: list             # je Zustand des Wegs: Ende noch erreichbar? None, wenn nicht bestimmt
    zahlen: dict
    wiederholt_ab: int | None = None


def _wer(v):
    return "das Fahrzeug ohne Auftrag" if v[4] < 0 else f"das Fahrzeug mit Container {v[4] + 1}"


def _gross(text):
    return text[:1].upper() + text[1:]


def _station(f, station):
    return f"Brücke {station + 1}" if station < f.q else f"Block {station - f.q + 1}"


def schritt_text(f, alt_zustand, neu_zustand):
    """Der Schritt zwischen zwei benachbarten Zuständen in Worten."""
    for name, alt, neu, z2 in Z.nachfolger(f, alt_zustand):
        if z2 != neu_zustand:
            continue
        if name == "bereit":
            return f"Brücke {alt + 1} ist bereit."
        if name == "fahrt":
            return f"{_gross(_wer(alt))} rückt von Zelle {alt[1]} in Zelle {neu[1]}."
        if name == "ausfahrt":
            return f"{_gross(_wer(alt))} fährt von {_station(f, alt[1])} in Zelle {neu[1]} ein."
        if name == "ankunft":
            if neu[0] == RZ.PLATZ:
                return f"{_gross(_wer(alt))} nimmt an {_station(f, neu[1])} einen Warteplatz."
            if neu[0] == Z.FLAECHE:
                return f"{_gross(_wer(alt))} geht an {_station(f, neu[1])} auf die Fläche."
            if neu[6] == RZ.WILL:
                return f"Kein Platz an {_station(f, neu[2])}: {_wer(alt)} wartet auf der Spur."
            return f"{_gross(_wer(alt))} fährt an {_station(f, neu[2])} eine Runde weiter."
        if name == "platz":
            return f"{_gross(_wer(alt))} rückt von der Spur auf den frei gewordenen Platz."
        if name == "nachruecken":
            return f"{_gross(_wer(alt))} rückt von der Fläche auf einen Platz nach."
        if name == "raeumen":
            return f"{_gross(_wer(alt))} wird auf die Notfläche gesetzt; sein Platz bleibt gesperrt."
        if name == "nutzbar":
            return "Ein geräumter Platz wird wieder nutzbar."
        if name == "kran":
            return f"Der Blockkran belädt {_wer(alt)}."
        if name == "uebergabe":
            return f"Brücke {alt[1] + 1} übernimmt Container {alt[4] + 1}."
        if name == "aufwecken":
            return "Ein geparktes Fahrzeug bekommt einen Auftrag oder verlässt das System."
    raise ValueError("die Zustände sind nicht benachbart")


def rechne(name):
    """Suche und Schrittfolge für ein Gegenbeispiel."""
    f = fall(name)
    titel, weggelassen, _ = FAELLE[name]
    if name in MIT_TOTEM_ZUSTAND:
        weg, _ = Z.kuerzester_weg_ohne_schritt(f)
        if weg is None:
            raise RuntimeError(f"Gegenbeispiel {name}: kein Zustand ohne Schritt gefunden")
        ende = [None] * (len(weg) - 1) + [False]
        zahlen = {"schritte": len(weg) - 1, "ohne_schritt": True, "uebergeben": sum(weg[-1][1]), "gesamt": f.q * f.je_bruecke,
                  "belegte_zellen": sum(1 for v in weg[-1][0] if v[0] == RZ.SPUR), "zellen": f.zellen}
        graph = Z.erkunde(f, 20_000)
        if graph is not None:
            nummer = {z: i for i, z in enumerate(graph.zustaende)}
            ende = [graph.ende_erreichbar[nummer[z]] for z in weg]
            zahlen.update(zustaende=len(graph.zustaende), im_kaefig=len(graph.kaefig),
                          tote_zustaende=len(graph.ohne_schritt),
                          kaefig_ab=len(graph.weg_zu(graph.kaefig[0])) - 1)
        texte = [schritt_text(f, a, b) for a, b in zip(weg, weg[1:])]
        return Gegenbeispiel(name, titel, weggelassen, f, weg, texte, ende, zahlen)
    graph = Z.erkunde(f, 20_000)
    if graph is None:
        raise RuntimeError(f"Gegenbeispiel {name}: Mini-Ring größer als die Zustandsgrenze")
    nummern, wiederholt = RZ.weg_in_den_kreis(graph)
    if wiederholt is not None:
        nummern = nummern[:-1]
    weg = [graph.zustaende[i] for i in nummern]
    texte = [schritt_text(f, a, b) for a, b in zip(weg, weg[1:])]
    if wiederholt is not None:
        zurueck = next(j for j in graph.nachfolger[nummern[-1]] if j in nummern)
        wiederholt = nummern.index(zurueck)
    zahlen = {"zustaende": len(graph.zustaende), "tote_zustaende": len(graph.ohne_schritt), "im_kaefig": len(graph.kaefig),
              "kaefig_ab": len(graph.weg_zu(graph.kaefig[0])) - 1, "schritte": len(weg) - 1, "ohne_schritt": False}
    return Gegenbeispiel(name, titel, weggelassen, f, weg, texte, [graph.ende_erreichbar[i] for i in nummern], zahlen, wiederholt)


def schrittfolge(bsp):
    """Tabelle des Wegs."""
    def wort(wert):
        return "?" if wert is None else ("ja" if wert else "nein")

    zeilen = [{"Schritt": 0, "Ende noch möglich": wort(bsp.ende_moeglich[0]), "Was geschieht": "Start"}]
    for i, text in enumerate(bsp.texte, start=1):
        zeilen.append({"Schritt": i, "Ende noch möglich": wort(bsp.ende_moeglich[i]), "Was geschieht": text})
    return zeilen


# ---------------------------------------------------------------------- Beispielzustände für die Bilder der Begründung

BILD_FALL = dict(regel="fenster", zellen=5, brueckenzellen=(0,), blockzellen=(3,), plaetze=2, je_bruecke=4, fahrzeuge=3)


def bild_fall():
    kw = dict(BILD_FALL)
    return Z.fall(kw.pop("regel"), kw.pop("zellen"), kw.pop("brueckenzellen"), kw.pop("blockzellen"), kw.pop("plaetze"),
                  kw.pop("je_bruecke"), kw.pop("fahrzeuge"), **kw)


def _wartet_an_bruecke(zustand):
    return [v for v in zustand[0] if v[0] == RZ.PLATZ and v[1] == 0 and v[6] == RZ.BEDIENUNG]


def zeigt_zaehlschritt(f, zustand):
    """Zwei Fahrzeuge warten auf den beiden Brückenplätzen auf die Übergabe, aber Container h ist nicht beide Male dabei."""
    wartend = _wartet_an_bruecke(zustand)
    return len(wartend) == f.plaetze and zustand[1][0] >= 1


def zeigt_wartenden_auf_der_spur(f, zustand):
    """Ein Fahrzeug wartet in der Zelle seiner Station auf einen Platz, und die Ausfahrzelle ist frei."""
    belegt = {v[1] for v in zustand[0] if v[0] == RZ.SPUR}
    return any(v[0] == RZ.SPUR and v[6] == RZ.WILL and (v[1] + 1) % f.zellen not in belegt for v in zustand[0])


def zeigt_leere_spur(f, zustand):
    """Niemand auf der Spur, Container offen, und das Fahrzeug mit Container h wartet an der Brücke."""
    h = zustand[1][0]
    return (0 < h < f.je_bruecke and not any(v[0] == RZ.SPUR for v in zustand[0])
            and any(v[4] == h for v in _wartet_an_bruecke(zustand)))


BILD_PRAEDIKATE = (zeigt_zaehlschritt, zeigt_wartenden_auf_der_spur, zeigt_leere_spur)


def finde_zustand(f, praedikat, grenze=100_000):
    """Der erste vom Start aus erreichbare Zustand (Breitensuche), auf den das Prädikat zutrifft, sonst None."""
    liste = list(Z.startzustaende(f))
    gesehen = set(liste)
    i = 0
    while i < len(liste) and len(liste) <= grenze:
        zustand = liste[i]
        if praedikat(f, zustand):
            return zustand
        for *_, z2 in Z.nachfolger(f, zustand):
            if z2 not in gesehen:
                gesehen.add(z2)
                liste.append(z2)
        i += 1
    return None


def bild_zustaende():
    """Je Bild der Begründung ein erreichbarer Beispielzustand auf demselben Mini-Ring (Fensterregel)."""
    f = bild_fall()
    return f, [finde_zustand(f, p) for p in BILD_PRAEDIKATE]

