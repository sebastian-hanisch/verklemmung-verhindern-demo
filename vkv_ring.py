"""Ein Lauf mit einer Schutzregel: der unveränderte Kern `ring_kern.Ring`, nur um Messung und einen Protokolleintrag ergänzt.

`SchutzRing` entscheidet nichts. Er zählt, wie viele Fahrzeuge gleichzeitig auf Flächen neben der Spur stehen (Bereitstell-, Not- und
Parkfläche), und schreibt den Zeitpunkt ins Protokoll, zu dem ein geräumter Platz wieder nutzbar wird (der Kern protokolliert ihn
nicht). Alle Regeln wirken ausschließlich über die Schnittstelle `ring_kern.Regel`."""

import ring_kern as K


class SchutzRing(K.Ring):
    def __init__(self, konfig, auftraege, regel=None, **kw):
        super().__init__(konfig, auftraege, regel, **kw)
        self.max_flaeche = 0
        self.max_flaeche_art = {"flaeche": 0, "parkt": 0}

    def auf_flaechen(self):
        """(auf Bereitstell- oder Notflächen, geparkt) im Augenblick."""
        return sum(len(f) for f in self.flaeche), len(self.geparkt)

    def _merke(self, art):
        """Unmittelbar vor einem Zugang zu einer Fläche: das Fahrzeug zählt schon mit."""
        flaeche, geparkt = self.auf_flaechen()
        self.max_flaeche = max(self.max_flaeche, flaeche + geparkt + 1)
        neu = (flaeche if art == "flaeche" else geparkt) + 1
        self.max_flaeche_art[art] = max(self.max_flaeche_art[art], neu)

    def auf_flaeche(self, v, station):
        self._merke("flaeche")
        super().auf_flaeche(v, station)

    def raeume_platz(self, v, verzoegerung):
        self._merke("flaeche")
        super().raeume_platz(v, verzoegerung)

    def parke(self, v):
        self._merke("parkt")
        super().parke(v)

    def _platz_nutzbar(self, station):
        self.log("platz_nutzbar", station)
        super()._platz_nutzbar(station)
