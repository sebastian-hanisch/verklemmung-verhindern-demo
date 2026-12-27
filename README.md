# Verklemmung II – ausschließen, erkennen, auflösen – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-verklemmung-verhindern-demo.streamlit.app/)**

Eine Demo der Linie „Ereignisdiskrete Simulation“ in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und
Machine Learning“. Sie setzt bei „Verklemmung I – warum das System stehen bleibt“ an: Dort entsteht der Stillstand, hier geht es darum,
was sich dagegen zusagen lässt. Vehikel ist derselbe Umschlaghof mit Einbahnring: 3 Containerbrücken, 4 Stapelblöcke mit Blockkränen, N Fahrzeuge,
je Station s Warteplätze neben der Spur, 100 Container je Brücke; hier nur Laden mit fester Ladefolge. Alle Anlagenwerte sind Annahmen,
an keinem Betrieb gemessen.

## Warum dieses Problem

**Lässt sich der Stillstand ausschließen, und was kostet das?** Die Demo gibt eine eng gefasste Zusage mit Voraussetzungen, zeigt vier
Gegenbeispiele Schritt für Schritt (zwei zu Voraussetzungen, zwei zu Bestandteilen der Regeln), stellt neben die Zusage eine Regel, die sie
erfüllt und trotzdem das Ende verfehlt, misst die Preise der Schutzregeln samt der Fläche, die sie brauchen, und zeigt Erkennen und Auflösen als anderen Weg.

## Die Zusage

**Zusage** für Fensterregel, Fensterregel ohne Warten auf der Spur, Auftragsgrenze L = s und Bereitstellfläche, unter den
Voraussetzungen V1 bis V8:

> **Es gibt keinen Zustand mit offenen Containern ohne möglichen Schritt.**

**Gemeint sind die Zustände, die vom Startzustand dieser Demo aus erreichbar sind**, im zeitlosen Modell: In jedem Zustand darf jeder
gerade mögliche Schritt als nächster geschehen. Die Reservierung lässt an Brücken nur Nummern im Fenster ein; für sie lässt sich die
Aussage übertragen (Zusatz). Für „Erkennen und Auflösen“ gilt die Zusage nicht.

**Direkt daneben: Vorbeifahren ohne Fenster.** An keiner Station wird auf der Spur gewartet, und es gibt kein Fenster. Im Mini-Ring
(4 Zellen, 2 Fahrzeuge) gibt es unter dieser Regel **keinen** erreichbaren Zustand ohne möglichen Schritt; von 58 der 197 Zustände
führt aber kein Weg mehr zum Ende, der erste ist nach 2 Schritten erreicht. Im Zeitlauf (34 Zellen, 2 Warteplätze je Station, je 100
Läufe mit N = 6, 9, 12, 15, 18, 21, 24) kam sie ab N = 9 in keinem gemessenen Lauf zu Ende; alle 600 nicht beendeten Läufe sind
ausweglose Kreisfahrten (bei N = 6 sind es 18 von 100). **Der Satz „es gibt keinen Zustand ohne möglichen Schritt“ gilt auch für diese
Regel.** Aus der Zusage folgt deshalb **nicht** „kann nicht stehen bleiben“: Ein Lauf kann endlos weiterfahren, ohne je wieder eine
Übergabe zu schaffen. Bei der Fensterregel ohne Warten auf der Spur (und bei der Reservierung an den Brücken) braucht die Zusage das Fenster gar nicht – genau deshalb ist sie so schwach; für die Bereitstellfläche gilt dieser Hinweis nicht.

**Startzustand (gehört zur Zusage):** Noch ist nichts übergeben, alle Warteplätze sind leer. Die Fahrzeuge werden der Nummer nach versorgt: Fahrzeug i steht neben der Spur an Block i modulo Blockzahl, ohne Platz und ohne Zelle (an einem Block können das mehr als s Fahrzeuge sein), und bekommt den nächsten Container einer Brücke in Ladefolge. Wer keinen bekommt, parkt (L = s) oder scheidet aus.

