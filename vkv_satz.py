"""Wortlaut der Zusage, ihrer Voraussetzungen und der Begründung. Alle Texte der App zur Zusage kommen aus dieser Datei.

Zugesagt ist nur, was hier steht. `tests/test_satz.py` prüft, dass nirgends eine weiter gehende Zusage formuliert wird."""

REGELN_MIT_ZUSAGE = ("fenster", "nie_warten", "zulassung", "flaeche")
REGEL_ZUSATZ = "reservierung"

HERKUNFT = ("Die zugrunde liegende Begründung ist KI-gestützt erstellt, zusätzlich von einem zweiten KI-Helfer derselben Modellfamilie gegengelesen und nicht fachlich "
            "begutachtet; die Ergänzungen aus dem Gegenlesen, die die gezeigte Zusage betreffen, sind eingearbeitet, und die Aussage ist in "
            "kleinen Fällen maschinell geprüft. Der Zusatz zur Reservierung war nicht Teil des Gegenlesens.")

STARTZUSTAND = ("Noch ist nichts übergeben, alle Warteplätze sind leer. Die Fahrzeuge werden der Nummer nach versorgt: Fahrzeug i steht "
                "neben der Spur an Block i modulo Blockzahl, ohne Platz und ohne Zelle (an einem Block können das mehr als s "
                "Fahrzeuge sein), und bekommt den nächsten Container einer Brücke in Ladefolge. Wer keinen bekommt, parkt (L = s) oder "
                "scheidet aus.")

VORAUSSETZUNGEN = (
    ("V1", "Ein Einbahnring, jede Station an einer eigenen Zelle; eine Zelle wird nur frei betreten."),
    ("V2", "Mindestens ein Fahrzeug und weniger Fahrzeuge als Spurzellen: 1 ≤ N < Z."),
    ("V3", "Je Brücke werden die Container in Ladefolge vergeben; ein Fahrzeug je Container, ein Container je Fahrzeug. Nach einer "
           "Übergabe bekommt das Fahrzeug seinen nächsten Auftrag im selben Schritt."),
    ("V4", "Die Warteplätze liegen neben der Spur, jeder ist einzeln verlassbar, die Brücke kann jeden bedienen. Sie übernimmt nur den "
           "Container h, und nur von einem Fahrzeug, das ihn beladen auf einen ihrer Plätze gebracht hat."),
    ("V5", "Ohne Auftrag verlässt ein Fahrzeug sofort das System (bei L = s: es parkt) und gibt seinen Platz frei."),
    ("V6", "Jeder Blockkran darf jedes bei ihm wartende Fahrzeug beginnen, jeder Container ist verfügbar; die Brücken sind voneinander "
           "unabhängig."),
    ("V7", "Jede Fahrt, Bedienung, Vorbereitung und Übergabe endet; nichts fällt aus."),
    ("V8", "Flächen neben der Spur sind unbegrenzt und jederzeit verlassbar. Auf die Spur geht es von einem Platz, vom Startplatz neben der Spur oder aus dem Parken "
           "in die freie Zelle, die in Fahrtrichtung auf die Station folgt (die Ausfahrzelle); von der Bereitstell- oder Notfläche geht "
           "es zuerst auf einen freien Platz. Bei L = s wird geweckt, sobald ein Auftrag zulässig ist."),
)

PARKHINWEIS = ("In dem hier gerechneten Modell wählt nach einer Übergabe das übergebende Fahrzeug zuerst. Bei L = s bekommt deshalb "
               "ein geparktes Fahrzeug nie wieder einen Auftrag; geweckt wird es nur, um das System zu verlassen.")

# Gegenbeispiel bei beliebigem Startzustand (tests/test_startzustand.py rechnet es nach)
START_GEGENBEISPIEL = ("**Für beliebige Startzustände ist die Aussage falsch.** Beispiel mit 3 Zellen und 1 Warteplatz: Steht am Anfang "
                       "das Fahrzeug mit Container 2 schon am Brückenplatz und das mit Container 1 noch auf der Spur, so wartet bei der "
                       "Fensterregel, bei L = s und bei der Bereitstellfläche nach wenigen Schritten jeder auf den anderen: Kein "
                       "Schritt ist mehr möglich. Aus dem Startzustand oben entsteht diese Lage unter der Fensterregel und der "
                       "Bereitstellfläche nicht, weil Container 2 dort erst an den Platz darf, wenn er im Fenster ist, und bei L = s "
                       "nicht, weil er erst nach Übergabe von Container 1 vergeben wird.")


def zusage_kurz():
    return "Es gibt keinen Zustand mit offenen Containern ohne möglichen Schritt."


