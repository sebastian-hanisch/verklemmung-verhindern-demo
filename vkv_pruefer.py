"""Regelprüfer: Hat sich der Lauf an die Regel gehalten, die er angeblich benutzt?

Zwei Prüfungen, beide ohne `vkv_regeln.py`:

1. `pruefe_regel` liest nur das Protokoll. Er rechnet die Zahl der Übergaben je Brücke, die belegten und die noch gesperrten Plätze, die
   Fahrzeuge auf den Flächen und die auf der Spur Wartenden selbst nach und prüft jede Entscheidung gegen die Beschreibung der Regel.
   Der Spurprüfer `ring_pruefer.py` (unveränderte Kopie) kennt die Sperrzeit eines geräumten Platzes und die Regeln nicht.
2. `SatzBeobachter` prüft nach **jedem Ereignis** am Zustand des Laufs, was die Zusage voraussetzt: an einer Brücke höchstens s
   zugelassene Fahrzeuge mit Nummern in [h, h+s-1], kein Geparkter mit zulässigem Auftrag (Auftragsgrenze), kein freier Platz neben einem
   Fahrzeug auf der Fläche, das nachrücken dürfte, und kein nicht behandelter Fall beim Erkennen und Auflösen.

Ein grüner Prüfer sagt nur, dass diese Punkte nicht verletzt sind."""

TICKS_JE_S = 300
FENSTER_BEI_ANKUNFT = ("fenster", "nie_warten", "flaeche")          # Regeln, bei denen nur Fensternummern einen Brückenplatz nehmen