**Für beliebige Startzustände ist die Aussage falsch.** Beispiel mit 3 Zellen und 1 Warteplatz: Steht am Anfang das Fahrzeug mit Container 2 schon am Brückenplatz und das mit Container 1 noch auf der Spur, so wartet bei der Fensterregel, bei L = s und bei der Bereitstellfläche nach wenigen Schritten jeder auf den anderen: Kein Schritt ist mehr möglich. Aus dem Startzustand oben entsteht diese Lage unter der Fensterregel und der Bereitstellfläche nicht, weil Container 2 dort erst an den Platz darf, wenn er im Fenster ist, und bei L = s nicht, weil er erst nach Übergabe von Container 1 vergeben wird.

**Voraussetzungen:**

* **V1** Ein Einbahnring, jede Station an einer eigenen Zelle; eine Zelle wird nur frei betreten.
* **V2** Mindestens ein Fahrzeug und weniger Fahrzeuge als Spurzellen: 1 ≤ N < Z.
* **V3** Je Brücke werden die Container in Ladefolge vergeben; ein Fahrzeug je Container, ein Container je Fahrzeug. Nach einer Übergabe bekommt das Fahrzeug seinen nächsten Auftrag im selben Schritt.
* **V4** Die Warteplätze liegen neben der Spur, jeder ist einzeln verlassbar, die Brücke kann jeden bedienen. Sie übernimmt nur den Container h, und nur von einem Fahrzeug, das ihn beladen auf einen ihrer Plätze gebracht hat.
* **V5** Ohne Auftrag verlässt ein Fahrzeug sofort das System (bei L = s: es parkt) und gibt seinen Platz frei.
* **V6** Jeder Blockkran darf jedes bei ihm wartende Fahrzeug beginnen, jeder Container ist verfügbar; die Brücken sind voneinander unabhängig.
* **V7** Jede Fahrt, Bedienung, Vorbereitung und Übergabe endet; nichts fällt aus.
* **V8** Flächen neben der Spur sind unbegrenzt und jederzeit verlassbar. Auf die Spur geht es von einem Platz, vom Startplatz neben der Spur oder aus dem Parken in die freie Zelle, die in Fahrtrichtung auf die Station folgt (die Ausfahrzelle); von der Bereitstell- oder Notfläche geht es zuerst auf einen freien Platz. Bei L = s wird geweckt, sobald ein Auftrag zulässig ist.

In dem hier gerechneten Modell wählt nach einer Übergabe das übergebende Fahrzeug zuerst. Bei L = s bekommt deshalb ein geparktes Fahrzeug nie wieder einen Auftrag; geweckt wird es nur, um das System zu verlassen.

**Nicht ausgesagt ist:** dass ein Lauf mit festen Dauern und fester Vorrangregel endet; dass er nicht in einer ausweglosen Kreisfahrt
hängen bleibt; irgendetwas über andere Startzustände; irgendetwas über den Durchsatz; Netze mit Kreuzungen oder mehreren Spuren;
andere Vergabefolgen; Ausfälle von Fahrzeugen, Kränen oder Brücken.

Die zugrunde liegende Begründung ist KI-gestützt erstellt, zusätzlich von einem zweiten KI-Helfer derselben Modellfamilie gegengelesen und nicht fachlich begutachtet; die Ergänzungen aus dem Gegenlesen, die die gezeigte Zusage betreffen, sind eingearbeitet, und die Aussage ist in kleinen Fällen maschinell geprüft. Der Zusatz zur Reservierung war nicht Teil des Gegenlesens.

**Die Begründung in drei Bildern** steht in der App: (1) *Zählschritt:* Jedes Fahrzeug, das an einer Brücke auf die Übergabe wartet
(beladen auf einem Platz, noch nicht übergeben), und bei der Fensterregel jedes, das davor auf der Spur auf einen Platz wartet, hat eine
Nummer in {h, …, h + s − 1} (Container ab 0 gezählt); also nie s Wartende auf den Plätzen und ein weiterer auf der Spur. (2) *Noch jemand auf der Spur:* Wegen
N < Z hat ein Fahrzeug eine freie nächste Zelle; entweder es kann handeln, oder es wartet an seiner vollen Station, und dann kann ein
Fertiger ausfahren, ein Blockkran arbeiten oder die Brücke übergeben (der Zählschritt schließt aus, dass an der Brücke keiner davon
geht). (3) *Spur leer:* Ein Container h ist vergeben; sein Fahrzeug kann ausfahren, wird am Block bedient oder steht an seiner Brücke
(oder auf deren Fläche, dann ist ein Platz frei oder wird frei).

