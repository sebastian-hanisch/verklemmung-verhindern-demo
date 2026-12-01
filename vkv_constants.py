"""Konstanten: Regler-Grenzen, feste Annahmen, Messraster, Farben, Presets und der Annahmentext."""

N_MIN, N_MAX, DEFAULT_N = 1, 24, 12
S_MIN, S_MAX, DEFAULT_S = 1, 4, 2
TAUS, DEFAULT_TAU = (0, 60, 180), 60                  # Räumzeit in Sekunden (nur Erkennen und Auflösen)
ZELLENLAENGEN, DEFAULT_ZELLE = (10, 20, 40), 20
SEED_MAX, DEFAULT_SEED = 999999, 35
DEFAULT_REGEL = "fenster"
BRUECKEN, BLOECKE, JE_BRUECKE = 3, 4, 100

REGEL_NAMEN = {
    "warten": "Auf der Spur warten (Bezug)",
    "fenster": "Fensterregel",
    "nie_warten": "Fenster, nie auf der Spur warten",
    "zulassung": "Auftragsgrenze L = s",
    "flaeche": "Bereitstellfläche",
    "reservierung": "Reservierung",
    "aufloesen": "Erkennen und Auflösen",
}
REGEL_KURZ = {"warten": "Warten", "fenster": "Fenster", "nie_warten": "nie warten", "zulassung": "L = s", "flaeche": "Bereitstellfläche",
              "reservierung": "Reservierung", "aufloesen": "Auflösen"}

# Fassungen des Messrasters: Schlüssel -> (Regel, Räumzeit). „vorbei“ ist nur das Gegenbeispiel.
VARIANTEN = ("warten", "fenster", "nie_warten", "zulassung", "flaeche", "reservierung", "aufloesen0", "aufloesen60", "aufloesen180",
             "vorbei")
VARIANTE = {"warten": ("warten", 0), "fenster": ("fenster", 0), "nie_warten": ("nie_warten", 0), "zulassung": ("zulassung", 0),
            "flaeche": ("flaeche", 0), "reservierung": ("reservierung", 0), "aufloesen0": ("aufloesen", 0),
            "aufloesen60": ("aufloesen", 60), "aufloesen180": ("aufloesen", 180), "vorbei": ("vorbei", 0)}
VARIANTE_NAMEN = {"warten": "auf der Spur warten", "fenster": "Fenster", "nie_warten": "Fenster ohne Warten", "zulassung": "L = s",
                  "flaeche": "Bereitstellfläche", "reservierung": "Reservierung", "aufloesen0": "Auflösen, τ = 0 s",
                  "aufloesen60": "Auflösen, τ = 60 s", "aufloesen180": "Auflösen, τ = 180 s", "vorbei": "Vorbeifahren ohne Fenster"}
# die Fassungen, die im Preisvergleich gezeigt werden (alle außer den beiden ohne Zusage und Gegenbeispiel)
PREIS_VARIANTEN = ("fenster", "nie_warten", "zulassung", "flaeche", "reservierung", "aufloesen0", "aufloesen60", "aufloesen180")

# Messraster der vorgerechneten Experimente. Die 100 Zufalls-Seeds standen vor der ersten Messung fest.
MESS_SEEDS = tuple(range(1000, 1100))
VERGLEICH_SEEDS = MESS_SEEDS[:20]
FLOTTEN = (6, 9, 12, 15, 18, 21, 24)
PLATZZAHLEN = (1, 2, 3, 4)
RING_KURZ_N = (17, 18, 21, 24)          # Fensterregel auf 40-m-Zellen (18 Zellen), 2 Plätze

# Gegenprobe (vollständige Suche, live)
SUCH_GRENZE = 20_000
SUCH_LAGEN = {
    "4 Zellen, 1 Brücke, 1 Block": (4, (0,), (2,)),
    "5 Zellen, 1 Brücke, 1 Block": (5, (0,), (3,)),
    "4 Zellen, 1 Brücke, 2 Blöcke": (4, (0,), (1, 2)),
    "4 Zellen, 2 Brücken, 1 Block": (4, (0, 1), (2,)),
    "5 Zellen, 2 Brücken, 1 Block": (5, (0, 1), (3,)),
}
SUCH_REGELN = ("fenster", "nie_warten", "zulassung", "flaeche", "reservierung", "aufloesen", "warten", "vorbei", "l_plus_1",
               "beliebige_folge")