def pruefe_regel(protokoll, regel, *, q, b, s, n, tau_s=0, grenze=None):
    """Liste der Verletzungen (leer, wenn keine). `grenze`: Auftragsgrenze L, bei „zulassung“ ohne Angabe s."""
    if grenze is None:
        grenze = s if regel == "zulassung" else 0
    fehler = []
    h = [0] * q
    stationen = q + b
    platz = [{} for _ in range(stationen)]           # Station -> {Fahrzeug: wartet es auf die Übergabe?}
    gesperrt = [[] for _ in range(stationen)]        # Station -> Zeitpunkte, bis zu denen ein Platz gesperrt ist
    flaeche = [set() for _ in range(stationen)]
    spurwartet = [set() for _ in range(stationen)]
    auftrag = {}                                     # Fahrzeug -> (Brücke, Container)
    unterwegs = [0] * q
    laeuft = {}                                      # Brücke -> Fahrzeug in der Übergabe
    platz_von = {}

    def melde(t, text):
        fehler.append(f"t={t}: {text}")

    def im_fenster(k, x):
        return k < h[x] + s

    def belegt(st):
        return len(platz[st]) + len(gesperrt[st])

    def verlasse_platz(nr):
        st = platz_von.pop(nr, None)
        if st is not None:
            platz[st].pop(nr, None)

    def buche(t, nr, entscheidung):
        if entscheidung is None:
            return
        if entscheidung[0] == "auftrag":
            _, x, k, _ = entscheidung
            auftrag[nr] = (x, k)
            unterwegs[x] += 1
            if grenze and unterwegs[x] > grenze:
                melde(t, f"Auftragsgrenze verletzt: {unterwegs[x]} Container von Brücke {x} unterwegs")
        else:
            auftrag.pop(nr, None)

    def container_auf_flaeche(x):
        return {auftrag[nr][1]: nr for nr in flaeche[x]}

    def nimm_platz(t, nr, st, art):
        if belegt(st) >= s:
            melde(t, f"Station {st}: Platz genommen, obwohl {len(platz[st])} belegt und {len(gesperrt[st])} gesperrt sind")
        if st < q:
            x, k = auftrag[nr]
            if x != st:
                melde(t, f"Fahrzeug {nr} an der falschen Brücke")
            if regel in FENSTER_BEI_ANKUNFT and not im_fenster(k, st):
                melde(t, f"Fenster verletzt: Container {k} nimmt einen Platz bei h = {h[st]}")
            if regel == "reservierung":
                da = {auftrag[v][1] for v, wartet in platz[st].items() if wartet}
                if st in laeuft:
                    da.add(h[st])
                fehlend = sum(1 for j in range(h[st], k) if j not in da)
                if s - belegt(st) - 1 < fehlend:
                    melde(t, f"Reservierung verletzt: Container {k}, {belegt(st)} belegt, {fehlend} frühere fehlen")
            if art == "von_flaeche":
                nummern = container_auf_flaeche(st)
                passend = [j for j in nummern if im_fenster(j, st)]
                if regel == "flaeche" and (not passend or k != min(passend)):
                    melde(t, f"Nachrücken: Container {k} statt {min(passend, default=None)}")
                if regel == "aufloesen" and k != h[st] and (not passend or k != min(passend) or spurwartet[st]):
                    melde(t, f"Rückkehr: Container {k}, obwohl ein anderer Vorrang hat (h = {h[st]}, Spur wartet: {bool(spurwartet[st])})")
                if regel not in ("flaeche", "aufloesen"):
                    melde(t, f"Regel {regel} holt ein Fahrzeug von einer Fläche")
            if art == "platz" and regel == "aufloesen" and h[st] in container_auf_flaeche(st):
                melde(t, "Rückkehr: Das Fahrzeug auf der Spur bekommt den Platz vor dem fälligen auf der Notfläche")
        platz[st][nr] = st < q
        platz_von[nr] = st
        flaeche[st].discard(nr)
        spurwartet[st].discard(nr)

    for eintrag in protokoll:
        t, art, daten = eintrag[0], eintrag[1], eintrag[2:]
        if art in ("auftrag", "aufwecken"):
            nr, entscheidung = daten
            if entscheidung[0] == "parkt":
                if regel != "zulassung" and not grenze:
                    melde(t, f"Regel {regel} parkt ein Fahrzeug")
                verlasse_platz(nr)
            elif entscheidung[0] == "weg":
                verlasse_platz(nr)
            buche(t, nr, entscheidung)
        elif art == "ausfahrt":
            verlasse_platz(daten[0])
        elif art in ("ankunft_platz", "platz", "von_flaeche"):
            nimm_platz(t, daten[0], daten[1], art)
        elif art == "ankunft_will":
            nr, st = daten
            if regel == "nie_warten" or regel == "vorbei":
                melde(t, f"Regel {regel} wartet auf der Spur (Station {st})")
            if st < q:
                if regel in ("flaeche", "reservierung"):
                    melde(t, f"Regel {regel} wartet an einer Brücke auf der Spur")
                if regel == "fenster" and not im_fenster(auftrag[nr][1], st):
                    melde(t, "Fenster verletzt: Ein zu früher Container wartet auf der Spur")
            if belegt(st) < s:
                melde(t, f"Fahrzeug {nr} wartet an Station {st}, obwohl ein Platz frei ist")
            spurwartet[st].add(nr)
        elif art == "ankunft_vorbei":
            nr, st = daten
            frei = belegt(st) < s
            if regel in ("warten", "zulassung", "flaeche", "aufloesen"):
                melde(t, f"Regel {regel} fährt an Station {st} vorbei")
            elif st < q:
                k = auftrag[nr][1]
                if regel == "fenster" and im_fenster(k, st):
                    melde(t, f"Fensterregel fährt mit Container {k} im Fenster vorbei")
                if regel == "nie_warten" and im_fenster(k, st) and frei:
                    melde(t, f"nie warten: Container {k} fährt trotz Fenster und freiem Platz vorbei")
                if regel == "vorbei" and frei:
                    melde(t, "vorbei: Vorbeifahrt trotz freiem Platz")
                if regel == "reservierung" and belegt(st) < s:
                    da = {auftrag[v][1] for v, wartet in platz[st].items() if wartet}
                    if st in laeuft:
                        da.add(h[st])
                    if s - belegt(st) - 1 >= sum(1 for j in range(h[st], k) if j not in da):
                        melde(t, f"Reservierung weist Container {k} ab, obwohl die Bedingung erfüllt ist")
            else:
                if regel in ("fenster", "reservierung"):
                    melde(t, f"Regel {regel} fährt an einem Block vorbei")
                elif frei:
                    melde(t, "Vorbeifahrt an einem Block trotz freiem Platz")
        elif art == "flaeche":
            nr, st = daten
            if regel != "flaeche":
                melde(t, f"Regel {regel} benutzt die Bereitstellfläche")
            elif st >= q:
                melde(t, "Bereitstellfläche an einem Block")
            elif im_fenster(auftrag[nr][1], st) and belegt(st) < s:
                melde(t, f"Fahrzeug {nr} geht trotz Fenster und freiem Platz auf die Fläche")
            flaeche[st].add(nr)
        elif art == "geraeumt":
            nr, st = daten
            if regel != "aufloesen":
                melde(t, f"Regel {regel} räumt einen Platz")
            wartend = {auftrag[v][1] for v, wartet in platz[st].items() if wartet}
            if st in laeuft or len(wartend) < s or h[st] in wartend or auftrag[nr][1] != max(wartend, default=None):
                melde(t, f"Räumen ohne Anlass oder falsches Fahrzeug (Brücke {st}, wartend {sorted(wartend)}, h = {h[st]})")
            verlasse_platz(nr)
            flaeche[st].add(nr)
            gesperrt[st].append(t + tau_s * TICKS_JE_S)
        elif art == "platz_nutzbar":
            st = daten[0]
            if t not in gesperrt[st]:
                melde(t, f"Platz an Brücke {st} zur falschen Zeit nutzbar (gesperrt bis {sorted(gesperrt[st])})")
            else:
                gesperrt[st].remove(t)
        elif art == "uebergabe_start":
            nr, x, k = daten
            if k != h[x]:
                melde(t, f"Ladefolge verletzt: Brücke {x} nimmt Container {k} bei h = {h[x]}")
            laeuft[x] = nr
            platz[x][nr] = False
        elif art == "uebergabe_ende":
            nr, x, k, entscheidung = daten
            laeuft.pop(x, None)
            h[x] += 1
            unterwegs[x] -= 1
            auftrag.pop(nr, None)
            if entscheidung[0] in ("parkt", "weg"):
                verlasse_platz(nr)
            buche(t, nr, entscheidung)
    return fehler