**Die vollständige Suche** hat gezählt (11 ausgewählte kleine Ringlagen mit weniger Fahrzeugen als Zellen: 4 bis 7 Zellen, 1 bis 2 Brücken und Blöcke, 1 bis
3 Plätze, 2 bis 4 Container je Brücke, 1 bis 5 Fahrzeuge; ab dem Startzustand der Demo; Fälle mit mehr als 120 000 Zuständen sind
abgebrochen und zählen nicht):

| Lesart der Entscheidung | Regel | vollständig durchsucht | abgebrochen | mit Zustand ohne Schritt | mit Zuständen ohne Weg zum Ende |
|---|---|---|---|---|---|
| eigener, aufschiebbarer Schritt | Fensterregel | 298 | 107 | 0 | 0 |
| eigener, aufschiebbarer Schritt | nie warten | 298 | 107 | 0 | 0 |
| eigener, aufschiebbarer Schritt | L = s | 344 | 61 | 0 | 0 |
| eigener, aufschiebbarer Schritt | Bereitstellfläche | 305 | 100 | 0 | 0 |
| eigener, aufschiebbarer Schritt | Reservierung | 297 | 108 | 0 | 0 |
| eigener, aufschiebbarer Schritt | Erkennen und Auflösen | 300 | 105 | 0 | 0 |
| eigener, aufschiebbarer Schritt | Gegenkontrolle: auf der Spur warten | 306 | 99 | 94 | 94 |
| eigener, aufschiebbarer Schritt | Gegenkontrolle: Vorbeifahren ohne Fenster | 298 | 107 | 0 | 86 |
| eigener, aufschiebbarer Schritt | Gegenkontrolle: L = s + 1 | 313 | 92 | 101 | 101 |
| eigener, aufschiebbarer Schritt | Gegenkontrolle: Fensterregel, beliebige Vergabefolge | 259 | 146 | 101 | 172 |
| steht beim Einfahren fest | Fensterregel | 312 | 93 | 0 | 0 |
| steht beim Einfahren fest | nie warten | 312 | 93 | 0 | 0 |
| steht beim Einfahren fest | L = s | 354 | 51 | 0 | 0 |
| steht beim Einfahren fest | Bereitstellfläche | 323 | 82 | 0 | 0 |
| steht beim Einfahren fest | Reservierung | 312 | 93 | 0 | 0 |
| steht beim Einfahren fest | Erkennen und Auflösen | 316 | 89 | 0 | 0 |
| steht beim Einfahren fest | Gegenkontrolle: Vorbeifahren ohne Fenster | 314 | 91 | 0 | 94 |

Das sind Zählungen in genau diesen Ringen, keine Sätze über größere.

## Modell

Der Annahmentext steht wortgleich in der App (Ausklapper „⚠️ Annahmen, Grenzen und bekannte Probleme“).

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

## Die Regeln

| Regel | In Worten | Fläche neben der Spur | Zusage |
|---|---|---|---|
| Auf der Spur warten (Bezug) | volle Station: auf der Spur warten | nein | nein |
| Fensterregel | an die Brücke nur die nächsten s Container der Ladefolge (ab 0 gezählt: Nummer unter h + s; h = dort übergeben), sonst eine Runde; wer darf, wartet notfalls auf der Spur | nein | ja |
| Fenster, nie auf der Spur warten | wie die Fensterregel, an keiner Station wird auf der Spur gewartet | nein | ja |
| Auftragsgrenze L = s | ein Auftrag nur, wenn weniger als s Container der Brücke unterwegs sind; die übrigen parken | Parkfläche | ja |
| Bereitstellfläche | wer an der Brücke nicht darf oder keinen Platz findet, wartet neben der Spur; kleinste Nummer rückt zuerst nach | Fläche je Brücke | ja |
| Reservierung | Einfahrt nur, wenn danach für jeden früheren fehlenden Container ein Platz bleibt | nein | Zusatz |
| Erkennen und Auflösen | wie Warten; blockieren s Wartende den nächsten Container, geht die höchste Nummer auf eine Notfläche, ihr Platz ist erst nach τ = 0, 60 oder 180 s nutzbar | Notfläche | nein |

## Methodik

