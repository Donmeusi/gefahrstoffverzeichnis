#!/usr/bin/env python3
"""Amtliche harmonisierte Einstufung aus Anhang VI der CLP-Verordnung.

Woher die Daten kommen: aus der ECHA-Tabelle "Table of harmonised entries in
Annex VI to CLP" (https://echa.europa.eu/information-on-chemicals/annex-vi-to-clp),
aufbereitet von `werkzeuge/echa_import.py` in die Datei `echa_anhang_vi.json`.
Die Anwendung liest nur diese Datei - kein Netz, kein Excel im Betrieb.

**Warum das die bessere Quelle ist als die Ableitung aus den H-Saetzen
(`piktogramme.py`):** Das Piktogramm folgt nach CLP aus der **Gefahrenklasse**,
nicht aus dem Gefahrenhinweis. Ein Beispiel, das die Grenze der Ableitung zeigt:
Chlorwasserstoff (7647-01-0) ist als "Press. Gas" eingestuft und traegt deshalb
GHS04 - ein Piktogramm, zu dem es in der Einstufungszeile gar keinen H-Satz
gibt. Aus H331 und H314 allein laesst sich GHS04 nicht herleiten. Die Ableitung
bleibt fuer alles nuetzlich, was **nicht** in Anhang VI steht (selbsteingestufte
Stoffe), ist dort aber eine Annaeherung.

⚠️ **Anhang VI enthaelt nur harmonisierte Stoffe**, keine Gemische und keine
selbsteingestuften Stoffe - das ist der kleinere Teil des Chemikalienrechts.
Fuer ein konkretes Produkt bleibt das Sicherheitsdatenblatt die richtige Quelle.
Von 3819 Eintraegen der Tabelle ist das der Stand; Wasser (7732-18-5) etwa steht
nicht darin, weil es nicht eingestuft ist.

⚠️ **Es gilt immer die Fassung, die gerade in Kraft ist.** Die ECHA-Datei deckt
auch kuenftige Aenderungsverordnungen ab (ATP23 gilt ab 01.02.2027).
`werkzeuge/echa_import.py` waehlt beim Erzeugen je Index-Nummer die letzte
Fassung mit Geltungsbeginn <= Stichtag; die ausgeschlossenen stehen im Feld
`nicht_enthalten` der Datei. Wer die Tabelle neu erzeugt, muss den Stichtag
im Blick behalten.

Bezeichnungen: Die Namen in dieser Tabelle sind **englisch** ("hydrogen
chloride"). Die deutsche Bezeichnung holt `wikidata.py`; die deutschen Texte
der H-Saetze stehen in `static/hp_data.json`.
"""
import datetime
import json
import os

DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'echa_anhang_vi.json')

# Geltungsbeginn der Aenderungsverordnungen, die Eintraege in Anhang VI
# aendern. Quelle: EUR-Lex - ATP18 (EU) 2022/692, ATP19 (EU) 2023/1434,
# ATP20 (EU) 2023/1435, ATP21 (EU) 2024/197, ATP22 (EU) 2024/2564,
# ATP23 (EU) 2025/1222. ATP24 ist Stand Dezember 2026 nur ein Entwurf
# (WTO-Notifikation G/TBT/N/EU/1172) und fehlt deshalb: Was nicht im
# Amtsblatt steht, kann nicht gelten.
ATP_GELTUNGSBEGINN = {
    'ATP18': '2023-12-01',
    'ATP19': '2023-07-31',
    'ATP20': '2025-02-01',
    'ATP21': '2025-09-01',
    'ATP22': '2026-05-01',
    'ATP23': '2027-02-01',
}


def _datum_de(iso):
    """'2027-02-01' -> '01.02.2027' (fuer Hinweistexte)."""
    teile = str(iso).split('-')
    if len(teile) != 3:
        return str(iso)
    return f'{teile[2]}.{teile[1]}.{teile[0]}'