class SatzBeobachter:
    """Nach jedem Ereignis am Zustand des Laufs. `verletzungen` sammelt Meldungen, `pruefungen` zählt die geprüften Ereignisse."""

    def __init__(self, regel, grenze=None):
        self.regel = regel
        self.grenze = grenze
        self.verletzungen = []
        self.pruefungen = 0
        self.volle_spur = 0

    def nach_ereignis(self, sim):
        self.pruefungen += 1
        s, q = sim.k.s, sim.k.q
        grenze = self.grenze if self.grenze is not None else (s if self.regel == "zulassung" else 0)
        belegte = sum(z is not None for z in sim.zellen)
        if belegte >= sim.geo.zellen:
            self.volle_spur += 1
        for x in range(q):
            br = sim.bruecken[x]
            h = br.uebergeben
            wartende = list(br.wartende.values()) + [sim.fahrzeuge[nr].container for nr in sim.platzschlange[x]]
            if br.in_uebergabe is not None:
                wartende.append(h)
            if self.regel in ("fenster", "nie_warten", "flaeche", "reservierung"):
                if len(wartende) > s or any(not h <= k < h + s for k in wartende):
                    self._melde(sim, f"Brücke {x}: zugelassene Nummern {sorted(wartende)} bei h = {h}, s = {s}")
            if grenze:
                if br.unterwegs > grenze:
                    self._melde(sim, f"Brücke {x}: {br.unterwegs} Container unterwegs bei L = {grenze}")
            if self.regel == "flaeche":
                nummern = [sim.fahrzeuge[nr].container for nr in sim.flaeche[x]]
                if len(sim.halter[x]) < s and any(k < h + s for k in nummern):
                    self._melde(sim, f"Brücke {x}: freier Platz, obwohl ein Fahrzeug der Fläche nachrücken darf")
            if self.regel == "aufloesen":
                if br.in_uebergabe is None and len(br.wartende) >= s and h not in br.wartende.values():
                    self._melde(sim, f"Brücke {x}: blockiert und nicht aufgelöst")
                nummern = [sim.fahrzeuge[nr].container for nr in sim.flaeche[x]]
                if len(sim.halter[x]) < s and any(k < h + s for k in nummern):
                    self._melde(sim, f"Brücke {x}: freier Platz, obwohl ein Fahrzeug der Notfläche zurück darf")
        if grenze and sim.geparkt and sim.zulaessige_bruecken():
            self._melde(sim, "ein Geparkter hat einen zulässigen Auftrag und wurde nicht geweckt")

    def _melde(self, sim, text):
        if len(self.verletzungen) < 20:
            self.verletzungen.append(f"t={sim.t}: {text}")