- **Zeitlauf:** `ring_kern.py`, byte-gleich aus „Verklemmung I“ (Prüfwert in `tests/test_kopien.py`). Die Regeln wirken nur über seine
  Schnittstelle `Regel` (`vkv_regeln.py`, je Entscheidung eine Funktion). `vkv_ring.py` zählt nur die Flächenbelegung und protokolliert,
  wann ein geräumter Platz nutzbar wird. Vier Ausgänge: läuft durch, Stillstand, ausweglose Kreisfahrt, Abbruch ohne Befund. Abbrüche
  werden für sich gezählt, nie als Erfolg oder Stillstand.
- **Geprüft wird der Hauptlauf:** Spurprüfer `ring_pruefer.py` (byte-gleich übernommen; er kennt die Sperrzeit eines geräumten
  Platzes und die Regeln nicht), ein Regelprüfer, der die Beschreibung der Regeln auf dem Protokoll nachrechnet, und Invarianten nach
  jedem Ereignis (`vkv_pruefer.py`). Eine Verletzung zeigt die App als Fehler. Die Vergleichstabellen (alle Regeln, 20 Zufalls-Seeds) rechnen
  ohne Prüfer.
- **Zeitloses Modell** (`vkv_zustand.py`, ohne Code aus den Regeln und dem Zeitlauf): jeder mögliche Schritt darf als nächster
  geschehen. Damit werden die Gegenbeispiele gesucht und die vollständige Suche gerechnet; die Tests vollziehen darin ausgewählte Zeitläufe
  Schritt für Schritt nach (`vkv_uebersetzung.py`). Wann an der Station entschieden wird, ist in zwei Lesarten gerechnet: als eigener,
  aufschiebbarer Schritt und schon beim Einfahren in die Stationszelle.
- **Preise:** Verlust an Durchsatz gegen denselben Ring ohne Kapazitätsgrenze mit denselben Aufträgen; je Zelle 100 Zufalls-Seeds
  (1000 bis 1099, vor der ersten Messung festgelegt), 20-m-Zellen (34 Zellen). Vorgerechnet: 284 Zellen mit zusammen 28 400 Läufen, dazu 3 200 Vergleichsläufe ohne Kapazitätsgrenze.

## Befunde (gemessen, keine Behauptungen)

Alle Zeitläufe auf 20-m-Zellen mit den Zufalls-Seeds 1000 bis 1099, wo nichts anderes steht.

