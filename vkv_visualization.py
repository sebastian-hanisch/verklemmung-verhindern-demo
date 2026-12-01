"""Plotly-Abbildungen: der Ring mit Flächen und gesperrten Plätzen, der Mini-Ring der Gegenbeispiele, die Preisdiagramme.

Der Zustand des Rings zu einem Zeitpunkt wird aus dem Protokoll des Laufs wiederhergestellt, ohne neu zu rechnen. Alle Achsen sind
gesperrt, die Legende steht über dem Diagramm."""

import math

import plotly.graph_objects as go

import ring_zustand as RZ
import vkv_constants as C
import vkv_zustand as Z

# ---------------------------------------------------------------------- Zustand zu einem Zeitpunkt


def zustand_bei(protokoll, ticks, n, q, b):
    """Fahrzeuge, Übergaben und gesperrte Plätze zum Zeitpunkt `ticks` (alle Einträge bis einschließlich dieses Zeitpunkts).

    Fahrzeug: ort = ("zelle", c) | ("platz", station) | ("daneben", station) | ("flaeche", station) | ("parkt", station) |
    ("weg", None); auftrag = (Brücke, Container) oder None; geraeumt = auf der Notfläche."""
    fz = [{"ort": ("daneben", q + i % b), "auftrag": None, "status": "ohne Auftrag", "station": q + i % b, "ziel": None,
           "geraeumt": False} for i in range(n)]
    uebergeben = [0] * q
    gesperrt = [0] * (q + b)

    def entscheidung_anwenden(v, e):
        if e is None:
            return
        if e[0] == "auftrag":
            _, bruecke, k, blk = e
            v["auftrag"], v["ziel"], v["status"] = (bruecke, k), q + blk, "neuer Auftrag"
        elif e[0] == "parkt":
            v["auftrag"], v["ort"], v["status"] = None, ("parkt", v["station"]), "parkt ohne zulässigen Auftrag"
        elif e[0] == "weg":
            v["auftrag"], v["ort"], v["status"] = None, ("weg", None), "ausgeschieden"

    for eintrag in protokoll:
        t, art, daten = eintrag[0], eintrag[1], eintrag[2:]
        if t > ticks:
            break
        if art in ("bereit", "kran_frei", "bruecke_zu"):
            continue
        if art == "platz_nutzbar":
            gesperrt[daten[0]] -= 1
            continue
        nr = daten[0]
        v = fz[nr]
        if art in ("auftrag", "aufwecken"):
            if art == "aufwecken":
                v["ort"] = ("daneben", v["station"])
            entscheidung_anwenden(v, daten[1])
        elif art in ("fahrt", "ausfahrt"):
            v["ort"], v["status"] = ("zelle", daten[1]), "fährt"
        elif art in ("ankunft_platz", "platz", "von_flaeche"):
            v["ort"], v["station"], v["status"], v["geraeumt"] = ("platz", daten[1]), daten[1], "auf einem Warteplatz", False
        elif art == "flaeche":
            v["ort"], v["station"], v["status"] = ("flaeche", daten[1]), daten[1], "wartet auf der Bereitstellfläche"
        elif art == "geraeumt":
            gesperrt[daten[1]] += 1
            v["ort"], v["station"], v["geraeumt"] = ("flaeche", daten[1]), daten[1], True
            v["status"] = "geräumt, wartet auf der Notfläche"
        elif art == "ankunft_will":
            v["status"] = "wartet auf der Spur auf einen Platz"
        elif art == "ankunft_vorbei":
            v["status"] = "fährt eine Runde weiter"
        elif art == "uebergabe_start":
            v["status"], v["auftrag"] = "Übergabe an der Brücke läuft", (daten[1], daten[2])
        elif art == "uebergabe_ende":
            uebergeben[daten[1]] += 1
            entscheidung_anwenden(v, daten[3])
        elif art == "kran_start":
            v["status"] = "wird vom Blockkran bedient"
        elif art == "kran":
            v["ziel"], v["status"] = v["auftrag"][0], "beladen"
    return fz, uebergeben, gesperrt


def eingriffe_bis(protokoll, ticks):
    return [x for x in protokoll if x[1] == "geraeumt" and x[0] <= ticks]


# ---------------------------------------------------------------------- Ring


def stationsname(station, q):
    return f"B{station + 1}" if station < q else f"Block {station - q + 1}"


