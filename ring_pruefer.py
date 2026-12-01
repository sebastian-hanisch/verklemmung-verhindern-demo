"""Spurprüfer: liest nur das Protokoll eines Laufs und prüft die Annahmen des Modells.

Geometrie, Fahrzeiten und Kranzeiten rechnet er selbst nach, ohne die Funktionen des Kerns. Geprüft wird:
in einer Zelle ist höchstens ein Fahrzeug; Zellen werden der Reihe nach und frühestens nach der Zellenzeit verlassen; je Station
höchstens s belegte Warteplätze; Ladefolge (mit Spielraum); Übergabe nur von einem Warteplatz der Brücke, 20 s lang, nicht
überlappend und erst, wenn die Brücke wieder bereit ist; je Blockkran eine Bedienung zur Zeit mit den richtigen Dauern.

Grenze: Ein grüner Prüfer sagt nur, dass keine dieser Annahmen verletzt ist. Ob eine gewählte Regel wirklich wirkt, sieht er nicht.
"""


def _stationszellen(q, b, zellenlaenge):
    stationen, pos = [], 0
    for nummer in range(q + b):
        stationen.append(pos)
        if nummer < q:
            meter = 60 if nummer < q - 1 else 150
        else:
            meter = 80 if nummer < q + b - 1 else 150
        pos += max(1, round(meter / zellenlaenge))
    return stationen, pos