| Frage | Befund |
|---|---|
| Kommen die Läufe unter den Schutzregeln zu Ende? | Im Preisraster (s = 1 bis 4, N = 6 bis 24 in Dreierschritten, N < Z = 34) kamen unter Fensterregel, „nie warten“, L = s, Bereitstellfläche, Reservierung und Auflösen (τ = 0, 60, 180 s) alle 2 800 Läufe je Fassung zu Ende; „auf der Spur warten“: 2 151 von 2 800 im Stillstand. |
| Und mit allen Flotten bis 24 (34 Zellen) bzw. 17 (18 Zellen)? | Fensterregel, „nie warten“, L = s, Bereitstellfläche und Reservierung, s = 1 bis 4, N = 1 bis 24 auf 34 Zellen und N = 1 bis 17 auf 18 Zellen (40 m), je 100 Zufalls-Seeds: 82 000 von 82 000 Läufen zu Ende; 0 Stillstände, 0 Kreisfahrten, 0 Abbrüche ohne Befund. Das ist eine Messung, keine Zusage: Die Zusage sagt nicht, dass ein Lauf endet. |
| Vorbeifahren ohne Fenster | 2 227 von 2 800 Läufen ohne Ende, alle als ausweglose Kreisfahrt, kein Stillstand, kein Abbruch. |
| N ≥ Z im Zeitlauf (40 m: Z = 18, Fensterregel, 2 Plätze) | Stillstände bei N = 17 / 18 / 21 / 24: 0 / 0 / 97 / 100 von 100, alle mit 18 von 18 Zellen belegt. N ≥ Z heißt nicht, dass ein Lauf stehen bleibt. |
| Preise bei 2 Plätzen (mittlerer Verlust) | N = 6 / 12 / 18 / 24: Fensterregel 0,5 / 2,9 / 7,2 / 12,1 %; „nie warten“ 0,7 / 4,6 / 5,6 / 4,9 %; L = s 0,5 / 24,0 / 29,6 / 31,5 % (Parkfläche bis 4 / 10 / 16 / 22 Fahrzeuge); Bereitstellfläche 0,5 / 2,7 / 4,5 / 4,5 % (Fläche bis 3 / 6 / 10 / 15); Auflösen mit τ = 60 s 0,5 / 3,5 / 6,9 / 6,3 % (Notfläche bis 1 / 5 / 10 / 15). Fläche: größte Zahl gleichzeitig, alle Stationen zusammen. Die Parkfläche bei L = s ist eine Spitze gegen Ende, wenn nur noch eine Brücke Container zu vergeben hat (dann N − s geparkt); solange alle drei vergeben, parken höchstens N − 3s, bei N ≤ 3s keine (N = 12, s = 2: 6 statt 10). |
| Preise bei 1 Platz | N = 6 / 12 / 24: Fensterregel 5,4 / 23,2 / 35,8 %; „nie warten“ 17,2 / 22,6 / 19,2 %; L = s 41,5 / 55,4 / 59,8 % (Parkfläche bis 5 / 11 / 23); Bereitstellfläche 5,4 / 10,9 / 13,6 % (Fläche bis 3 / 8 / 19); Auflösen mit τ = 60 s 6,3 / 14,0 / 16,2 % (Notfläche bis 3 / 7 / 19). |
| L = s gegen die Fensterregel (2 Plätze) | Bei N = 12, 18 und 24 hat die Fensterregel in jedem der 100 Auftragssätze mehr Durchsatz. |
| Einzelne Läufe | Ein einzelner Lauf kann gegen den Ring ohne Grenze schneller sein: im Raster bis 6,4 %. Preise sind Mittel; die App zeigt die Spanne. |
| Erkennen und Auflösen gegen die Fensterregel (mittlerer Verlust, τ = 60 s) | **Nicht allgemein besser.** s = 1: kleiner ab N = 9 (um 1,8 bis 19,6 Punkte), bei N = 6 um 1,0 größer. s = 2: kleiner nur bei N = 18, 21, 24 (um 0,4 / 2,9 / 5,8 Punkte), bei N = 12 und 15 um 0,6 und 1,1 größer. s = 3 und 4: in keiner Flotte um mehr als 0,1 Punkte kleiner, bei N = 24 größer. Mit τ = 180 s bei 2 Plätzen nur bei N = 24 kleiner (um 0,1), bei 3 Plätzen nirgends. |
| Gepaart je Auftragssatz (2 Plätze) | Auflösen (τ = 60 s) hat mehr Durchsatz als die Fensterregel bei N = 12 / 18 / 24 in 41 / 58 / 97 von 100 Auftragssätzen. |
| Eingriffe (τ = 60 s) | je 100 Container im Mittel: s = 1 von 4,0 (N = 6) bis 22,5 (N = 24); s = 2, N = 24: 9,0. |
| Zusatzrunden je Container (2 Plätze, N = 24) | Fensterregel 1,92, „nie warten“ 3,98, Bereitstellfläche und Auflösen 0. |
| Gibt es eine beste Regel? | **Keine Rangliste:** Die Abstände zwischen den Fassungen sind teils groß, aber Fensterregel und Reservierung liegen fast gleichauf und können deshalb nicht allein vorn liegen. Über alle 28 Zellen (s = 1 bis 4) liegt unter Fensterregel, „nie warten“, L = s, Bereitstellfläche, Reservierung und Auflösen (τ = 60 s) um mindestens 2 Punkte beim mittleren Verlust vor allen anderen nur die Bereitstellfläche, in 5 Zellen (alle mit 1 Platz). Ihre Fläche kostet in diesem Modell nichts. |
| Bringt die Reservierung etwas? | Gegen die Fensterregel höchstens 0,21 Punkte Unterschied im mittleren Verlust (28 Zellen); in 16 Zellen sind alle 100 Läufe auf den Tick gleich. Sie weicht nur ab, wenn ein fertiges Fahrzeug noch nicht ausfahren konnte. |
| Kleine Flotte (N = 6, 2 Plätze) | Fensterregel, L = s, Bereitstellfläche und Auflösen (τ = 60 s) haben in 100 von 100 Auftragssätzen denselben Durchsatz; alle Fertigzeiten sind aber nur in 12 Auftragssätzen bei allen vieren gleich (abweichend vor allem L = s, vereinzelt auch Auflösen und Bereitstellfläche). |
| Gegenbeispiele (Mini-Ring, 4 Zellen, 3 Container je Brücke; kürzeste Wege) | Fenster weggelassen (auf der Spur warten, 1 Platz, 2 Fahrzeuge): ohne Schritt nach 9 Schritten. L = s + 1: ebenso nach 9. Ladefolge weggelassen (2 Plätze, 1 Fahrzeug): nach 5 Schritten. N = Z (2 Brücken, 1 Block, 1 Platz, 4 Fahrzeuge): nach 18 Schritten. Auf demselben 4-Zellen-Ring mit nur einer Brücke (1 oder 2 Blöcke, 1 Platz, 4 Fahrzeuge, Fensterregel) fand die vollständige Suche weder einen Zustand ohne Schritt noch einen ohne Weg zum Ende: N = Z erzwingt also keinen solchen Zustand. |

