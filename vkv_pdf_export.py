"""Kurzer PDF-Bericht zum gezeigten Lauf (fpdf2, Kernschrift Helvetica: Umlaute gehen, Gedankenstrich und Eurozeichen nicht)."""

from fpdf import FPDF

ERSATZ = {"–": "-", "—": "-", "„": '"', "“": '"', "€": "EUR", "→": "->", "✕": "x", "≥": ">=", "≤": "<=", " ": " ", "…": "..."}


def pdf_text(text):
    """Auf den Zeichenvorrat der Kernschrift bringen und Markdown-Sterne entfernen."""
    for alt, neu in ERSATZ.items():
        text = text.replace(alt, neu)
    return text.replace("**", "").encode("latin-1", "replace").decode("latin-1")


def bericht(titel, einstellungen, kennzahlen, absaetze):
    """`einstellungen` und `kennzahlen`: Listen von (Name, Wert); `absaetze`: Texte."""
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()

    def zeile(text, groesse=10, fett=False, hoehe=5.5):
        pdf.set_font("Helvetica", "B" if fett else "", groesse)
        pdf.multi_cell(0, hoehe, pdf_text(text), new_x="LMARGIN", new_y="NEXT")

    zeile(titel, 15, True, 8)
    pdf.ln(2)
    zeile("Einstellungen", 12, True, 7)
    for name, wert in einstellungen:
        zeile(f"{name}: {wert}")
    pdf.ln(2)
    zeile("Gezeigter Lauf", 12, True, 7)
    for name, wert in kennzahlen:
        zeile(f"{name}: {wert}")
    pdf.ln(2)
    for text in absaetze:
        zeile(text)
        pdf.ln(1)
    pdf.ln(3)
    zeile("Alle Anlagenwerte sind Annahmen, an keinem Betrieb gemessen. Die Zahlen gelten für dieses Modell und diesen Zufalls-Seed.", 9)
    return bytes(pdf.output())