def zusage_text():
    """Die Zusage mit ihrem Geltungsbereich."""
    kopf = ("**Zusage** für Fensterregel, Fensterregel ohne Warten auf der Spur, Auftragsgrenze L = s und Bereitstellfläche, unter den "
            "Voraussetzungen V1 bis V8:\n\n")
    kern = f"> **{zusage_kurz()}**\n\n"
    geltung = ("**Gemeint sind die Zustände, die vom Startzustand dieser Demo aus erreichbar sind**, im zeitlosen Modell: In jedem "
               "Zustand darf jeder gerade mögliche Schritt als nächster geschehen. ")
    zusatz = ("Die Reservierung lässt an Brücken nur Nummern im Fenster ein; für sie lässt sich die Aussage übertragen (Zusatz). Für "
              "„Erkennen und Auflösen“ gilt die Zusage nicht.")
    return kopf + kern + geltung + zusatz


def start_text():
    return f"**Startzustand (gehört zur Zusage):** {STARTZUSTAND}\n\n{START_GEGENBEISPIEL}"


def daneben_text(zahlen):
    """Das Gegenbeispiel, das direkt neben der Zusage steht.

    `zahlen`: zustaende, im_kaefig, kaefig_ab (Mini-Ring); ab_n, laeufe, flotten (Liste), nicht_fertig, kreisfahrten, s (Zeitlauf)."""
    kopf = ("**Direkt daneben: Vorbeifahren ohne Fenster.** An keiner Station wird auf der Spur gewartet, und es gibt kein "
            "Fenster. ")
    mini = (f"Im Mini-Ring (4 Zellen, 1 Brücke, 1 Block, 1 Platz, 2 Fahrzeuge, 3 Container) gibt es unter dieser Regel **keinen** erreichbaren "
            "Zustand mit offenen Containern ohne möglichen Schritt; "
            f"von {zahlen['im_kaefig']} der {zahlen['zustaende']} Zustände führt aber kein Weg mehr zum Ende, der erste ist nach "
            f"{zahlen['kaefig_ab']} Schritten erreicht. ")
    flotten = ", ".join(str(n) for n in zahlen["flotten"])
    lauf = (f"Im Zeitlauf (34 Zellen, {zahlen['s']} Warteplätze je Station, je {zahlen['laeufe']} Läufe mit N = {flotten}) kam sie "
            f"ab N = {zahlen['ab_n']} in keinem gemessenen Lauf zu Ende; ")
    davor = "".join(f" (bei N = {n} sind es {c} von {zahlen['laeufe']})" for n, c in zahlen.get("davor", []))
    if zahlen["kreisfahrten"] == zahlen["nicht_fertig"]:
        lauf += f"alle {zahlen['nicht_fertig']} nicht beendeten Läufe sind ausweglose Kreisfahrten{davor}. "
    else:
        lauf += (f"von {zahlen['nicht_fertig']} nicht beendeten Läufen sind {zahlen['kreisfahrten']} nachweislich ausweglose "
                 f"Kreisfahrten{davor}. ")
    schluss = ("**Der Satz „es gibt keinen Zustand mit offenen Containern ohne möglichen Schritt“ gilt auch für diese Regel.** Aus der Zusage folgt deshalb "
               "**nicht** „kann nicht stehen bleiben“: Ein Lauf kann endlos weiterfahren, ohne je wieder eine Übergabe zu schaffen.")
    return kopf + mini + lauf + schluss


def nicht_ausgesagt():
    teile = ["dass ein Lauf mit festen Dauern und fester Vorrangregel endet",
             "dass er nicht in einer ausweglosen Kreisfahrt hängen bleibt", "irgendetwas über andere Startzustände",
             "irgendetwas über den Durchsatz", "Netze mit Kreuzungen oder mehreren Spuren", "andere Vergabefolgen",
             "Ausfälle von Fahrzeugen, Kränen oder Brücken"]
    return "**Nicht ausgesagt ist:** " + "; ".join(teile) + "."


def zusage_je_regel(regel):
    """Kurzform der Zusage je Regel, für die Erklärtabelle."""
    if regel in REGELN_MIT_ZUSAGE:
        return "ja (V1 bis V8)"
    if regel == REGEL_ZUSATZ:
        return "als Zusatz übertragen"
    if regel == "aufloesen":
        return "nein"
    return "nein (siehe Gegenbeispiel)"