Für die Voraussetzungen V1 und V4 bis V8 gibt es hier **kein** Gegenbeispiel; sie stehen als Voraussetzungen da, nicht als „nötig“.
Für den Startzustand steht das Beispiel oben.

## Presets

Gezeigt wird bei jedem Preset der Zufalls-Seed 35. Er stand vor der ersten Messung fest und erfüllt alle sechs Kriterien; auch die
Kriterien standen vor den Messungen dieser Demo fest.

| Preset | Einstellung | Kriterium (gezeigter Lauf) | erfüllt von 100 Zufalls-Seeds (1000 bis 1099) |
|---|---|---|---|
| Fensterregel: dieser Lauf endet | Fensterregel, N = 12, s = 2 | alle 300 Übergaben; derselbe Seed mit „warten“ endet im Stillstand | 100 |
| L = s: hoher Preis | Auftragsgrenze, N = 12 | Durchsatz mindestens 15 % unter der Fensterregel beim selben Seed | 100 |
| Große Flotte: räumen statt abweisen | Auflösen, τ = 60 s, N = 24 | mehr Durchsatz als die Fensterregel beim selben Seed, Eingriffe über 0 | 97 |
| Ein Warteplatz: die Fläche zählt | Bereitstellfläche, N = 12, s = 1 | mindestens 5 % mehr Durchsatz als die Fensterregel, Fläche über 0 | 98 |
| Kleine Flotte: gleich | Fensterregel, N = 6, s = 2 | Fensterregel, L = s, Bereitstellfläche und Auflösen mit denselben Fertigzeiten | 12 (denselben Durchsatz haben alle vier in 100) |
| Der Ring ist zu kurz | Fensterregel, 40 m, N = 24 | Stillstand, 18 von 18 Zellen belegt; die App meldet „N < Z verletzt“ | 100 |

## Ehrliche Grenzen

- Die Zusage ist **schwach**: Sie schließt nur den Zustand ohne möglichen Schritt aus und gilt auch für eine Regel, die in den Läufen
  in ausweglose Kreisfahrten gerät. Sie sagt nicht, dass ein Lauf endet.
- Die Begründung ist nicht fachlich begutachtet. Die maschinelle Prüfung deckt kleine Ringe.
- Flächen sind ohne Wege, Größe und Rangierzeit modelliert. Das begünstigt Bereitstellfläche, Erkennen und Auflösen und die
  Auftragsgrenze. Ob eine solche Fläche an einer Anlage möglich ist, ist hier nicht geprüft.
- Ein voller Ring rückt nicht gleichzeitig weiter; eine einzige Fahrspur ohne Kreuzungen.
- Der Nachweis der ausweglosen Kreisfahrt aus „Verklemmung I“ kann bei Regeln mit Fenster nicht anschlagen und gilt beim Auflösen
  nicht; eine endlose Fahrt käme dort als „Abbruch ohne Befund“ heraus. In den Läufen dieses Rasters gab es keinen.
- Bei L = s bekommt in diesem Modell ein geparktes Fahrzeug nie wieder einen Auftrag; höchstens 3 · s Fahrzeuge arbeiten
  gleichzeitig.
- Die Häufigkeiten und Preise gelten für dieses Raster und diese angenommenen Zeiten.

## Verifikation

