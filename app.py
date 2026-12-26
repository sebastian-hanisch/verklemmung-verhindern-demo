"""Verklemmung II – ausschließen, erkennen, auflösen - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Umschlaghof mit Einbahnring: Containerbrücken, Fahrzeuge, Blockkräne, knappe Warteplätze. Gezeigt wird, welche Zusage sich unter
welchen Voraussetzungen geben lässt, was passiert, wenn eine Voraussetzung fehlt, was die Schutzregeln kosten und wie Erkennen und
Auflösen als anderer Weg wirkt. Aufbau nach DEMO-PLAYBOOK.md (§2).

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import json
import math
import time
from dataclasses import replace
from pathlib import Path

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import ring_kern as K
import vkv_constants as C
import vkv_evaluation as E
import vkv_gegenbeispiele as G
import vkv_pdf_export
import vkv_satz as SATZ
import vkv_visualization as V
import vkv_zustand as Z
from generate_precomputed import schluessel
from generate_suche import baue as such_fall
from vkv_layout import dunkles_design, kopf_css
from vkv_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    merke_widget,
    randomize_seed,
    seed_widget,
    sidebar_presets,
    sync_query_params,
    wert,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Verklemmung II – Sebastian Hanisch", layout="wide")
zahl, anzahl = E.zahl, E.anzahl


@st.cache_resource(show_spinner=False)       # wird nur gelesen; cache_data würde die Datei bei jedem Zugriff neu entpacken
def _vorgerechnet(name):
    return json.loads((Path(__file__).resolve().parent / name).read_text(encoding="utf-8"))


@st.cache_resource(show_spinner=False, max_entries=12)
def _analyse(s):
    return E.analyse(s)


@st.cache_data(show_spinner=False, max_entries=24)
def _andere_regeln(s):
    """Derselbe Zufalls-Seed unter allen sieben Regeln (ohne Protokoll)."""
    tau = s.tau if s.regel == "aufloesen" else C.DEFAULT_TAU
    return {regel: E.kennzahlen(replace(s, regel=regel, tau=tau if regel == "aufloesen" else 0)) for regel in C.REGEL_NAMEN}


@st.cache_data(show_spinner=False, max_entries=12)
def _zwanzig(s):
    return E.vergleich_seeds(s)


@st.cache_resource(show_spinner=False)
def _gegenbeispiel(name):
    return G.rechne(name)


@st.cache_resource(show_spinner=False)
def _bilder():
    return G.bild_zustaende()


@st.cache_data(show_spinner=False, max_entries=32)
def _gegenprobe(variante, lage, s, je, n, lesart):
    nummer = {"l_plus_1": "gk_l_plus_1", "beliebige_folge": "gk_beliebige_folge", "vorbei": "gk_vorbei", "warten": "gk_warten"}
    return Z.pruefe_fall(such_fall(nummer.get(variante, variante), C.SUCH_LAGEN[lage], s, je, n, lesart), C.SUCH_GRENZE)


def raster(zellenlaenge, s, n):
    return _vorgerechnet("precomputed_sweep.json")["ring"][schluessel(zellenlaenge, s, n)]


def container_je_stunde(rate):
    return "–" if rate is None else f"{zahl(rate)}"


def prozent(x):
    return "–" if x is None else f"{zahl(x)} %"


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in vkv_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚧 Verklemmung II – ausschließen, erkennen, auflösen")
st.markdown(
    """
In „Verklemmung I – warum das System stehen bleibt“ bleibt ein Umschlaghof mit **Einbahnring** stehen, weil Fahrzeuge aufeinander
warten. Hier geht es darum, **was sich zusagen lässt**, unter welchen **Voraussetzungen**, was die **Schutzregeln** kosten und wie
**Erkennen und Auflösen** wirkt. Alle Anlagenwerte sind **Annahmen**.

Weiter unten: der Abschnitt **❓ Lässt es sich ausschließen?**, die **🔬 Experimente**, **🚧 Wo die Annahmen enden**, der Ausklapper
**⚠️ Annahmen, Grenzen und bekannte Probleme** und die **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/verklemmungen-verhindern-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Fahrzeuge halten knappe Warteplätze besetzt und warten aufeinander. Eine **Schutzregel** legt fest, wer wann an eine Containerbrücke darf, etwa nur die nächsten Container der Ladefolge. So lässt sich ausschließen, dass gar nichts mehr geschehen kann, solange noch Arbeit offen ist. Das gilt nur unter genannten Voraussetzungen und heißt nicht, dass die Arbeit fertig wird: Fahrzeuge können auch endlos im Kreis fahren.