def containername(auftrag):
    if auftrag is None:
        return "kein Auftrag"
    q, k = auftrag
    return f"Container B{q + 1}-{k + 1}"


def winkel(zelle, zellen):
    """Zelle 0 oben, Fahrtrichtung im Uhrzeigersinn."""
    return math.pi / 2 - 2 * math.pi * zelle / zellen


def punkt(radius, a):
    return radius * math.cos(a), radius * math.sin(a)


def platz_lage(stationszelle, zellen, i):
    """Warteplatz i einer Station: außen neben der Stationszelle, übereinander."""
    return punkt(1.17 + 0.14 * i, winkel(stationszelle, zellen))


def _legende(fig, hoehe, oben=80):
    fig.update_layout(height=hoehe, margin=dict(l=5, r=5, t=oben, b=5),
                      legend=dict(orientation="h", yref="container", y=1.0, yanchor="top", x=0))


def build_ring(geo, q, b, s, fz, uebergeben, gesperrt, titel=""):
    """Der Ring: Spurzellen, Warteplätze (gesperrte mit Kreuz), Fahrzeuge in der Farbe der Brücke ihres Auftrags; Fahrzeuge auf
    Flächen als Raute innen, geräumte violett umrandet."""
    zellen = geo.zellen
    fig = go.Figure()
    kreis = [punkt(1.0, 2 * math.pi * i / 200) for i in range(201)]
    fig.add_trace(go.Scatter(x=[p[0] for p in kreis], y=[p[1] for p in kreis], mode="lines",
                             line=dict(color="rgba(128,128,128,0.25)", width=1), hoverinfo="skip", showlegend=False))
    pts = [punkt(1.0, winkel(c, zellen)) for c in range(zellen)]
    fig.add_trace(go.Scatter(x=[p[0] for p in pts], y=[p[1] for p in pts], mode="markers",
                             marker=dict(symbol="square-open", size=9 if zellen > 40 else 13, color=C.COLOR_ZELLE),
                             hovertext=[f"Spurzelle {c}" for c in range(zellen)], hoverinfo="text", showlegend=False))
    plaetze = [platz_lage(geo.station_zelle[st], zellen, i) for st in range(q + b) for i in range(min(s, 4))]
    fig.add_trace(go.Scatter(x=[p[0] for p in plaetze], y=[p[1] for p in plaetze], mode="markers",
                             marker=dict(symbol="circle-open", size=19, color=C.COLOR_PLATZ), hoverinfo="skip", name="Warteplatz"))
    belegt = {st: 0 for st in range(q + b)}
    daneben = {st: 0 for st in range(q + b)}
    for st in range(q + b):
        a = winkel(geo.station_zelle[st], zellen)
        x, y = punkt(1.22 + 0.14 * min(s, 4) + 0.06, a)
        text = f"<b>{stationsname(st, q)}</b>"
        farbe = None
        if st < q:
            farbe = C.COLOR_BRUECKE[st % 3]
            text += f"<br>{uebergeben[st]} übergeben"
        hoehe = 7 * text.count("<br>") + 6
        fig.add_annotation(x=x, y=y, text=text, showarrow=False, font=dict(size=11, color=farbe) if farbe else dict(size=11),
                           xshift=round(28 * math.cos(a)), yshift=round(hoehe * math.sin(a)))
    gruppen = {}
    for nr, v in enumerate(fz):
        art, wo = v["ort"]
        if art == "weg":
            continue
        if art == "zelle":
            x, y = punkt(1.0, winkel(wo, zellen))
        elif art == "platz":
            x, y = platz_lage(geo.station_zelle[wo], zellen, belegt[wo])
            belegt[wo] += 1
        else:
            i = daneben[wo]
            daneben[wo] += 1
            a = winkel(geo.station_zelle[wo], zellen) + 0.11 * ((i % 3) - 1)
            x, y = punkt(0.83 - 0.13 * (i // 3), a)
        if art == "flaeche":
            klasse = "geräumt (Notfläche)" if v["geraeumt"] else "auf der Fläche"
        elif art == "parkt":
            klasse = "geparkt"
        elif v["auftrag"] is None:
            klasse = "ohne Auftrag"
        else:
            klasse = f"Auftrag B{v['auftrag'][0] + 1}"
        farbe = C.COLOR_OHNE if v["auftrag"] is None else C.COLOR_BRUECKE[v["auftrag"][0] % 3]
        text = f"Fahrzeug F{nr + 1}<br>{containername(v['auftrag'])}<br>{v['status']}"
        if v["auftrag"] and v["ziel"] is not None:
            text += f"<br>Ziel: {stationsname(v['ziel'], q)}"
        gruppen.setdefault(klasse, []).append((x, y, str(nr + 1), text, farbe, art == "flaeche", v["geraeumt"]))
    for klasse, werte in sorted(gruppen.items()):
        fig.add_trace(go.Scatter(
            x=[w[0] for w in werte], y=[w[1] for w in werte], mode="markers+text", text=[w[2] for w in werte],
            textfont=dict(color="white", size=10), textposition="middle center",
            marker=dict(size=[22 if w[5] else 18 for w in werte], symbol=["diamond" if w[5] else "circle" for w in werte],
                        color=[w[4] for w in werte],
                        line=dict(width=[3.5 if w[6] else 1 for w in werte],
                                  color=[C.COLOR_EINGRIFF if w[6] else "white" for w in werte])),
            hovertext=[w[3] for w in werte], hoverinfo="text", name=klasse))
    kreuze = [platz_lage(geo.station_zelle[st], zellen, min(belegt[st] + i, 3)) for st in range(q + b) for i in range(gesperrt[st])]
    if kreuze:
        fig.add_trace(go.Scatter(x=[p[0] for p in kreuze], y=[p[1] for p in kreuze], mode="markers",
                                 marker=dict(symbol="x", size=13, color=C.COLOR_EINGRIFF), hoverinfo="skip", name="gesperrter Platz"))
    if titel:
        fig.add_annotation(x=0, y=0.08, text=titel, showarrow=False, font=dict(size=13))
    rand = 1.65 + 0.14 * min(s, 4)
    fig.add_trace(go.Scatter(x=[-rand, rand], y=[-rand, rand], mode="markers", marker=dict(opacity=0), hoverinfo="skip",
                             showlegend=False))
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True, scaleanchor="x")
    _legende(fig, 600, 90)
    return fig


# ---------------------------------------------------------------------- Mini-Ring


def build_mini(fall, zustand, ende_moeglich):
    """Ein Mini-Ring des zeitlosen Modells: Zellen auf einem Kreis, Warteplätze außen, Fahrzeuge neben der Spur innen."""
    zellen = fall.zellen
    fig = go.Figure()
    kreis = [punkt(1.0, 2 * math.pi * i / 120) for i in range(121)]
    fig.add_trace(go.Scatter(x=[p[0] for p in kreis], y=[p[1] for p in kreis], mode="lines",
                             line=dict(color="rgba(128,128,128,0.35)"), hoverinfo="skip", showlegend=False))
    pts = [punkt(1.0, winkel(c, zellen)) for c in range(zellen)]
    fig.add_trace(go.Scatter(x=[p[0] for p in pts], y=[p[1] for p in pts], mode="markers",
                             marker=dict(symbol="square-open", size=34, color=C.COLOR_PLATZ),
                             hovertext=[f"Zelle {c}" for c in range(zellen)], hoverinfo="text", showlegend=False))

    def station_zelle(st):
        return fall.zelle(st)

    def aussen(st, i):
        return punkt(1.5 + 0.42 * i, winkel(station_zelle(st), zellen))

    plaetze = [aussen(st, i) for st in range(fall.q + fall.b) for i in range(fall.plaetze)]
    fig.add_trace(go.Scatter(x=[p[0] for p in plaetze], y=[p[1] for p in plaetze], mode="markers",
                             marker=dict(symbol="circle-open", size=34, color=C.COLOR_PLATZ), hovertext="Warteplatz", hoverinfo="text",
                             showlegend=False))
    for st in range(fall.q + fall.b):
        a = winkel(station_zelle(st), zellen)
        x, y = punkt(1.5 + 0.42 * fall.plaetze + 0.08, a)
        name = f"Brücke {st + 1}" if st < fall.q else f"Block {st - fall.q + 1}"
        if fall.q == 1 and st == 0:
            name = "Brücke"
        if fall.b == 1 and st >= fall.q:
            name = "Block"
        if st < fall.q:
            name += f"<br>{zustand[1][st]} übergeben"
        fig.add_annotation(x=x, y=y, text=f"<b>{name}</b>", showarrow=False, font=dict(size=11),
                           xshift=round(10 * math.cos(a)), yshift=round(14 * math.sin(a)))
    belegt = {st: 0 for st in range(fall.q + fall.b)}
    innen = {st: 0 for st in range(fall.q + fall.b)}
    punkte, sperren = [], []
    for v in zustand[0]:
        lage, ort, _, bruecke, k = v[:5]
        if lage == RZ.WEG:
            continue
        if lage == Z.SPERRE:
            sperren.append(ort)
            continue
        if lage == RZ.SPUR:
            x, y = punkt(1.0, winkel(ort, zellen))
            wo = "auf der Spur"
        elif lage == RZ.PLATZ:
            x, y = aussen(ort, belegt[ort])
            belegt[ort] += 1
            wo = "auf einem Warteplatz"
        else:
            i = innen[ort]
            innen[ort] += 1
            a = winkel(station_zelle(ort), zellen) + 0.3 * ((i % 3) - 1)
            x, y = punkt(0.58 - 0.2 * (i // 3), a)
            wo = {Z.FLAECHE: "auf der Fläche", RZ.PARKT: "geparkt"}.get(lage, "neben der Spur")
        text = f"C{k + 1}" if k >= 0 else "–"
        hover = f"Fahrzeug mit Container {k + 1}, {wo}" if k >= 0 else f"Fahrzeug ohne Auftrag, {wo}"
        farbe = C.COLOR_BRUECKE[bruecke % 3] if bruecke >= 0 else C.COLOR_OHNE
        punkte.append((x, y, text, hover, farbe, "diamond" if lage == Z.FLAECHE else "circle"))
    if punkte:
        fig.add_trace(go.Scatter(x=[p[0] for p in punkte], y=[p[1] for p in punkte], mode="markers+text", text=[p[2] for p in punkte],
                                 textfont=dict(color="white", size=12), textposition="middle center",
                                 marker=dict(size=30, color=[p[4] for p in punkte], symbol=[p[5] for p in punkte]),
                                 hovertext=[p[3] for p in punkte], hoverinfo="text", showlegend=False))
    for st in sperren:
        x, y = aussen(st, belegt[st])
        belegt[st] += 1
        fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers", marker=dict(symbol="x", size=22, color=C.COLOR_EINGRIFF),
                                 hovertext="gesperrter Platz", hoverinfo="text", showlegend=False))
    if ende_moeglich is not None:        # Die Bilder zur Begründung zeigen nur den Zustand; ein „?“ in der Mitte erklärt dort nichts.
        wort = "ja" if ende_moeglich else "nein"
        farbe = C.COLOR_FERTIG if ende_moeglich else C.COLOR_STILLSTAND
        fig.add_annotation(x=0, y=0, showarrow=False, font=dict(size=13, color=farbe), text=f"<b>Ende noch<br>möglich: {wort}</b>")
    rand = 2.0 + 0.42 * fall.plaetze
    fig.add_trace(go.Scatter(x=[-rand, rand], y=[-rand, rand], mode="markers", marker=dict(opacity=0), hoverinfo="skip",
                             showlegend=False))
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True, scaleanchor="x")
    fig.update_layout(height=460, margin=dict(l=5, r=5, t=10, b=5))
    return fig


# ---------------------------------------------------------------------- Diagramme der Experimente


def _achsen(fig, y_titel):
    fig.update_xaxes(title_text="Fahrzeuge N", type="category", fixedrange=True)
    fig.update_yaxes(title_text=y_titel, fixedrange=True)
    _legende(fig, 430, 110)
    fig.update_layout(margin=dict(l=10, r=10, t=110, b=10))
    return fig


def build_linien(reihen, flotten, y_titel):
    """Linien über die Flotte: [(Fassung, Werte oder None)]."""
    fig = go.Figure()
    for variante, werte in reihen:
        strich = "dot" if variante in ("aufloesen0", "aufloesen180") else "solid"
        fig.add_trace(go.Scatter(x=[str(n) for n in flotten], y=werte, mode="lines+markers", name=C.VARIANTE_NAMEN[variante],
                                 line=dict(color=C.FARBEN_VARIANTEN[variante], dash=strich), connectgaps=False))
    fig = _achsen(fig, y_titel)
    fig.update_yaxes(rangemode="tozero")
    return fig