- **Einheiten:** jede Regel an von Hand gerechneten Fällen und als ganzer Lauf auf Mini-Instanzen, Zeiten auf den Tick
  (`tests/test_mini_regeln.py`).
- **Zweite Umsetzung** (`tests/referenz/ring_blind7.py`): allein nach einer Beschreibung des Modells geschrieben, ohne den Kern und die
  Regeln dieser Demo (ebenfalls KI-erstellt). Über 306 Zellen (alle Rasterfassungen ohne das Gegenbeispiel,
  9 Fassungen auf 34 Zellen: s = 1 bis 4 und N = 6 bis 24 auf 20 m, die 4 Zellen des kurzen Rings, 10 m mit 2 Plätzen und 40 m mit 1 Platz,
  beide mit N = 24; je 100 Seeds, 30 600 Läufe) waren Ende ja/nein, Übergaben, alle
  Fertigzeiten, Zusatzrunden, Eingriffe und größte Flächenbelegung in **jedem** Lauf gleich. Dieser große Vergleich ist eine
  Messung dieser README; im Repository prüft `tests/test_referenz_blind.py` eine Auswahl samt Gegenkontrolle.
- **Zweig-Tests** (`tests/test_zweige.py`): Jede Regel weicht auf einer Instanz ab; die Zweige der Regeln laufen nachweislich
  (Zähler); absichtlich falsch gebaute Regeln fallen auf, darunter „Erkennen und Auflösen“ als heimliche Fensterregel (0 Eingriffe;
  der Spurprüfer bleibt dabei grün, Regelprüfer und Übersetzung schlagen an). **Zwei beschriebene Wege wirken in diesem Modell nie:**
  die Räumung bei der Prüfung nach einer Übergabe (geräumt wird immer schon bei einer Ankunft) und ein neuer Auftrag für ein bei L = s
  geparktes Fahrzeug. Beides ist getestet und folgt aus der Reihenfolge der Schritte.
- **Orakel** (`tests/test_oracle_verklemmung_verhindern.py`): vollständige Suche über ein Teilraster samt Gegenkontrollen, die Funde
  liefern müssen; Käfigzählung gegen eine Vorwärtssuche je Zustand; kürzeste Gegenbeispiele gegen schichtweises Ausbreiten;
  Zählschritt in jedem erreichbaren Zustand; Zeitlauf gegen zeitloses Modell; Fläche, Eingriffe, Runden aus dem Protokoll neu gezählt.
- **Startzustand** (`tests/test_startzustand.py`): Die Startzustände der Demo erfüllen die Bedingungen der Begründung; bei
  beliebigem Start gibt es das Gegenbeispiel.
- **Nicht unabhängig:** Regeln, zeitloses Modell, Prüfer und Orakel stammen aus derselben Quelle; die zweite Umsetzung teilt die
  Beschreibung und damit mögliche Fehler der Beschreibung. Die vorgerechneten Dateien werden in den Tests nicht vollständig neu
  gerechnet (Stichproben).

### Zahlen und ihre Prüfung