def beweis_bilder():
    """Die Begründung in Bildern: Liste (Titel, Text), der Zählschritt und die beiden Fälle."""
    return [
        ("Bild 1 – Zählschritt",
         "„Auf die Übergabe wartet“ ein Fahrzeug, das seinen Container beladen auf einen Brückenplatz gebracht hat und noch nicht "
         "übergeben hat. Jedes solche Fahrzeug, und bei der Fensterregel jedes, das vor der Brücke auf der Spur auf einen Platz "
         "wartet, durfte dorthin: Seine Nummer lag unter h + s, und h ist seitdem nur gestiegen. Bei L = s sind ohnehin nur die "
         "Nummern h bis h + s − 1 unterwegs. **Alle diese Nummern liegen also in {h, …, h + s − 1}.** Das sind s Zahlen: s Wartende "
         "auf den Plätzen **und** ein weiterer auf der Spur sind unmöglich, und neben dem Fahrzeug mit Container h gibt es höchstens "
         "s − 1 Wartende. Ausgangspunkt ist der Startzustand: Dort steht noch niemand an einer Brücke."),
        ("Bild 2 – Es ist noch jemand auf der Spur",
         "Weil N < Z ist, gibt es eine freie Zelle. Nimm ein Fahrzeug F, dessen nächste Zelle in Fahrtrichtung frei ist. F kann nur "
         "dann nichts tun, wenn es in der Zelle seiner Station auf einen Platz wartet; dann sind alle s Plätze belegt, und die freie "
         "Zelle ist die Ausfahrzelle dieser Station. Will einer der Belegenden ausfahren, kann er das jetzt. Wird an einem Block noch "
         "bedient, kann die Bedienung beginnen oder enden. An der Brücke hieße „keiner will ausfahren“: s Fahrzeuge warten auf den "
         "Plätzen auf die Übergabe und F auf der Spur auf einen Platz. Genau das schließt der Zählschritt aus. In jedem Fall gibt es "
         "also einen möglichen Schritt."),
        ("Bild 3 – Die Spur ist leer",
         "Sind Container offen, ist für mindestens eine Brücke einer unterwegs (bei L = s: Wären alle geparkt, wäre ein Auftrag "
         "zulässig und das Wecken ein Schritt). Wegen der Ladefolge ist dann auch Container h dieser Brücke vergeben. Sein Fahrzeug "
         "ist nicht auf der Spur. Will es ausfahren (vom Block, vom Brückenplatz, an dem es den Auftrag bekam, oder aus dem Parken), "
         "ist die Ausfahrzelle frei; steht es an einem Block, kann der Kran arbeiten. Sonst wartet es auf einem Platz seiner Brücke "
         "auf die Übergabe, und die Brücke bereitet vor oder übergibt. Bei der Bereitstellfläche kann es auch auf der Fläche stehen: "
         "Dann warten nach dem Zählschritt höchstens s − 1 Fahrzeuge auf den Plätzen; ein Platz ist frei oder wird durch Ausfahren "
         "frei, und es kann nachrücken."),
    ]


def fenster_unnoetig_text():
    """Der Hinweis, dass das Fenster für die Zusage bei den Regeln ohne Warten gar nicht gebraucht wird."""
    return ("Bei der Fensterregel ohne Warten auf der Spur (und bei der Reservierung an den Brücken) braucht diese Aussage "
            "**das Fenster gar nicht**: Wer auf der Spur nie auf einen Platz wartet, kann bei freier nächster Zelle immer weiterfahren oder "
            "entscheiden. Genau deshalb ist sie so schwach. Für die Bereitstellfläche gilt dieser Hinweis nicht.")


def einordnung():
    """Der Einordnungsabsatz zur Literatur."""
    teile = ["**Einordnung:** Mehrere Ideen dahinter sind bekannt. Bubble Flow Control (im Adaptive Bubble Router, Puente u. a., 2001) "
             "hält in Paketnetzen durch eine Zulassungsregel stets einen Puffer im Ring frei; nach Versaci (2013) geht der Ansatz auf "
             "Roscoe (1987) zurück.",
             "Dass zu früh Eingetroffene den Pufferplatz blockieren können, den der Nächste braucht, beschreibt RFC 626 (1974) für "
             "Rechnernetze. Die obige Aussage in dieser Zusammensetzung fand eine begrenzte Literatursuche (November 2026) nicht; mehrere einschlägige "
             "Arbeiten lagen nicht im Volltext vor. Neuheit beanspruchen wir nicht.",
             "Zugesagt ist unter den genannten Annahmen nur, dass vom Startzustand dieser Demo aus kein Zustand mit offenen Containern "
             "ohne möglichen Schritt erreichbar ist, nicht, dass jeder Lauf endet."]
    return " ".join(teile)


def literatur():
    """Quellen zum Einordnungsabsatz mit Lesestufe."""
    return "\n".join([
        "* Puente u. a., „The Adaptive Bubble Router“, 2001 (Fassung der Universität Kantabrien, Kopie im Internet Archive: "
        "<https://web.archive.org/web/20240419152410/https://www.ce.unican.es/pdf/BUBBLE-JPDC-2001.pdf>). Lesestufe: **Teile** (Einleitung, Abschnitt 2, Anfang von Abschnitt 3).",
        "* Kleinrock, Opderbeck, RFC 626, 1974 (<https://www.rfc-editor.org/rfc/rfc626.txt>). Lesestufe: **Volltext**. Der RFC behandelt "
        "vor allem eine mögliche Verklemmung durch die Reihenfolgebedingung.",
        "* Versaci, „OutFlank Routing: Increasing Throughput in Toroidal Interconnection Networks“, 2013 (<https://arxiv.org/abs/1310.7453>). "
        "Lesestufe: **Teile** (Stellen zur Blasenregel). Roscoe, 1987, ist nur nach Versaci zitiert.",
    ])