SUCH_NAMEN = {**{r: REGEL_NAMEN[r] for r in SUCH_REGELN if r in REGEL_NAMEN}, "vorbei": "Vorbeifahren ohne Fenster",
              "l_plus_1": "Gegenkontrolle: Auftragsgrenze L = s + 1",
              "beliebige_folge": "Gegenkontrolle: Fensterregel, Vergabe in beliebiger Folge"}

COLOR_BRUECKE = ("#4c78a8", "#e45756", "#54a24b")      # Fahrzeugfarbe nach der Brücke seines Auftrags
COLOR_OHNE = "#9d9d9d"
COLOR_EINGRIFF = "#b279a2"
COLOR_ZELLE = "rgba(128,128,128,0.45)"
COLOR_PLATZ = "rgba(128,128,128,0.85)"
COLOR_STILLSTAND, COLOR_FERTIG = "#e45756", "#54a24b"
FARBEN_VARIANTEN = {"warten": "#9d9d9d", "fenster": "#4c78a8", "nie_warten": "#72b7b2", "zulassung": "#f58518", "flaeche": "#54a24b",
                    "reservierung": "#eeca3b", "aufloesen0": "#d4a6c8", "aufloesen60": "#b279a2", "aufloesen180": "#7a4a70",
                    "vorbei": "#e45756"}

_BASIS = {"regel": DEFAULT_REGEL, "n": DEFAULT_N, "s": DEFAULT_S, "tau": DEFAULT_TAU, "zelle": DEFAULT_ZELLE, "seed": DEFAULT_SEED}


def _preset(**abweichung):
    return {**_BASIS, **abweichung}


# Zufalls-Seed 35 stand vor der ersten Messung fest; er erfüllt alle sechs Kriterien (tests/test_app.py).
PRESETS = {
    "Fensterregel: dieser Lauf endet": _preset(),
    "L = s: hoher Preis": _preset(regel="zulassung"),
    "Große Flotte: räumen statt abweisen": _preset(regel="aufloesen", n=24),
    "Ein Warteplatz: die Fläche zählt": _preset(regel="flaeche", s=1),
    "Kleine Flotte: gleich": _preset(n=6),
    "Der Ring ist zu kurz": _preset(n=24, zelle=40),
}
PRESET_HELP = {
    "Fensterregel: dieser Lauf endet": "Fensterregel, 12 Fahrzeuge, 2 Warteplätze je Station. Zum Vergleich steht derselbe Zufalls-Seed "
                                       "mit „auf der Spur warten“ darunter.",
    "L = s: hoher Preis": "Auftragsgrenze L = s: von jeder Brücke höchstens 2 Container gleichzeitig unterwegs, die übrigen Fahrzeuge "
                          "parken.",
    "Große Flotte: räumen statt abweisen": "Erkennen und Auflösen mit 60 s Räumzeit bei 24 Fahrzeugen: blockierende Fahrzeuge werden auf "
                                           "eine Notfläche gesetzt.",
    "Ein Warteplatz: die Fläche zählt": "Bereitstellfläche mit nur einem Warteplatz je Station.",
    "Kleine Flotte: gleich": "6 Fahrzeuge: Hier greift das Fenster in diesem Lauf nie.",
    "Der Ring ist zu kurz": "40-m-Zellen (18 Zellen) und 24 Fahrzeuge: mehr Fahrzeuge als Zellen, die Zusage gilt hier nicht.",
}