def aktualitaet(heute=None):
    """Prueft, ob die hinterlegte Tabelle noch geltendes Recht ist.

    Die JSON-Datei wechselt nicht von selbst: `werkzeuge/echa_import.py`
    schneidet sie beim Erzeugen auf einen Stichtag zu. Ohne diese Pruefung
    zeigte die Anwendung nach dem Geltungsbeginn einer neuen ATP
    stillschweigend die alte Fassung - bei ATP23 waere das ab 01.02.2027
    der Fall.

    Der Vergleich laeuft ueber die Geltungsbeginne, nicht ueber die Nummern:
    ATP23 ist zwar die hoehere Nummer, gilt aber noch nicht. Eine Fassung,
    die in der Tabelle oben fehlt, gilt als unbedenklich - lieber kein
    Hinweis als ein falscher Alarm.
    """
    if heute is None:
        heute = datetime.date.today()
    if isinstance(heute, datetime.datetime):
        heute = heute.date()
    stichtag = heute.isoformat()

    in_kraft = sorted(
        ((atp, ab) for atp, ab in ATP_GELTUNGSBEGINN.items() if ab <= stichtag),
        key=lambda paar: paar[1],
        reverse=True,
    )
    neueste_atp, geltungsbeginn = in_kraft[0] if in_kraft else ('', '')

    b = bestand()
    fassung = b.get('geltendes_recht', '')
    eigene = ATP_GELTUNGSBEGINN.get(fassung)
    veraltet = bool(neueste_atp and eigene and geltungsbeginn > eigene)

    return {
        'veraltet': veraltet,
        'fassung': fassung,
        'neueste_atp': neueste_atp,
        'geltungsbeginn': geltungsbeginn,
        'geltungsbeginn_de': _datum_de(geltungsbeginn),
        'stichtag': b.get('stichtag', ''),
        'anzahl': len(b.get('eintraege', {})),
        'hinweis': (
            f'Die hinterlegte Tabelle steht auf {fassung}, geltendes Recht ist '
            f'{neueste_atp} seit {_datum_de(geltungsbeginn)}. Die Tabelle muss '
            f'neu erzeugt werden (werkzeuge/echa_import.py).'
        ) if veraltet else '',
    }

# Einmal gelesen, dann im Speicher gehalten. Die Datei ist gut 1 MB gross und
# aendert sich nur, wenn sie neu erzeugt wird.
_bestand = None


def bestand():
    """Die geladene Tabelle. Fehlt die Datei, kommt ein leerer Bestand zurueck.

    Die Anwendung darf an einer fehlenden oder kaputten Datei nicht scheitern:
    die Tabelle ist eine Zusatzquelle, der Autofill arbeitet ohne sie weiter
    (dann ueber PubChem).
    """
    global _bestand
    if _bestand is None:
        try:
            with open(DATEI, encoding='utf-8') as f:
                _bestand = json.load(f)
        except (OSError, ValueError):
            _bestand = {'eintraege': {}, 'quelle': '', 'stichtag': '',
                        'geltendes_recht': '', 'nicht_enthalten': []}
    return _bestand


def stand():
    """Angaben zur Herkunft: Stichtag, geltende Fassung, nicht enthaltene."""
    b = bestand()
    return {k: b.get(k, '') for k in
            ('quelle', 'quelldatei', 'erzeugt', 'stichtag',
             'geltendes_recht', 'nicht_enthalten')}


def anzahl():
    return len(bestand()['eintraege'])


def eintrag(cas=None, eg=None):
    """Sucht einen Eintrag. Erst ueber die CAS-Nummer, dann ueber die EG-Nummer.

    Die EG-Nummer als zweiter Schluessel ist noetig, weil nicht jeder Eintrag
    eine CAS-Nummer hat (Stoffe ohne CAS, etwa manche UVCB). Gibt None zurueck,
    wenn der Stoff nicht in Anhang VI steht - das ist der Normalfall fuer
    selbsteingestufte Stoffe und kein Fehler.
    """
    eintraege = bestand()['eintraege']
    for schluessel in (cas, eg):
        if schluessel:
            treffer = eintraege.get(str(schluessel).strip())
            if treffer:
                return treffer
    return None


def formularwerte(e):
    """Einen Eintrag in die Feldwerte des Formulars uebersetzen.

    Formate wie in der Anwendung ueblich: H-Saetze mit Komma, Gefahrenkategorien
    mit Semikolon (so zerlegt sie das Formular und so erwartet es auch der
    SDB-Upload).
    """
    return {
        'h_saetze': ', '.join(e.get('h', [])),
        'gefahrenkategorien': '; '.join(e.get('k', [])),
        'piktogramme': list(e.get('g', [])),
        'signalwort': e.get('s', ''),
        'index_nummer': e.get('x', ''),
        'atp': e.get('a', ''),
        # Der amtliche Name ist englisch und dient nur dem Abgleich mit dem,
        # was in der Tabelle steht - nicht als Anzeigename.
        'echa_name': e.get('n', ''),
    }