def pruefe(protokoll, *, q, b, je_bruecke, s, zellenlaenge, betrieb, gruppe, n, auftraege, spur_begrenzt=True):
    """Liste der Verletzungen (leer, wenn keine). `auftraege` hat die Felder schiff, allein, stellplatz, block."""
    stationen, zellen = _stationszellen(q, b, zellenlaenge)
    zellenzeit = zellenlaenge * 50                      # Ticks: (m / 6 m/s) * 300 Ticks/s
    fehler = []
    in_zelle, zelle_von, seit = {}, {}, {}
    plaetze = [set() for _ in range(q + b)]
    platz_von = {}
    ort = {v: q + v % b for v in range(n)}
    uebergaben = [[] for _ in range(q)]
    laeuft = {}                                          # Brücke -> (Fahrzeug, k, Beginn)
    bereit_ab = [0 if betrieb == "laden" else auftraege.schiff[i][0] for i in range(q)]
    ist_bereit = [False] * q
    kran_frei_ab = [0] * b
    kranstand = [0] * b
    kran_fertig = {}                                     # Fahrzeug -> Zeitpunkt, an dem es den Block verlassen darf
    auftrag = {}                                         # Fahrzeug -> (Brücke, k)
    zeit_zuletzt = 0

    def melde(t, text):
        fehler.append(f"t={t}: {text}")

    def verlasse_zelle(nr):
        c = zelle_von.pop(nr, None)
        if c is not None and spur_begrenzt:
            in_zelle.pop(c, None)
        return c

    def gib_platz_frei(nr):
        st = platz_von.pop(nr, None)
        if st is not None:
            plaetze[st].discard(nr)

    def setze_auftrag(t, nr, entscheidung):
        if entscheidung is None:
            return
        auftrag.pop(nr, None)
        if entscheidung[0] == "auftrag":
            auftrag[nr] = (entscheidung[1], entscheidung[2])
        elif entscheidung[0] in ("parkt", "weg"):
            gib_platz_frei(nr)
        elif entscheidung[0] == "block":
            pass
        else:
            melde(t, f"unbekannte Entscheidung {entscheidung}")

    for eintrag in protokoll:
        t, art, daten = eintrag[0], eintrag[1], eintrag[2:]
        if t < zeit_zuletzt:
            melde(t, "Zeit läuft rückwärts")
        zeit_zuletzt = t
        if art in ("fahrt", "ausfahrt"):
            nr, c = daten
            if art == "fahrt":
                if nr not in zelle_von:
                    melde(t, f"Fahrzeug {nr} fährt, ohne in einer Zelle zu sein")
                else:
                    if (zelle_von[nr] + 1) % zellen != c:
                        melde(t, f"Fahrzeug {nr} springt von Zelle {zelle_von[nr]} nach {c}")
                    if t - seit[nr] < zellenzeit:
                        melde(t, f"Fahrzeug {nr} verlässt die Zelle zu früh")
                verlasse_zelle(nr)
            else:
                if nr in zelle_von:
                    melde(t, f"Fahrzeug {nr} fährt aus und ist schon auf der Spur")
                if (stationen[ort[nr]] + 1) % zellen != c:
                    melde(t, f"Fahrzeug {nr} fährt nicht hinter seiner Station ein")
                if nr in kran_fertig and t < kran_fertig[nr]:
                    melde(t, f"Fahrzeug {nr} verlässt den Block vor Ende der Bedienung")
                gib_platz_frei(nr)
            if spur_begrenzt:
                if c in in_zelle:
                    melde(t, f"Zelle {c} doppelt belegt (Fahrzeuge {in_zelle[c]} und {nr})")
                in_zelle[c] = nr
            zelle_von[nr], seit[nr] = c, t
        elif art in ("ankunft_platz", "platz", "von_flaeche"):
            nr, st = daten
            if art != "von_flaeche":
                if zelle_von.get(nr) != stationen[st]:
                    melde(t, f"Fahrzeug {nr} nimmt an Station {st} einen Platz, ohne in ihrer Zelle zu sein")
                elif t - seit[nr] < zellenzeit:
                    melde(t, f"Fahrzeug {nr} ist vor Ende der Zellenzeit am Platz")
            verlasse_zelle(nr)
            plaetze[st].add(nr)
            platz_von[nr], ort[nr] = st, st
            if len(plaetze[st]) > s:
                melde(t, f"mehr als {s} Plätze an Station {st} belegt")
        elif art == "flaeche":
            nr, st = daten
            verlasse_zelle(nr)
            ort[nr] = st
        elif art == "geraeumt":
            gib_platz_frei(daten[0])
        elif art == "bereit":
            i = daten[0]
            if t < bereit_ab[i]:
                melde(t, f"Brücke {i} zu früh bereit")
            ist_bereit[i] = True
        elif art == "uebergabe_start":
            nr, i, k = daten
            if i in laeuft:
                melde(t, f"Brücke {i} übergibt doppelt")
            if not ist_bereit[i]:
                melde(t, f"Brücke {i} übergibt, ohne bereit zu sein")
            if platz_von.get(nr) != i:
                melde(t, f"Übergabe an Brücke {i} ohne Warteplatz dort (Fahrzeug {nr})")
            if k in uebergaben[i]:
                melde(t, f"Container {i}-{k} zweimal übergeben")
            if betrieb == "laden":
                if k // gruppe != len(uebergaben[i]) // gruppe:
                    melde(t, f"Ladefolge verletzt: Brücke {i} nimmt Container {k} nach {len(uebergaben[i])} Übergaben")
                if auftrag.get(nr) != (i, k):
                    melde(t, f"Fahrzeug {nr} hat nicht den Container {i}-{k}")
            elif k != len(uebergaben[i]):
                melde(t, f"Brücke {i} übergibt Container {k} außer der Reihe")
            laeuft[i] = (nr, k, t)
        elif art == "uebergabe_ende":
            nr, i, k, entscheidung = daten
            start = laeuft.pop(i, None)
            if start is None or start[0] != nr or start[1] != k:
                melde(t, f"Übergabeende ohne passenden Beginn an Brücke {i}")
            elif t - start[2] != 6000:
                melde(t, f"Übergabe an Brücke {i} dauert nicht 20 s")
            uebergaben[i].append(k)
            ist_bereit[i] = False
            if betrieb == "laden":
                bereit_ab[i] = t + auftraege.schiff[i][k]
                setze_auftrag(t, nr, entscheidung)
            else:
                if len(uebergaben[i]) < je_bruecke:
                    bereit_ab[i] = t + auftraege.schiff[i][len(uebergaben[i])]
                auftrag[nr] = (i, k)
                if entscheidung != ("block", auftraege.block[i][k]):
                    melde(t, f"Container {i}-{k} fährt nicht zu seinem Planblock")
        elif art == "kran_start":
            nr, blk, gibt_frei, frei = daten
            if t < kran_frei_ab[blk]:
                melde(t, f"Blockkran {blk} doppelt belegt")
            if ort[nr] != q + blk or nr in zelle_von:
                melde(t, f"Blockkran {blk} bedient ein Fahrzeug, das nicht dort steht")
            i, k = auftrag.get(nr, (None, None))
            if i is None:
                melde(t, f"Blockkran {blk} bedient ein Fahrzeug ohne Auftrag")
                continue
            if auftraege.block[i][k] != blk:
                melde(t, f"Container {i}-{k} am falschen Block {blk}")
            fahrt = 480 * abs(auftraege.stellplatz[i][k] - kranstand[blk])
            kranstand[blk] = auftraege.stellplatz[i][k]
            if betrieb == "laden":
                soll = (fahrt + auftraege.allein[i][k] + 9000,) * 2
            else:
                soll = (fahrt + 9000, fahrt + 9000 + auftraege.allein[i][k])
            if (gibt_frei - t, frei - t) != soll:
                melde(t, f"Blockkran {blk}: Dauer {(gibt_frei - t, frei - t)} statt {soll}")
            kran_frei_ab[blk] = frei
            kran_fertig[nr] = gibt_frei
        elif art == "kran":
            nr, blk, entscheidung = daten
            if t != kran_fertig.get(nr):
                melde(t, f"Fahrzeug {nr} wird zur falschen Zeit frei")
            kran_fertig.pop(nr, None)
            setze_auftrag(t, nr, entscheidung)
        elif art in ("auftrag", "aufwecken"):
            nr, entscheidung = daten
            setze_auftrag(t, nr, entscheidung)

    if betrieb == "laden":
        vergeben = {}
        for eintrag in protokoll:
            if eintrag[1] in ("auftrag", "aufwecken", "uebergabe_ende"):
                entscheidung = eintrag[-1]
                if entscheidung[0] == "auftrag":
                    _, i, k, _ = entscheidung
                    if k != vergeben.get(i, 0):
                        melde(eintrag[0], f"Brücke {i} vergibt Container {k} außer der Nummernfolge")
                    vergeben[i] = k + 1
    return fehler