# Derselbe Text steht in der App und in der README (tests/test_claims.py vergleicht beide).
ANNAHMEN_MARKDOWN = """
**Annahmen** (alle Anlagenwerte sind angenommen, an keinem Betrieb gemessen):
* 3 Containerbrücken zu je 100 Containern, 4 Stapelblöcke mit je einem Blockkran, N Fahrzeuge; hier nur Laden (Block zur Brücke).
  Abstände: Brücken 60 m, Blöcke 80 m, dazwischen zwei Verbindungen zu 150 m; Fahrt 6 m/s. Zellen je Abschnitt: Meter durch
  Zellenlänge, auf ganze Zellen gerundet (genau die Hälfte zur geraden), mindestens 1.
* Brücke: Schiffsseite 80 s (lognormal, Variationskoeffizient 0,25), Übergabe 20 s. Blockkran: 1,6 s je Stellplatzabstand
  (30 Stellplätze), 60 s allein (lognormal, 0,25), 30 s Übergabe.
* **Vergabe:** Ein freies Fahrzeug nimmt den nächsten Container der Brücke mit den wenigsten Containern unterwegs, dann dem kürzeren
  Weg, dann der kleineren Nummer. Jede Brücke vergibt und übernimmt ihre Container in Ladefolge. Ohne weiteren Auftrag verlässt das
  Fahrzeug das System.
* **Spur:** Eine Zelle wird nur betreten, wenn sie frei ist; **ein voller Ring rückt nicht gleichzeitig weiter.** Vorfahrt: Durchfahrt
  vor Ausfahrt. Ein Warteplatz wird erst frei, wenn das Fahrzeug in die nächste Spurzelle eingefahren ist.
* **Start:** Fahrzeug i steht neben der Spur an Block i modulo 4, ohne Platz und Zelle (an einem Block können das mehr als s sein);
  liegt sein erstes Ziel dort, ist es angekommen. Noch ist nichts übergeben, alle Warteplätze sind leer. **Die Zusage gilt nur für
  Zustände, die von diesem Start aus erreichbar sind; für beliebige Startzustände ist sie falsch.**
* **Flächen:** Bereitstell-, Park- und Notfläche sind unbegrenzt und ohne Wege, Größe und Rangierzeit modelliert.
* **Zeit und Vorrang:** ganze Ticks zu 1/300 s; Lognormalwerte auf Ticks gerundet. Ereignisse in der Reihenfolge (Zeit, Rang,
  laufende Nummer): Ende der Übergabe an der Brücke 0, Brücke bereit 1, Blockkran gibt das Fahrzeug frei 2, Blockkran frei 3,
  Zellenzeit endet 4, geräumter Platz nutzbar 5, Überwachung 9. Was ein Ereignis unmittelbar auslöst, geschieht in demselben Ereignis.
  Die Zusage ist ohne diese Vorrangregel formuliert; alle Zeitläufe, Häufigkeiten und Preise gelten nur mit ihr.
* **Durchsatz:** Container je Stunde zwischen 10 % und 90 % der Fertigzeiten (Ende der Übergabe plus Schiffsseite). **Verlust:**
  gegen denselben Ring ohne Kapazitätsgrenze (keine Zellenbelegung, beliebig viele Plätze) mit denselben Aufträgen.

**Grenzen:**
* Die vorgerechneten Häufigkeiten und Preise gelten für 100 feste Zufalls-Seeds je Zelle und für dieses Raster (20-m-Zellen).
* Erkennen und Auflösen, Bereitstellfläche und Auftragsgrenze benutzen Flächen, die hier nichts kosten; das begünstigt sie. Preise nie
  ohne die Flächenspalte lesen.
* Fensterregel, „nie warten“, Bereitstellfläche, Reservierung und die Rückkehr beim Auflösen setzen voraus, dass die Ladefolge bekannt
  ist.
* Die vollständige Suche deckt nur kleine Ringe. Ein abgebrochener Fall ist keine Aussage.

**Bekannte Probleme und Unsicherheiten:**
* Die zugrunde liegende Begründung der Zusage ist KI-gestützt erstellt, zusätzlich von einem zweiten KI-Helfer derselben Modellfamilie gegengelesen, nicht fachlich
  begutachtet und in kleinen Fällen maschinell geprüft.
* Mehrere einschlägige Arbeiten lagen nicht im Volltext vor; Neuheit wird nicht beansprucht.
* Ob der Nachweis der ausweglosen Kreisfahrt jede Kreisfahrt erfasst, ist nicht bewiesen. Beim Erkennen und Auflösen gilt er nicht, und
  bei Regeln mit Fenster kann er nicht anschlagen: Eine endlose Fahrt käme dort als „Abbruch ohne Befund“ heraus und wird als solcher
  gezählt.
* Einzelne Läufe können gegen den Ring ohne Kapazitätsgrenze schneller sein; die App gibt die Preise deshalb als Mittel mit Spanne an.
"""