| Zahl | Test oder Datei |
|---|---|
| Preise, Flächen, Eingriffe, Zusatzrunden, Zählungen im Raster | `precomputed_sweep.json`, `tests/test_claims.py`, Stichproben in `tests/test_precomputed.py` |
| Presets, Häufigkeiten über 100 Seeds | `tests/test_app.py`, `tests/test_claims.py` |
| Zählungen der vollständigen Suche | `precomputed_suche.json`, `tests/test_claims.py` |
| Läufe mit jedem N | `precomputed_h7.json`, `tests/test_claims.py` |
| Gegenbeispiele und Mini-Ring | `tests/test_claims.py`, `tests/test_oracle_verklemmung_verhindern.py` |
| Rastervergleich mit der zweiten Umsetzung (30 600 Läufe) | Messung dieser README; im Test eine Auswahl |

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `generate_precomputed.py`, `precomputed_sweep.json` | Preisraster, kurzer Ring, Preset-Häufigkeiten |
| `generate_suche.py`, `precomputed_suche.json` | vollständige Suche über kleine Ringe |
| `generate_h7.py`, `precomputed_h7.json` | Ausgänge für jede Flotte |
| `modul_frisch.py` | lädt geänderte Hilfsmodule neu |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit; dazu pytest |
| `ring_kern.py`, `ring_pruefer.py`, `ring_zustand.py` | Kopien aus „Verklemmung I“: Zeitlauf, Spurprüfer, zeitloses Grundmodell |
| `vkl_regeln.py` | Kopie: Warten, Weiterfahren, Auftragsgrenze |
| `vkv_regeln.py` | die Schutzregeln, je Entscheidung eine Funktion |
| `vkv_ring.py` | zählt Flächenbelegung, protokolliert nutzbar gewordene Plätze |
| `vkv_zustand.py` | zeitloses Modell aller Regeln mit vollständiger Suche |
| `vkv_uebersetzung.py` | Zeitlauf Schritt für Schritt im zeitlosen Modell |
| `vkv_pruefer.py` | Regelprüfer und Invarianten |
| `vkv_gegenbeispiele.py` | Gegenbeispiele und Beispielzustände der Begründung |
| `vkv_satz.py` | Wortlaut der Zusage und ihrer Begründung, Einordnung |
| `vkv_evaluation.py` | Kennzahlen, Preset-Kriterien, Verdikte |
| `vkv_constants.py` | Regler, Messraster, Presets, Annahmentext |
| `vkv_presets.py` | Permalink, Presets, ausgeblendeter Regler |
| `vkv_layout.py` | fester Kopf |
| `vkv_visualization.py` | Plotly-Abbildungen |
| `vkv_pdf_export.py` | PDF-Bericht zum gezeigten Lauf |
| `vkv_zufall.py`, `vkv_rng.py` | Aufträge (ein Strom je Zweck und Brücke), SplitMix64 |
| `tests/` | Tests und die zweite Umsetzung unter `tests/referenz/` |

## Bewusst nicht umgesetzt

Löschen, Netze mit Kreuzungen oder mehreren Spuren, andere Vergabefolgen, Durchsatzgarantien, Ausfälle, Wege und Platzbedarf der
Flächen. Wartegraph und Kern erklärt „Verklemmung I“.

## Einordnung und Literatur

**Einordnung:** Mehrere Ideen dahinter sind bekannt. Bubble Flow Control (im Adaptive Bubble Router, Puente u. a., 2001) hält in Paketnetzen durch eine Zulassungsregel stets einen Puffer im Ring frei; nach Versaci (2013) geht der Ansatz auf Roscoe (1987) zurück. Dass zu früh Eingetroffene den Pufferplatz blockieren können, den der Nächste braucht, beschreibt RFC 626 (1974) für Rechnernetze. Die obige Aussage in dieser Zusammensetzung fand eine begrenzte Literatursuche (November 2026) nicht; mehrere einschlägige Arbeiten lagen nicht im Volltext vor. Neuheit beanspruchen wir nicht. Zugesagt ist unter den genannten Annahmen nur, dass vom Startzustand dieser Demo aus kein Zustand mit offenen Containern ohne möglichen Schritt erreichbar ist, nicht, dass jeder Lauf endet.

* Puente u. a., „The Adaptive Bubble Router“, 2001 (Fassung der Universität Kantabrien, Kopie im Internet Archive: <https://web.archive.org/web/20240419152410/https://www.ce.unican.es/pdf/BUBBLE-JPDC-2001.pdf>). Lesestufe: **Teile** (Einleitung, Abschnitt 2, Anfang von Abschnitt 3).
* Kleinrock, Opderbeck, RFC 626, 1974 (<https://www.rfc-editor.org/rfc/rfc626.txt>). Lesestufe: **Volltext**. Der RFC behandelt vor allem eine mögliche Verklemmung durch die Reihenfolgebedingung.
* Versaci, „OutFlank Routing: Increasing Throughput in Toroidal Interconnection Networks“, 2013 (<https://arxiv.org/abs/1310.7453>). Lesestufe: **Teile** (Stellen zur Blasenregel). Roscoe, 1987, ist nur nach Versaci zitiert.

## Lokal ausführen

Gerechnet und getestet mit Python 3.14; die CI prüft mit Python 3.12.

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Die vorgerechneten Dateien neu erzeugen: `python generate_precomputed.py --prozesse 3`, `python generate_suche.py --prozesse 3`,
`python generate_h7.py --prozesse 3`.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

390 Tests. Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Ereignisdiskrete Simulation: Uhr, Stau, Prüfung](https://sebastianhanisch.net/konzepte-ereignissimulation.html).