Die Demo zeigt, was passiert, wenn man eine Voraussetzung oder einen Teil der Regel weglässt, was die Regeln an Durchsatz und Fläche kosten und wie es wirkt, erst einzugreifen, wenn es klemmt. Der Umschlaghof ist angenommen, an keinem Betrieb gemessen.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/verklemmungen-verhindern-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktionieren die Schutzregeln", expanded=True):
    st.markdown(
        """
Drei Containerbrücken laden in **fester Ladefolge** (Container 1, dann 2, …). Fahrzeuge holen die Container an vier Stapelblöcken und
fahren auf einem Einbahnring aus Zellen für je ein Fahrzeug. Neben der Spur hat jede Station *s* **Warteplätze**. Eine Regel
entscheidet, wer wann einen Brückenplatz nehmen darf, wer wartet und wer ausweichen muss.
"""
    )
    st.markdown(
        f"""
| Regel | In Worten | Fläche neben der Spur | braucht die Ladefolge | Zusage | Nachteil |
|---|---|---|---|---|---|
| **{C.REGEL_NAMEN['warten']}** | volle Station: auf der Spur warten | nein | nein | {SATZ.zusage_je_regel('warten')} | hinter dem Wartenden staut es sich; Stillstand möglich |
| **{C.REGEL_NAMEN['fenster']}** | an die Brücke nur die nächsten s Container der Ladefolge (ab 0 gezählt: Nummer unter h + s; h = dort übergeben), sonst eine Runde; wer darf, wartet notfalls auf der Spur | nein | ja | {SATZ.zusage_je_regel('fenster')} | Zusatzrunden |
| **{C.REGEL_NAMEN['nie_warten']}** | wie die Fensterregel, aber an keiner Station wird auf der Spur gewartet | nein | ja | {SATZ.zusage_je_regel('nie_warten')} | Zusatzrunden auch an Blöcken |
| **{C.REGEL_NAMEN['zulassung']}** | ein Auftrag nur, wenn weniger als s Container der Brücke unterwegs sind; die übrigen Fahrzeuge parken | Parkfläche | nein, nur die Vergabe in Folge | {SATZ.zusage_je_regel('zulassung')} | höchstens 3 · s Fahrzeuge arbeiten gleichzeitig |
| **{C.REGEL_NAMEN['flaeche']}** | wer an der Brücke noch nicht darf oder keinen Platz findet, wartet neben der Spur und rückt nach (kleinste Nummer zuerst) | Fläche je Brücke | ja | {SATZ.zusage_je_regel('flaeche')} | braucht Fläche |
| **{C.REGEL_NAMEN['reservierung']}** | Einfahrt nur, wenn danach für jeden früheren fehlenden Container ein Platz bleibt, sonst eine Runde | nein | ja | {SATZ.zusage_je_regel('reservierung')} | strenger als die Fensterregel |
| **{C.REGEL_NAMEN['aufloesen']}** | wie Warten; belegen s Wartende ohne den nächsten Container alle Plätze, geht das mit der höchsten Nummer auf eine Notfläche, der Platz ist erst nach der Räumzeit τ nutzbar; Rückkehr im Fenster, der fällige Container zuerst | Notfläche | zum Erkennen und für die Rückkehr | {SATZ.zusage_je_regel('aufloesen')} | Eingriffe und Notfläche |
"""
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Regel**")
    regel = st.selectbox("Regel", list(C.REGEL_NAMEN), format_func=C.REGEL_NAMEN.get, key="regel_select")
    if regel == "aufloesen":
        seed_widget("tau_select")
        st.selectbox("Räumzeit τ", list(C.TAUS), format_func=lambda v: f"{v} s", key="tau_select",
                     help="So lange bleibt ein geräumter Platz noch gesperrt.")
        merke_widget("tau_select")
    else:
        st.caption("Die Räumzeit gibt es nur beim Erkennen und Auflösen.")
    st.markdown("**Flotte und Ring**")
    n = st.slider("Fahrzeuge N", *bounds("n_slider"), key="n_slider")
    s_plaetze = st.slider("Warteplätze je Station s", *bounds("s_slider"), key="s_slider",
                          help="Plätze neben der Spur, an jeder Brücke und jedem Block.")
    zellenlaenge = st.selectbox("Zellenlänge", list(C.ZELLENLAENGEN), format_func=lambda v: f"{v} m (Z = {E.zellen(v)})",
                                key="zelle_select")
    st.markdown("**Lauf**")
    seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neue Aufträge generieren", width="stretch", on_click=randomize_seed)

tau = int(wert("tau_select"))
sync_query_params({"regel_select": regel, "n_slider": int(n), "s_slider": int(s_plaetze), "tau_select": tau,
                   "zelle_select": int(zellenlaenge), "seed_input": int(seed)})
settings = E.wirksam(E.Settings(regel=regel, n=int(n), s=int(s_plaetze), tau=tau, zelle=int(zellenlaenge), seed=int(seed)))
kennung = f"{settings.regel}_{settings.n}_{settings.s}_{settings.tau}_{settings.zelle}_{settings.seed}"

with st.spinner("Der Lauf wird gerechnet …"):
    a = _analyse(settings)
e, sim = a.ergebnis, a.sim
geo = sim.geo
z_zahl = geo.zellen

if a.verletzungen:
    st.error("Verletzungen im gezeigten Lauf: " + "; ".join(a.verletzungen[:3]) + ". Die Zahlen unten sind nicht verlässlich.")

# --- Hauptansicht ------------------------------------------------------------------------------------------------------------------------
st.markdown("## 🔁 Der gezeigte Lauf")
st.caption(f"{C.REGEL_NAMEN[settings.regel]}" + (f", Räumzeit {settings.tau} s" if settings.regel == "aufloesen" else "")
           + f", {anzahl(settings.n, 'Fahrzeug', 'Fahrzeuge')}, {anzahl(settings.s, 'Warteplatz', 'Warteplätze')} je Station, Ring aus "
           f"{z_zahl} Zellen zu {settings.zelle} m, Zufalls-Seed {settings.seed}. 3 Brücken zu je 100 Containern.")
m1, m2, m3 = st.columns(3)
m1.metric("Ausgang", E.AUSGANG_NAMEN[e.ausgang])
m2.metric("Container je Stunde", container_je_stunde(a.rate))
m3.metric("Verlust gegen Ring ohne Grenze", prozent(a.verlust))
m4, m5, m6 = st.columns(3)
m4.metric("Zusatzrunden je Container", zahl(a.daten["runden_je_container"], 2))
m5.metric("Größte Flächenbelegung", anzahl(a.daten["max_flaeche"], "Fahrzeug", "Fahrzeuge"))
m6.metric("Eingriffe", zahl(a.eingriffe, 0) if settings.regel == "aufloesen" else "–")
art, text = E.verdict_ausgang(e.ausgang, uebergaben=e.uebergaben, gesamt=e.gesamt, belegte_zellen=a.daten["belegte_zellen"],
                              zellen_zahl=z_zahl, letzte_s=e.letzte_uebergabe / K.TICKS_JE_S)
getattr(st, art)(text)
art, text = E.verdict_preis(a.verlust, a.daten["max_bereitstell_not"], a.daten["max_geparkt"], a.eingriffe,
                            a.daten["runden_je_container"], settings.regel)
getattr(st, art)(text)
if settings.n >= z_zahl:
    art, text = E.verdict_voraussetzung(settings.regel, settings.n, z_zahl)
    getattr(st, art)(text)

ende_s = math.ceil(e.ende_ticks / K.TICKS_JE_S)
# Am Ende eines Laufs, der fertig wird, sind alle Fahrzeuge ausgeschieden: Dort stünde ein leerer Ring. Dann beginnt der Regler in
# der Mitte; bei Stillstand oder Kreisfahrt am Ende, wo der Befund zu sehen ist.
zeitpunkt = st.slider("Zeitpunkt im Lauf (s)", 0, ende_s, ende_s // 2 if e.ausgang == K.FERTIG else ende_s, key=f"zeit_{kennung}")
spielen = st.button("▶ Abspielen (200 s Modellzeit)", key="abspielen")
bild = st.empty()
unter_bild = st.empty()


def zeige(t_s, schluessel_bild):
    ticks = e.ende_ticks if t_s >= ende_s else int(t_s * K.TICKS_JE_S)
    fz, uebergeben, gesperrt = V.zustand_bei(e.protokoll, ticks, settings.n, sim.k.q, sim.k.b)
    bild.plotly_chart(V.build_ring(geo, sim.k.q, sim.k.b, settings.s, fz, uebergeben, gesperrt, titel=f"t = {zahl(t_s, 0)} s"),
                      width="stretch", key=schluessel_bild)
    weg = sum(v["ort"][0] == "weg" for v in fz)
    teile = ["Fahrtrichtung im Uhrzeigersinn. Zahl: Fahrzeugnummer, Farbe: Brücke seines Auftrags (mit dem Zeiger darauf: Container "
             f"und Ziel). Ausgeschieden und nicht gezeichnet: {weg}. Raute: Fahrzeug auf einer Fläche neben der Spur."]
    if settings.regel == "aufloesen":
        bisher = V.eingriffe_bis(e.protokoll, ticks)
        teile.append(f"Violett umrandet: geräumt; ✕: gesperrter Platz. Eingriffe bis hierher: {len(bisher)}.")
        if bisher:
            letzter = bisher[-1]
            teile.append(f"Letzter Eingriff bei {zahl(letzter[0] / K.TICKS_JE_S, 0)} s: Fahrzeug F{letzter[2] + 1} an Brücke "
                         f"B{letzter[3] + 1}.")
    unter_bild.caption(" ".join(teile))


if spielen:
    anfang = zeitpunkt if zeitpunkt < ende_s else max(0, ende_s - 200)
    for bildnr in range(41):
        zeige(min(ende_s, anfang + 5 * bildnr), f"ring_bild_{bildnr}")
        time.sleep(0.15)
else:
    zeige(zeitpunkt, "ring_chart")

st.markdown("**Derselbe Zufalls-Seed unter allen Regeln** (dieselben Aufträge, dieselbe Flotte, dieselben Plätze):")
andere = _andere_regeln(settings)
zeiten_hier = tuple(e.abschluesse)
st.dataframe([{
    "Regel": C.REGEL_NAMEN[r], "Ausgang": E.AUSGANG_NAMEN[x["ausgang"]], "Übergaben": f"{x['uebergaben']} von {x['gesamt']}",
    "Container je Stunde": container_je_stunde(x["rate"]),
    "Verlust": prozent(E.verlust_prozent(x["rate"], a.referenz_rate)), "Fläche (max. Fahrzeuge)": x["max_flaeche"],
    "Eingriffe": zahl(x["eingriffe"], 0) if r == "aufloesen" else "–",
    "Fertigzeiten wie gezeigter Lauf": "ja" if x["abschluesse"] == zeiten_hier else "nein"} for r, x in andere.items()],
    hide_index=True, width="stretch")
if settings.regel != "aufloesen":
    st.caption(f"Erkennen und Auflösen ist hier mit der Räumzeit {C.DEFAULT_TAU} s gerechnet.")

if st.button(f"{len(C.VERGLEICH_SEEDS)} Zufalls-Seeds für alle Regeln rechnen", key="zwanzig_knopf"):
    st.session_state["zwanzig_fuer"] = kennung
if st.session_state.get("zwanzig_fuer") == kennung:
    with st.spinner(f"{len(C.VERGLEICH_SEEDS) * 8} Läufe, bei vielen Fahrzeugen und 10-m-Zellen bis etwa 20 Sekunden …"):
        je_regel = _zwanzig(settings)
    st.dataframe([{
        "Regel": C.REGEL_NAMEN[r], "ohne Ende": E.nicht_fertig(x), "mittlerer Verlust": prozent(x["verlust"]),
        "kleinster": prozent(x["verlust_min"]), "größter": prozent(x["verlust_max"]), "Fläche (max.)": x["max_flaeche"],
        "wie Fensterregel (Läufe)": x["wie_fenster"]} for r, x in je_regel.items()], hide_index=True, width="stretch")
    art, text = E.verdict_vergleich(je_regel)
    getattr(st, art)(text)
    st.caption(f"Zufalls-Seeds {C.VERGLEICH_SEEDS[0]} bis {C.VERGLEICH_SEEDS[-1]}; die Einstellung der Seitenleiste außer Regel und "
               "Zufalls-Seed.")

pdf = vkv_pdf_export.bericht(
    "Verklemmung II - gezeigter Lauf",
    [("Regel", C.REGEL_NAMEN[settings.regel]), ("Fahrzeuge", settings.n), ("Warteplätze je Station", settings.s),
     ("Räumzeit", f"{settings.tau} s" if settings.regel == "aufloesen" else "nicht benutzt"),
     ("Zellenlänge", f"{settings.zelle} m"), ("Zufalls-Seed", settings.seed)],
    [("Ausgang", E.AUSGANG_NAMEN[e.ausgang]), ("Übergaben", f"{e.uebergaben} von {e.gesamt}"),
     ("Container je Stunde", container_je_stunde(a.rate)), ("Verlust gegen Ring ohne Grenze", prozent(a.verlust)),
     ("Zusatzrunden je Container", zahl(a.daten["runden_je_container"], 2)),
     ("Größte Flächenbelegung", a.daten["max_flaeche"]), ("Eingriffe", a.eingriffe)],
    [f"Voraussetzung N < Z: N = {settings.n}, Z = {z_zahl} - " + ("erfüllt." if settings.n < z_zahl else "verletzt.")])
st.download_button("📄 Bericht als PDF", data=pdf, file_name="verklemmung_verhindern_lauf.pdf", mime="application/pdf",
                   key="pdf_knopf")

st.markdown("---")

# --- Kernfrage ---------------------------------------------------------------------------------------------------------------------------
st.markdown("## ❓ Lässt es sich ausschließen?")
st.markdown("**Voraussetzungen**, soweit sich an dieser Einstellung etwas ablesen lässt:")
st.markdown(
    f"* {'✅' if 1 <= settings.n < z_zahl else '❌'} **V2:** N = {settings.n}, Z = {z_zahl}: "
    + ("weniger Fahrzeuge als Spurzellen." if settings.n < z_zahl else "**verletzt**, es sind nicht weniger Fahrzeuge als Zellen.")
    + "\n* ✅ **V3:** Vergabe in Ladefolge (in diesem Modell bei jeder Regel).\n"
    "* ✅ **V1 und V4 bis V8** gelten durch das Modell; an einem Betrieb ist davon nichts geprüft. Der Wortlaut steht im Abschnitt "
    "📐 Mathematische Formulierung."
)
art, text = E.verdict_voraussetzung(settings.regel, settings.n, z_zahl)
getattr(st, art)(text)

mini_vorbei = _gegenbeispiel("vorbei").zahlen
vorbei_ring = {nn: raster(C.DEFAULT_ZELLE, 2, nn) for nn in C.FLOTTEN}
links, rechts = st.columns(2)
with links:
    st.markdown(SATZ.zusage_text())
    st.markdown(SATZ.start_text())
with rechts:
    st.warning(SATZ.daneben_text(E.daneben_zahlen(vorbei_ring, mini_vorbei)))
    st.markdown(SATZ.fenster_unnoetig_text())
st.markdown(SATZ.nicht_ausgesagt())

suche = _vorgerechnet("precomputed_suche.json")
namen_suche = {"fenster": "Fensterregel", "nie_warten": "nie warten", "zulassung": "L = s", "flaeche": "Bereitstellfläche",
               "reservierung": "Reservierung", "aufloesen": "Erkennen und Auflösen", "gk_warten": "Gegenkontrolle: Warten",
               "gk_vorbei": "Gegenkontrolle: Vorbeifahren ohne Fenster", "gk_l_plus_1": "Gegenkontrolle: L = s + 1",
               "gk_beliebige_folge": "Gegenkontrolle: beliebige Vergabefolge"}
st.markdown("**Was die vollständige Suche gezählt hat** (kleine Ringe mit weniger Fahrzeugen als Zellen, ab dem Startzustand der Demo; "
            f"abgebrochen ab {zahl(suche['meta']['grenze'], 0)} Zuständen, solche Fälle zählen nicht):")
for lesart, titel in (("aufschiebbar", "Entscheidung an der Station ist ein eigener, aufschiebbarer Schritt"),
                      ("beim_einfahren", "Entscheidung (auch „weiterfahren“) steht schon beim Einfahren in die Stationszelle fest")):
    st.caption(titel + ":")
    st.dataframe([{"Regel": namen_suche[v], "vollständig durchsucht": x["vollstaendig"], "abgebrochen": x["abgebrochen"],
                   "mit Zustand ohne Schritt": x["mit_ohne_schritt"], "mit Zuständen ohne Weg zum Ende": x["mit_kaefig"]}
                  for v, x in suche["summe"][lesart].items()], hide_index=True, width="stretch")
st.caption("Die Zahlen sind Zählungen in genau diesen Ringen, keine Sätze über größere. Das Raster: "
           f"{zahl(len(suche['faelle']), 0)} Fälle in 11 ausgewählten Ringlagen mit 4 bis 7 Zellen, 1 bis 2 Brücken und Blöcke, 1 bis 3 Plätze, 2 bis 4 Container je Brücke, "
           "1 bis 5 Fahrzeuge.")

st.markdown("### Die Begründung in drei Bildern")
st.caption(SATZ.HERKUNFT + " Beispielzustände aus der Suche auf einem Ring mit 5 Zellen, 1 Brücke, 1 Block, 2 Plätzen und "
           "3 Fahrzeugen (Fensterregel); Im Bild heißen die Container C1, C2, …; die Begründung darunter zählt sie wie die Mathematik ab 0 (Container 0 ist C1). h ist die Zahl "
           "der übergebenen Container, Container h also der nächste, im Bild C(h + 1).")
bild_fall, bild_zustaende = _bilder()
for nummer, (titel, text) in enumerate(SATZ.beweis_bilder()):
    st.markdown(f"**{titel}**")
    if nummer < len(bild_zustaende):
        links, rechts = st.columns([2, 3])
        with links:
            st.plotly_chart(V.build_mini(bild_fall, bild_zustaende[nummer], None), width="stretch", key=f"bild_{nummer}")
        rechts.markdown(text)
    else:
        st.markdown(text)
st.markdown(SATZ.einordnung())

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------
st.markdown("## 🔬 Experimente")
tab_weg, tab_preis, tab_aufl, tab_probe = st.tabs(["🧩 Eine Voraussetzung weglassen", "💶 Was kostet es?",
                                                   "🧹 Erkennen und Auflösen", "🔍 Gegenprobe"])

with tab_weg:
    name = st.selectbox("Gegenbeispiel", list(G.FAELLE), format_func=lambda k: G.FAELLE[k][0], key="gb_name")
    bsp = _gegenbeispiel(name)
    st.markdown(f"**Weggelassen:** {bsp.weggelassen}. Mini-Ring: {G.beschreibung(bsp.fall)}.")
    art, text = E.verdict_gegenbeispiel(bsp.zahlen)
    getattr(st, art)(text)
    if len(bsp.weg) > 1:
        schritt = st.slider("Schritt", 0, len(bsp.weg) - 1, len(bsp.weg) - 1, key=f"gb_schritt_{name}")
        st.plotly_chart(V.build_mini(bsp.fall, bsp.weg[schritt], bsp.ende_moeglich[schritt]), width="stretch", key=f"gb_{name}")
        st.markdown("Start." if schritt == 0 else f"**Schritt {schritt}:** {bsp.texte[schritt - 1]}")
    st.dataframe(G.schrittfolge(bsp), hide_index=True, width="stretch")
    if bsp.wiederholt_ab is not None:
        st.caption(f"Der nächste Schritt führt zurück zum Zustand nach Schritt {bsp.wiederholt_ab}; der Weg kann sich beliebig "
                   "wiederholen.")
    if None in bsp.ende_moeglich:
        st.caption("„?“: Der Zustandsraum dieses Rings ist für die Rückwärtssuche zu groß; für die früheren Zustände ist nicht bestimmt, "
                   "ob das Ende noch erreichbar ist.")
    st.markdown("**Für die übrigen Voraussetzungen (V1 und V4 bis V8) gibt es hier kein Gegenbeispiel.** Sie stehen als "
                "Voraussetzungen da, nicht als „nötig“. Zum Startzustand steht das Gegenbeispiel oben bei der Zusage.")
    kurz = {nn: raster(40, 2, nn)["fenster"] for nn in C.RING_KURZ_N}
    st.markdown("**N < Z im Zeitlauf** (Fensterregel, 40-m-Zellen mit 18 Zellen, 2 Plätze, je 100 Zufalls-Seeds):")
    st.dataframe([{"N": str(nn), "N < Z": "ja" if nn < E.zellen(40) else "nein", "Stillstände": x[K.STILLSTAND],
                   "Kreisfahrten": x[K.KREISFAHRT], "Abbrüche": x[K.ABBRUCH], "zu Ende": x[K.FERTIG],
                   "stehende mit voller Spur": x["spur_voll"]} for nn, x in kurz.items()], hide_index=True, width="stretch")
    st.caption("N ≥ Z heißt nicht, dass ein Lauf stehen bleibt: Es heißt, dass die Zusage nicht gilt.")

with tab_preis:
    meta = _vorgerechnet("precomputed_sweep.json")["meta"]
    st.caption(f"Vorgerechnet über dieselben {meta['laeufe_je_zelle']} Zufalls-Seeds ({meta['seeds'][0]} bis {meta['seeds'][1]}) je "
               "Zelle, 20-m-Zellen (34 Zellen). Verlust: mittlerer Verlust gegen denselben Ring ohne Kapazitätsgrenze. Die "
               "Einstellungen der Seitenleiste ändern diese Tabellen nicht.")
    s_preis = st.selectbox("Warteplätze im Preisvergleich", list(C.PLATZZAHLEN), index=1, key="preis_s")
    zellen_preis = {v: {nn: raster(C.DEFAULT_ZELLE, s_preis, nn)[v] for nn in C.FLOTTEN} for v in C.PREIS_VARIANTEN}
    zeigen = ("fenster", "nie_warten", "zulassung", "flaeche", "reservierung", "aufloesen60")
    st.plotly_chart(V.build_linien([(v, [zellen_preis[v][nn]["verlust"] for nn in C.FLOTTEN]) for v in zeigen], C.FLOTTEN,
                                   "Verlust in %"), width="stretch", key="preis_chart")
    st.markdown("**Verlust (Mittel) · größte Flächenbelegung über die 100 Läufe** – nie das eine ohne das andere lesen:")
    st.dataframe([{"N": str(nn), **{C.VARIANTE_NAMEN[v]: f"{prozent(zellen_preis[v][nn]['verlust'])} · "
                                    f"{zellen_preis[v][nn]['max_flaeche']}" for v in C.PREIS_VARIANTEN}} for nn in C.FLOTTEN],
                 hide_index=True, width="stretch")
    st.caption("Bei L = s ist die belegte Fläche die Parkfläche. Ihr Höchstwert entsteht gegen Ende, wenn nur noch eine Brücke Container zu "
               "vergeben hat (dann N − s geparkt); solange alle drei vergeben, parken höchstens N − 3s, bei N ≤ 3s keine.")
    st.caption("Spanne je Zelle (kleinster bis größter Verlust eines Laufs): einzelne Läufe können schneller sein als ohne Grenze.")
    st.dataframe([{"N": str(nn), **{C.VARIANTE_NAMEN[v]: f"{prozent(zellen_preis[v][nn]['verlust_min'])} bis "
                                    f"{prozent(zellen_preis[v][nn]['verlust_max'])}" for v in C.PREIS_VARIANTEN}} for nn in C.FLOTTEN],
                 hide_index=True, width="stretch")
    art, text = E.verdict_kosten(zellen_preis, s_preis)
    getattr(st, art)(text)
    ganz = {(ss, nn): raster(C.DEFAULT_ZELLE, ss, nn) for ss in C.PLATZZAHLEN for nn in C.FLOTTEN}
    art, text = E.verdict_vorsprung(ganz)
    getattr(st, art)(text)
    art, text = E.verdict_reservierung(ganz)
    getattr(st, art)(text)
    st.markdown("**Reservierung** lässt an die Brücke nur, wenn nach der Einfahrt für jeden früheren, noch fehlenden Container ein Platz "
                "bleibt. Sie weicht nur dann von der Fensterregel ab, wenn ein fertiges Fahrzeug noch nicht ausfahren konnte und seinen "
                "Platz hält.")

with tab_aufl:
    st.caption("Erkennen und Auflösen gegen die Fensterregel und die Bereitstellfläche, 20-m-Zellen, je 100 Zufalls-Seeds.")
    s_aufl = st.selectbox("Warteplätze beim Auflösen", list(C.PLATZZAHLEN), index=1, key="aufl_s")
    z_aufl = {nn: raster(C.DEFAULT_ZELLE, s_aufl, nn) for nn in C.FLOTTEN}
    reihen = ("fenster", "flaeche", "aufloesen0", "aufloesen60", "aufloesen180")
    st.plotly_chart(V.build_linien([(v, [z_aufl[nn][v]["verlust"] for nn in C.FLOTTEN]) for v in reihen], C.FLOTTEN, "Verlust in %"),
                    width="stretch", key="aufl_chart")
    st.dataframe([{"N": str(nn),
                   **{f"τ = {C.VARIANTE[v][1]} s: Eingriffe je 100 Container": zahl(z_aufl[nn][v]["eingriffe_je_100"])
                      for v in ("aufloesen0", "aufloesen60", "aufloesen180")},
                   "Notfläche max. (τ = 60 s)": z_aufl[nn]["aufloesen60"]["max_flaeche"],
                   "Bereitstellfläche max.": z_aufl[nn]["flaeche"]["max_flaeche"]} for nn in C.FLOTTEN],
                 hide_index=True, width="stretch")
    art, text = E.verdict_aufloesen(z_aufl, s_aufl)
    getattr(st, art)(text)
    st.warning("**Die Flächen sind ohne Wege, Größe und Rangierzeit modelliert.** Das begünstigt die Bereitstellfläche und das "
               "Erkennen und Auflösen gegenüber den Regeln ohne Fläche.")

with tab_probe:
    st.markdown("**Vollständige Suche live:** alle erreichbaren Zustände eines Mini-Rings, ab dem Startzustand der Demo. Ein Abbruch ist "
                "**keine Aussage**.")
    c1, c2, c3 = st.columns(3)
    lage = c1.selectbox("Ring", list(C.SUCH_LAGEN), key="probe_lage")
    probe_regel = c2.selectbox("Regel in der Gegenprobe", list(C.SUCH_REGELN), format_func=C.SUCH_NAMEN.get, key="probe_regel")
    probe_s = c3.selectbox("Plätze je Station", [1, 2], key="probe_s")
    c4, c5, c6 = st.columns(3)
    zellen_probe = C.SUCH_LAGEN[lage][0]
    probe_n = c4.selectbox("Fahrzeuge", [x for x in (1, 2, 3, 4) if x < zellen_probe], index=1, key="probe_n")
    probe_je = c5.selectbox("Container je Brücke", [2, 3], key="probe_je")
    frueh = c6.checkbox("Entscheidung steht schon beim Einfahren fest", key="probe_lesart")
    with st.spinner("Suche läuft …"):
        befund = _gegenprobe(probe_regel, lage, probe_s, probe_je, probe_n, "beim_einfahren" if frueh else "aufschiebbar")
    art, text = E.verdict_gegenprobe(befund, C.SUCH_GRENZE)
    getattr(st, art)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------
st.markdown("## 🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was außerhalb gilt |
|---|---|
| Ein Einbahnring, keine Kreuzungen, eine Spur | Netze mit Kreuzungen oder mehreren Spuren sind nicht betrachtet. |
| Weniger Fahrzeuge als Spurzellen | Die Zusage gilt dann nicht; ob ein Lauf stehen bleibt, ist damit nicht entschieden. |
| Vergabe und Übernahme in Ladefolge | Bei beliebiger Vergabefolge gibt es ein Gegenbeispiel; für Spielräume in der Folge ist nichts zugesagt. |
| Startzustand der Demo | Für beliebige Startzustände ist die Aussage falsch. |
| Kein Ausfall, jede Bedienung endet | Ausfälle von Fahrzeugen, Kränen oder Brücken sind nicht modelliert. |
| Flächen ohne Wege und Größe | Preise der Regeln mit Fläche sind dadurch begünstigt. |
| Dauern und Vorrangregel | Die Zusage ist ohne sie formuliert; sie sagt auch nicht, dass ein Lauf unter ihnen endet. Zeitläufe, Häufigkeiten und Preise gelten nur für die hier angenommenen. |
"""
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(C.ANNAHMEN_MARKDOWN)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/verklemmungen-verhindern-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind der Ring mit seinen Stationen und Warteplätzen, die Fahrzeuge und die Ladefolge je Brücke. Gesucht ist, was sich unter einer Regel für jede mögliche Reihenfolge der Schritte zusagen lässt. Die beiden Formeln sagen, wann ein Fahrzeug an die Brücke darf, und sind noch nicht die Begründung der Zusage.

| Symbol | Bedeutung |
|---|---|
| $Z$ | Zahl der Spurzellen |
| $N$ | Zahl der Fahrzeuge |
| $s$ | Warteplätze je Station |
| $h$ | Zahl der Container, die an einer Brücke schon übergeben sind |
| $k$ | Containernummer eines Fahrzeugs, ab null gezählt |
| $b$ | belegte Plätze der Brücke |
| $m$ | Zahl der früheren Container, deren Fahrzeug noch fehlt |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/verklemmungen-verhindern-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown("**Lesehilfe.** Gegeben ist der Ring mit Z Zellen, N Fahrzeugen, s Warteplätzen je Station und der Ladefolge je Brücke; "
                "gesucht ist, was sich unter einer Regel für alle Reihenfolgen der Schritte sagen lässt.")
    st.markdown(
        """
| Symbol | Bedeutung |
|---|---|
| Z | Zahl der Spurzellen |
| N | Zahl der Fahrzeuge |
| s | Warteplätze je Station |
| h | Zahl der an einer Brücke schon übergebenen Container; als nächstes übernimmt sie Container h (Zählung ab 0) |
| k | Containernummer eines Fahrzeugs |
| L | Auftragsgrenze: höchstens L Container einer Brücke gleichzeitig unterwegs |
| τ | Räumzeit eines geräumten Platzes |
"""
    )
    st.markdown("**Fenster:** Container k darf an die Brücke, wenn")
    st.markdown(r"$$k < h + s.$$")
    st.markdown("**Reservierung:** Seien b die belegten Plätze der Brücke und m die Zahl der Nummern j mit h ≤ j < k, deren Fahrzeug nicht "
                "wartet und nicht in der Übergabe ist. Einfahrt nur, wenn")
    st.markdown(r"$$s - b - 1 \ge m.$$")
    st.markdown("**Voraussetzungen der Zusage:**\n" + "\n".join(f"* **{k}** {v}" for k, v in SATZ.VORAUSSETZUNGEN))
    st.markdown(SATZ.start_text())
    st.markdown(SATZ.PARKHINWEIS)
    st.markdown(f"**Zusage:** {SATZ.zusage_kurz()} (Geltung wie oben unter „Lässt es sich ausschließen?“.)")
    st.markdown("**Zeit und Vorrang im Zeitlauf:** ganze Ticks zu 1/300 s; Ereignisse in der Reihenfolge (Zeit, Rang, laufende Nummer): "
                "Übergabeende 0, Brücke bereit 1, Blockkran gibt frei 2, Blockkran frei 3, Zellenzeit endet 4, geräumter Platz nutzbar 5, "
                "Überwachung 9. Die Zusage ist im zeitlosen Modell formuliert und hängt nicht an dieser Regel.")
    st.markdown("**Ausgänge eines Laufs:** läuft durch; Stillstand (außer der Überwachung kein Ereignis mehr); ausweglose Kreisfahrt "
                "(Fahrzeuge fahren, aber jede Brücke mit offenen Containern ist nachweislich für immer zu); Abbruch ohne Befund (eine "
                "Zeit- oder Schrittgrenze ohne Nachweis). Abbrüche zählen weder als Erfolg noch als Stillstand.")
    st.markdown("**Literatur zur Einordnung:**\n" + SATZ.literatur())

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Ereignisdiskrete Simulation: Uhr, Stau, Prüfung](https://sebastianhanisch.net/konzepte-ereignissimulation.html)."
)
