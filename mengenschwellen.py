"""Mengenschwellen-Prüfung nach TRGS 510.

Prüft je Lagerabschnitt, ob die gelagerten Mengen die Kleinmengen der TRGS 510
überschreiten - ab denen eine Lagerung nur noch im Lager zulässig ist - und ob
die Mengen erreicht sind, ab denen die zusätzlichen Schutzmaßnahmen greifen.

Lagerabschnitt
--------------
Die TRGS 510 rechnet nicht je Einzelstoff, sondern je Lagerabschnitt. In dieser
App ist das der Unterbereich des Standortbaums: alles, was im selben Unterbereich
(verschachtelt: Regal, Schrank, Fach) liegt, wird zusammengezählt. Die
Zusammenlagerung in trgs510.py nutzt dieselbe Ebene - beide Prüfungen sprechen
damit über denselben Bereich.

Aufbau
------
SCHWELLEN ist eine Tabelle aus Regeln. Jede Regel nennt die Einstufung
(H-Sätze primär, Lagerklasse als Ersatz), die Menge, ab der im Lager gelagert
werden muss (Tabelle 1 Spalte 3 = Kleinmenge), und - wo die TRGS eine nennt -
die Menge, ab der zusätzliche Schutzmaßnahmen greifen (Spalte 4). Die Zahlen
stehen bewusst nur hier, mit Quellenangabe; die Prüffunktionen selbst enthalten
keine. Geprüft wird primär über die H-Sätze: das ist die Systematik der TRGS 510
(Tabelle 1 ordnet nach Einstufung, nicht nach Lagerklasse). Nur wenn ein Stoff
keine passende H-Satz-Regel trifft, greift seine Lagerklasse als Ersatz.

Quelle der Zahlen
-----------------
TRGS 510 "Lagerung von Gefahrstoffen in ortsbeweglichen Behältern", Ausgabe
Dezember 2020, Fassung 16.02.2021, GMBl 2021 S. 178-216 (Nr. 9-10). Maßgeblich
ist Abschnitt 1 Absätze 7-9 mit Tabelle 1 (Spalten 3 und 4) und der dortigen
Fußnote zur Zusammenlagerung sowie Absatz 10. Abgeglichen am 04.10.2026 gegen
die amtliche Fassung (Quelle: BAuA, veröffentlicht in der Vorschriftensammlung
der Gewerbeaufsicht Baden-Württemberg). Die Mengen sind Nettolagermengen.

Grenzen - bitte lesen
---------------------
* Die App kennt keine Dichte. Mengen in L/ml werden ohne Umrechnung wie kg
  behandelt (1 L = 1 kg). Das ist eine Näherung und wird im Ergebnis als solche
  gekennzeichnet. Die TRGS lässt bei Gasen sowie Druckgaskartuschen und
  Aerosolpackungen die Einheit ausdrücklich wahlweise zu (kg oder l bzw. kg
  oder Stück).
* "Stück" lässt sich keiner Masse zuordnen und geht nicht in die Summen ein;
  solche Stoffe werden als Hinweis geführt, nicht als Zahl.
* Mehrere Zeilen der Tabelle 1 sind zusätzlich an die Anzahl der Gebinde
  geknüpft (Gase: "und > 1 Flasche", Kartuschen/Aerosole: "oder > 50 Stück").
  Die App kennt keine Gebindezahl; solche Regeln tragen einen 'hinweis' und
  werden allein über die Masse geprüft - das kann zu wenig melden.
* **Gase werden nur über die H-Sätze zugeordnet.** Die Lagerklasse 2A umfasst
  brennbare und nicht brennbare Gase; ein Rückfall über sie würde jedes
  Druckgas als entzündbar melden. Ein Gas ohne H-Sätze geht deshalb nicht in
  die Prüfung ein (in der Praxis führt ein Sicherheitsdatenblatt sie immer).
* Die Werte sind eine Arbeitshilfe und kein Ersatz für die Gefährdungsbeurteilung.
  Maßgeblich bleibt der Text der TRGS 510 in der jeweils geltenden Fassung.
"""

import re

# Ab dieser Gesamtmenge aller Gefahrstoffe im Brandabschnitt ist eine Lagerung
# außerhalb von Lagern nicht mehr zulässig - TRGS 510 Nr. 1 Abs. 8 und Tabelle 1
# (Zeile "mehrere verschiedene Gefahrstoffe": Summe > 1.500 kg).
GESAMT_KLEINMENGEN_KG = 1500.0

# Ab dieser Gesamtmenge brauchen die Maßnahmen des Abschnitts 13 (Zusammen-
# lagerung) nicht ergriffen zu werden - TRGS 510 Nr. 1 Abs. 10. Nur ein
# Hinweiswert; die Zusammenlagerung selbst prüft trgs510.py.
ZUSAMMENLAGERUNG_AB_KG = 200.0

# Umrechnungsfaktoren in Kilogramm. L und ml werden 1:1 wie kg behandelt, weil
# die App keine Dichte kennt (siehe Modulkopf).
MASSEINHEITEN = {
    'kg': 1.0,
    'g': 0.001,
    'L': 1.0,
    'l': 1.0,
    'ml': 0.001,
}

# Erkennt H-Satz-Codes in einem Freitextfeld ('H225, H319' -> H225, H319).
# Kombinierte Sätze wie 'H300+H310' liefert der Ausdruck als zwei Treffer -
# das ist gewollt, beide Einzelcodes zählen.
H_SATZ_MUSTER = re.compile(r'H\d{3}[A-Za-z]*')

# Tabelle der Mengenschwellen - 1:1 aus Tabelle 1 der TRGS 510 (Spalten 3 und 4),
# abgeglichen am 04.10.2026. Bezeichnungen und Mengen folgen dem Wortlaut.
#
#   kleinmenge_kg  Spalte 3 "Lagern im Lager": ab hier muss im Lager gelagert
#                  werden (bis hierher ist es eine Kleinmenge)
#   zusatz_ab_kg   Spalte 4 "Zusätzliche/besondere Schutzmaßnahmen"
#   bedingung_h    Zusatzbedingung: der Stoff muss zusätzlich einen dieser
#                  H-Sätze tragen, sonst greift die Regel nicht
#   ausschluss_h   Gegenbedingung: trägt der Stoff einen dieser H-Sätze, greift
#                  die Regel nicht (trennt z. B. Gase von Flüssigkeiten/Feststoffen)
#   hinweis        was die App nicht prüfen kann (Gebindezahl, Einheiten)
SCHWELLEN = (
    # ── entzündbare Flüssigkeiten ────────────────────────────────────────────
    {
        'gruppe': 'entzfluessig_kat12',
        'bezeichnung': 'Entzündbare Flüssigkeiten Kat. 1/2 (H224, H225)',
        'h_saetze': ('H224', 'H225'),
        'lgk': ('3',),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 20.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': None,
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H224/H225: H224 > 10 kg, Summe > 20 kg)',
    },
    {
        # Teilmenge der Zeile oben - eigener Eintrag, weil Tabelle 1 für H224
        # eine eigene Grenze nennt ("H224 > 10 kg") und die Summe H224/H225
        # daneben ("Summe H224/H225 > 20 kg"). Diese Zeile zählt nur H224.
        'gruppe': 'entzfluessig_h224',
        'bezeichnung': 'davon H224 (höchstens 10 kg)',
        'h_saetze': ('H224',),
        'lgk': (),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 10.0,
        'zusatz_ab_kg': None,
        'hinweis': None,
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (Spalte 3, H224)',
    },
    {
        'gruppe': 'entzfluessig_kat3',
        'bezeichnung': 'Entzündbare Flüssigkeiten Kat. 3 (H226)',
        'h_saetze': ('H226',),
        'lgk': ('3',),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 100.0,
        'zusatz_ab_kg': 1000.0,
        'hinweis': 'Entfällt bei ausschließlicher Lagerung mit Flammpunkt > 55 °C '
                   '(Fußnote 3: Dieselkraftstoff, Heizöl)',
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H226)',
    },
    {
        'gruppe': 'entzfeststoff',
        'bezeichnung': 'Entzündbare Feststoffe Kat. 1/2 (H228)',
        'h_saetze': ('H228',),
        'lgk': ('4.1B',),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 200.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': None,
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H228)',
    },
    # ── selbstzersetzlich, pyrophor, selbsterhitzungsfähig, wasserreaktiv ────
    {
        'gruppe': 'selbstzersetzlich',
        'bezeichnung': 'Selbstzersetzliche Gefahrstoffe Typ C, D, E, F (H242)',
        'h_saetze': ('H242',),
        'lgk': (),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 100.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': None,
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H242)',
    },
    {
        'gruppe': 'pyrophor',
        'bezeichnung': 'Pyrophore Flüssigkeiten und Feststoffe Kat. 1 (H250)',
        'h_saetze': ('H250',),
        'lgk': ('4.2',),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 100.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': None,
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H250)',
    },
    {
        'gruppe': 'selbsterhitzung',
        'bezeichnung': 'Selbsterhitzungsfähige Gefahrstoffe Kat. 1/2 (H251, H252)',
        'h_saetze': ('H251', 'H252'),
        'lgk': ('4.2',),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 200.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': None,
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H251, H252)',
    },
    {
        'gruppe': 'wasserreaktiv',
        'bezeichnung': 'Stoffe, die mit Wasser entzündbare Gase entwickeln, Kat. 1-3 (H260, H261)',
        'h_saetze': ('H260', 'H261'),
        'lgk': ('4.3',),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 200.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': None,
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H260, H261)',
    },
    # ── brandfördernd ───────────────────────────────────────────────────────
    {
        'gruppe': 'brandfoerdernd_kat1',
        'bezeichnung': 'Oxidierende Flüssigkeiten und Feststoffe Kat. 1 (H271)',
        'h_saetze': ('H271',),
        'lgk': ('5.1A',),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 1.0,
        'zusatz_ab_kg': 5.0,
        'hinweis': 'Zusätzliche Maßnahmen nach Abschnitt 9 greifen bereits ab > 200 kg',
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H271: > 1 kg, dann > 5 kg)',
    },
    {
        'gruppe': 'brandfoerdernd_kat23',
        'bezeichnung': 'Oxidierende Flüssigkeiten und Feststoffe Kat. 2/3 (H272)',
        'h_saetze': ('H272',),
        'lgk': ('5.1B', '5.1C'),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 50.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': None,
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H272)',
    },
    {
        'gruppe': 'explosiv_desens',
        'bezeichnung': 'Desensibilisierte explosive Gefahrstoffe Kat. 1-4 (H206, H207, H208)',
        'h_saetze': ('H206', 'H207', 'H208'),
        'lgk': ('4.1A',),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 100.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': 'Nicht im Anwendungsbereich des Sprengstoffgesetzes (Fußnote 4)',
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H206-H208)',
    },
    # ── toxisch, CMR, zielorgantoxisch ──────────────────────────────────────
    {
        'gruppe': 'akut_toxisch',
        'bezeichnung': 'Akut toxische Flüssigkeiten und Feststoffe Kat. 1-3 '
                       '(H300, H301, H310, H311, H330, H331)',
        'h_saetze': ('H300', 'H301', 'H310', 'H311', 'H330', 'H331'),
        'lgk': ('6.1A', '6.1B', '6.1C', '6.1D',),
        'bedingung_h': (), 'ausschluss_h': ('H280', 'H281'),
        'kleinmenge_kg': 50.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': 'Gilt für Flüssigkeiten/Feststoffe; akut toxische Gase siehe eigene Zeile',
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H300/H310/H330, H301/H311/H331)',
    },
    {
        'gruppe': 'akut_toxisch_gas',
        'bezeichnung': 'Akut toxische Gase Kat. 1-3 (H330, H331 mit H280/H281)',
        'h_saetze': ('H330', 'H331'),
        'lgk': (),
        'bedingung_h': ('H280', 'H281'), 'ausschluss_h': (),
        'kleinmenge_kg': 0.5,
        'zusatz_ab_kg': 200.0,
        'hinweis': 'Gilt ab > 0,5 kg oder > 1 l; Zusatzmaßnahmen ab > 200 kg oder > 400 l',
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H330/H331 mit H280 oder H281)',
    },
    {
        'gruppe': 'cmr_kat1',
        'bezeichnung': 'Keimzellmutagen / karzinogen / reproduktionstoxisch Kat. 1A, 1B '
                       '(H340, H350, H350i, H360, H360F, H360D, H360FD, H360Fd, H360Df)',
        'h_saetze': ('H340', 'H350', 'H350i', 'H360', 'H360F', 'H360D',
                     'H360FD', 'H360Fd', 'H360Df'),
        'lgk': (),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 50.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': None,
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H340, H350, H350i, H360-Reihe)',
    },
    {
        'gruppe': 'zielorgantoxisch_kat1',
        'bezeichnung': 'Zielorgantoxische Gefahrstoffe Kat. 1 (H370, H372)',
        'h_saetze': ('H370', 'H372'),
        'lgk': (),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 50.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': None,
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H370, H372)',
    },
    # ── Gase, Aerosole, Druckgaskartuschen ──────────────────────────────────
    {
        'gruppe': 'entz_gase',
        'bezeichnung': 'Entzündbare Gase Kat. 1A, 1B, 2 (H220, H221)',
        'h_saetze': ('H220', 'H221'),
        # Bewusst kein LGK-Rückfall: LGK 2A umfasst brennbare UND nicht brennbare
        # Gase. Ohne H-Satz ließe sich die Zeile nicht zuordnen, und ein
        # Rückfall über die Lagerklasse würde jedes Druckgas als entzündbar
        # melden (nachgestellt: eine Flasche ohne H-Sätze ergab zwei sich
        # widersprechende Befunde).
        'lgk': (),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 50.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': 'Tabelle 1 knüpft zusätzlich an "> 1 Flasche"; die Gebindezahl '
                   'kennt die App nicht. Kartuschen: eigenes Limit (> 20 kg oder > 50 Stück)',
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H220, H221)',
    },
    {
        'gruppe': 'oxidierende_gase',
        'bezeichnung': 'Oxidierende Gase Kat. 1 (H270)',
        'h_saetze': ('H270',),
        'lgk': (),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 50.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': 'Tabelle 1 knüpft zusätzlich an "> 1 Flasche"; die Gebindezahl '
                   'kennt die App nicht',
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H270)',
    },
    {
        'gruppe': 'gase_unter_druck',
        'bezeichnung': 'Gase unter Druck, nicht akut toxisch / entzündbar / oxidierend '
                       '(H280, H281)',
        'h_saetze': ('H280', 'H281'),
        # Ebenfalls kein LGK-Rückfall - siehe entz_gase.
        'lgk': (),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 50.0,
        'zusatz_ab_kg': None,
        'hinweis': 'Tabelle 1 knüpft zusätzlich an "> 1 Flasche"; die Gebindezahl '
                   'kennt die App nicht',
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H280, H281)',
    },
    {
        'gruppe': 'aerosole',
        'bezeichnung': 'Aerosole Kat. 1, 2, 3 in Aerosolpackungen (H222, H223, H229)',
        'h_saetze': ('H222', 'H223', 'H229'),
        'lgk': ('2B',),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 20.0,
        'zusatz_ab_kg': 200.0,
        'hinweis': 'Tabelle 1: > 20 kg oder > 50 Stück',
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (H222, H223, H229)',
    },
    # ── Ersatz über die Lagerklasse (Tabelle 1 nennt keine LGK) ─────────────
    {
        'gruppe': 'brennbar_fluessig_lgk10',
        'bezeichnung': 'Brennbare Flüssigkeiten ohne Einstufung als entzündbar (LGK 10)',
        'h_saetze': (),
        'lgk': ('10',),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 1000.0,
        'zusatz_ab_kg': 1000.0,
        'hinweis': 'Ersatzzuordnung über die Lagerklasse; Tabelle 1 benennt diese '
                   'Gruppe über die Eigenschaft, nicht über H-Sätze',
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (brennbare Flüssigkeiten ohne Einstufung '
                  'als entzündbar)',
    },
    {
        'gruppe': 'sonstige',
        'bezeichnung': 'Sonstige Gefahrstoffe ohne vorgenannte Einstufung (LGK 12/13)',
        'h_saetze': (),
        'lgk': ('12', '13'),
        'bedingung_h': (), 'ausschluss_h': (),
        'kleinmenge_kg': 1000.0,
        'zusatz_ab_kg': None,
        'hinweis': 'Tabelle 1: "andere als gefährlich eingestufte Stoffe/Gemische, '
                   'alle nicht vorgenannten Gefahrenhinweise > 1.000 kg"',
        'quelle': 'TRGS 510 Nr. 1 Tabelle 1 (andere Gefahrstoffe)',
    },
)

# Welche Maßnahmengruppe gehört zu welcher Regel? Die Zuordnung steht getrennt
# von den Schwellen, damit die Tabelle 1 lesbar bleibt und die Maßnahmen an
# einer Stelle gepflegt werden. Eine Regel darf mehrere Gruppen tragen (z. B.
# akut toxisches Gas: Abschnitt 8 und Abschnitt 10).
MASSNAHMEN_JE_REGEL = {
    'entzfluessig_kat12':    ('entzfluessig',),
    'entzfluessig_h224':     ('entzfluessig',),
    'entzfluessig_kat3':     ('entzfluessig',),
    'entzfeststoff':         ('brandschutz',),
    'selbstzersetzlich':     ('spezial',),
    'pyrophor':              ('spezial',),
    'selbsterhitzung':       ('spezial',),
    'wasserreaktiv':         ('spezial',),
    'brandfoerdernd_kat1':   ('oxidierend',),
    'brandfoerdernd_kat23':  ('oxidierend',),
    'explosiv_desens':       ('spezial',),
    'akut_toxisch':          ('akut_toxisch',),
    'akut_toxisch_gas':      ('akut_toxisch', 'gase'),
    'cmr_kat1':              ('cmr',),
    'zielorgantoxisch_kat1': ('cmr',),
    'entz_gase':             ('gase',),
    'oxidierende_gase':      ('gase',),
    'gase_unter_druck':      ('gase',),
    'aerosole':              ('aerosole',),
    'brennbar_fluessig_lgk10': ('brandschutz',),
    'sonstige':              (),
}

# Maßnahmen zu den drei Stufen. Die Texte sind eine Arbeitshilfe aus der
# TRGS 510; maßgeblich bleiben Gefährdungsbeurteilung, Sicherheitsdatenblatt
# und die örtlichen Gegebenheiten. Die Abschnittsangaben ermöglichen das
# Nachlesen im amtlichen Text; die App prüft die Einhaltung nicht.
MASSNAHMEN = {
    'allgemein': {
        'titel': 'Allgemeine Maßnahmen im Lager',
        'icon': 'fa-warehouse',
        'einfuehrung': (
            'Sobald eine Schwelle überschritten ist, gilt die Lagerung im Lager '
            'nach TRGS 510 Abschnitt 5. Diese Punkte sind die Grundlage; die '
            'Gefährdungsbeurteilung ergänzt die örtlichen Maßnahmen.'
        ),
        'punkte': (
            'Zugang nur für befugte, unterwiesene Personen; Zugangsbeschränkung '
            'und regelmäßige Unterweisung (5.2, 5.4).',
            'Lagerordnung und maximale Lagermengen je Lagerbereich festlegen; '
            'Bestände übersichtlich und zugänglich lagern (5.2).',
            'Lagerabschnitt kennzeichnen; Rauchen, offenes Feuer und offene '
            'Zündquellen sind verboten (5.2).',
            'Behälter standsicher lagern, gegen Heraus- und Herabfallen sichern '
            'und Anfahrschutz vorsehen (5.3).',
            'Ausreichende Beleuchtung und, soweit erforderlich, Belüftung '
            'sicherstellen (5.1).',
            'Notfall-Ausrüstung bereithalten: PSA, Bindemittel, dichte Behälter '
            'und Reinigungsmittel (5.2).',
            'Alarmierung, Fluchtwege sowie Flucht- und Rettungsplan '
            'sicherstellen (5.5).',
            'PSA, Hygiene- und Erste-Hilfe-Maßnahmen nach Gefährdungsbeurteilung '
            '(5.6–5.8).',
            'Behälter und Lagereinrichtungen regelmäßig kontrollieren und das '
            'Ergebnis dokumentieren (5.9).',
        ),
        'quelle': ('TRGS 510 Abschnitt 5 – Zusätzliche Schutzmaßnahmen bei der '
                   'Lagerung in Lagern'),
    },
    'entzfluessig': {
        'titel': 'Entzündbare Flüssigkeiten',
        'icon': 'fa-fire-flame-simple',
        'einfuehrung': (
            'Zusätzlich zu Abschnitt 5 gelten für entzündbare Flüssigkeiten die '
            'Anforderungen nach Abschnitt 12.'
        ),
        'punkte': (
            'Lagerraum von anderen Räumen brandschutztechnisch abtrennen; Wände, '
            'Decken und Türen aus nichtbrennbaren Baustoffen (12.3).',
            'Rückhaltung für auslaufende Flüssigkeiten: undurchlässig, '
            'nichtbrennbar, mindestens Rauminhalt des größten Behälters '
            '(12.3, 12.5).',
            'Zündquellen vermeiden, Rauchverbot beachten und Explosionsschutz '
            'nach Abschnitt 12.6 prüfen.',
            'Zulässige Lagermenge je Lagerraum prüfen; ohne weitere Maßnahmen '
            'in der Regel bis 100 t (12.2).',
            'Je nach Menge Brandmelde- oder Feuerlöschanlage nach Abschnitt 12.3 '
            'und 6.2 vorsehen.',
            'Löschmittel und Löschwasserrückhaltung mit der Feuerwehr abstimmen '
            '(6.2).',
        ),
        'quelle': 'TRGS 510 Abschnitte 6 und 12',
    },
    'brandschutz': {
        'titel': 'Brandschutz',
        'icon': 'fa-fire-extinguisher',
        'einfuehrung': (
            'Für brennbare Feststoffe und sonstige brandgefährliche Lagergüter '
            'gelten die besonderen Brandschutzmaßnahmen nach Abschnitt 6.'
        ),
        'punkte': (
            'Brandschutzmaßnahmen mit Feuerwehr und Behörden festlegen (6.2).',
            'Geeignete Löschmittel und -einrichtungen bereithalten; '
            'Löschwasserversorgung sicherstellen (6.2).',
            'Fluchtwege, Ausgänge und Alarmierung nach ASR A2.3 sicherstellen '
            '(6.2, 5.5).',
            'Zündquellen vermeiden; für Tätigkeiten mit Wechselwirkungen ein '
            'Arbeitsfreigabesystem nutzen (6.2).',
            'Lager mit dem Warnzeichen W021 „Warnung vor feuergefährlichen '
            'Stoffen“ kennzeichnen (6.2).',
        ),
        'quelle': 'TRGS 510 Abschnitt 6 – Besondere Brandschutzmaßnahmen',
    },
    'oxidierend': {
        'titel': 'Oxidierende Stoffe',
        'icon': 'fa-burst',
        'einfuehrung': (
            'Für oxidierende Flüssigkeiten und Feststoffe gelten zusätzlich die '
            'Anforderungen nach Abschnitt 9.'
        ),
        'punkte': (
            'Keine brennbaren Materialien im selben Lagerabschnitt (auch '
            'Erläuterung 5 zu Tabelle 12).',
            'Lagerabschnitt feuerbeständig abtrennen; H271-Stoffe in '
            'eingeschossigen Lagerbereichen lagern (9.2).',
            'Keine Fahrzeuge oder Geräte mit Verbrennungsmotor im Lagerraum '
            'abstellen (9.2).',
            'Im Freien Mindestabstände einhalten: 10 m bei H271, 5 m bei '
            'H272 (9.2).',
            'Löschmittel und Brandschutz mit der Feuerwehr abstimmen.',
        ),
        'quelle': ('TRGS 510 Abschnitt 9 – Lagerung oxidierender Flüssigkeiten '
                   'und Feststoffe'),
    },
    'akut_toxisch': {
        'titel': 'Akut toxische Stoffe',
        'icon': 'fa-skull-crossbones',
        'einfuehrung': (
            'Für akut toxische Stoffe gelten zusätzlich die Anforderungen nach '
            'Abschnitt 8.'
        ),
        'punkte': (
            'Lagerabschnitt feuerbeständig abtrennen; bei mehr als 1.600 m² '
            'zusätzlich Brandwände (8.2).',
            'Automatische Brandmeldeanlage je nach Menge vorsehen (z. B. mehr '
            'als 20 t je Lagerabschnitt; 8.2).',
            'Fluchtwege kurz halten; bei Kat. 1/2 möglichst höchstens 20 m (8.2).',
            'Alarmierungseinrichtungen für Lager ab 800 m² vorsehen (8.2).',
            'Zugang beschränken, Unterweisung, PSA und Erste Hilfe nach '
            'Abschnitt 5 sicherstellen.',
        ),
        'quelle': ('TRGS 510 Abschnitt 8 – Lagerung akut toxischer '
                   'Gefahrstoffe'),
    },
    'cmr': {
        'titel': 'CMR- und zielorgantoxische Stoffe',
        'icon': 'fa-dna',
        'einfuehrung': (
            'Für CMR- und zielorgantoxische Stoffe gelten zusätzlich die '
            'Anforderungen nach Abschnitt 7.'
        ),
        'punkte': (
            'Lagerraum mindestens feuerhemmend von angrenzenden Räumen '
            'abtrennen (7.2).',
            'Keine Bodenabläufe, wenn dadurch Personen oder die Umwelt gefährdet '
            'werden können (7.2).',
            'Rückhaltung für Flüssigkeiten: undurchlässig, nichtbrennbar, '
            'mindestens Rauminhalt des größten Behälters (7.3).',
            'Notfallplan für Feuer, Unfall, Betriebsstörung und Leckage '
            'aushängen (7.3).',
            'Zugang beschränken, Unterweisung und Substitutionsprüfung nach '
            'GefStoffV beachten.',
        ),
        'quelle': ('TRGS 510 Abschnitt 7 – Zusätzliche Maßnahmen für spezielle '
                   'Gefahrstoffe'),
    },
    'gase': {
        'titel': 'Gase unter Druck',
        'icon': 'fa-gas-pump',
        'einfuehrung': (
            'Für Gase unter Druck gelten zusätzlich die Anforderungen nach '
            'Abschnitt 10.'
        ),
        'punkte': (
            'Druckgasbehälter gegen Umfallen und Herabfallen sichern; Ventile '
            'mit Schutzeinrichtung schützen (10.2).',
            'Flüssiggasflaschen stehend lagern; äußere Wärme über 65 °C '
            'vermeiden (10.2).',
            'Im Lager nicht umfüllen oder instand setzen; dafür besondere Räume '
            'bereitstellen (10.2).',
            'Bei H330-Gasen Gaswarneinrichtung und Atemschutz für Flucht und '
            'Rettung vorsehen (10.2, 5.6).',
            'Lagerräume lüften, feuerhemmend abtrennen und mit den vorgesehenen '
            'Warnzeichen kennzeichnen (10.2, 10.3).',
        ),
        'quelle': 'TRGS 510 Abschnitt 10 – Lagerung von Gasen unter Druck',
    },
    'aerosole': {
        'titel': 'Druckgaskartuschen und Aerosole',
        'icon': 'fa-spray-can',
        'einfuehrung': (
            'Für Druckgaskartuschen und Aerosolpackungen gelten zusätzlich die '
            'Anforderungen nach Abschnitt 11.'
        ),
        'punkte': (
            'Lagerräume nicht in Wohngebäuden; feuerbeständig von anderen '
            'Räumen abtrennen (11.2).',
            'Nichtbrennbare Fußböden, ausreichende Lüftung und Explosionsschutz '
            'sicherstellen (11.2).',
            'Brandschutzkonzept ab 500 m² Lagerfläche vorsehen (11.2).',
            'Ohne weitere Maßnahmen höchstens 100 t je Lagerraum; darüber die '
            'Gefährdungsbeurteilung ergänzen (11.2).',
            'Angebrochene Kartuschen in Arbeitsräumen nur im Sicherheitsschrank '
            'lagern (11.2).',
        ),
        'quelle': ('TRGS 510 Abschnitt 11 – Lagerung von Druckgaskartuschen und '
                   'Aerosolpackungen'),
    },
    'spezial': {
        'titel': 'Besondere Gefahrstoffe',
        'icon': 'fa-triangle-exclamation',
        'einfuehrung': (
            'Für selbstzersetzliche, pyrophore, selbsterhitzungsfähige, '
            'wasserreaktive oder desensibilisierte explosive Stoffe sind '
            'Sicherheitsdatenblatt und Gefährdungsbeurteilung maßgeblich; '
            'Abschnitt 7 und ggf. das Sprengstoffrecht sind zu beachten.'
        ),
        'punkte': (
            'Lagerbedingungen nach SDB Abschnitt 7 und 10 prüfen (Temperatur, '
            'Feuchtigkeit, Inertisierung, Wasserausschluss).',
            'Von brennbaren, oxidierenden und wasserreaktiven Stoffen getrennt '
            'halten; Zusammenlagerungstabelle beachten.',
            'Behälter gegen Beschädigung, Wärme und Feuchtigkeit sichern; '
            'Bestände regelmäßig kontrollieren.',
            'Notfallplan und Löschmittel mit der Feuerwehr abstimmen; keine '
            'ungeeigneten Löschmittel einsetzen.',
            'Bei explosiven Stoffen zusätzlich die Vorgaben des Sprengstoffrechts '
            'beachten.',
        ),
        'quelle': 'TRGS 510 Abschnitte 6 und 7; Sicherheitsdatenblatt',
    },
    'gesamt': {
        'titel': 'Gesamtmenge im Brandabschnitt',
        'icon': 'fa-cubes-stacked',
        'einfuehrung': (
            'Die Summe aller Kleinmengen im geprüften Lagerabschnitt '
            'überschreitet 1.500 kg. Die TRGS 510 bezieht die Grenze auf den '
            'Brandabschnitt; liegen mehrere Lagerabschnitte in einem '
            'Brandabschnitt, sind sie zusammen zu betrachten. Damit ist die '
            'Lagerung außerhalb eines Lagers nicht mehr zulässig.'
        ),
        'punkte': (
            'Gesamtbestand im Brandabschnitt reduzieren oder auf mehrere '
            'Lagerabschnitte verteilen.',
            'Lagerung im Lager nach Abschnitt 5 einrichten; die allgemeinen '
            'Maßnahmen gelten.',
            'Zusätzlich die stoffartspezifischen Maßnahmen nach den Abschnitten '
            '7–12 prüfen.',
            'Maximale Lagermengen je Lagerbereich festlegen und dokumentieren.',
        ),
        'quelle': 'TRGS 510 Nr. 1 Abs. 8 und Tabelle 1',
    },
}


def h_codes(h_saetze):
    """H-Satz-Codes aus dem Freitextfeld als Menge ('H225, H319' -> {H225, H319})."""
    if not h_saetze:
        return set()
    return set(H_SATZ_MUSTER.findall(h_saetze))


def menge_in_kg(menge, einheit):
    """Menge in Kilogramm umrechnen.

    Rückgabe: (kg oder None, Hinweis oder None). None heißt "nicht rechenbar" -
    keine Menge erfasst oder eine Einheit ohne Massenbezug (Stück). Solche
    Stoffe gehen nicht in die Summe ein, werden aber als Hinweis geführt, damit
    die Lücke sichtbar bleibt.
    """
    if menge is None or menge == '':
        return None, 'keine Menge erfasst'
    try:
        menge = float(menge)
    except (TypeError, ValueError):
        return None, 'Menge nicht als Zahl lesbar'
    einheit = (einheit or 'kg').strip()
    faktor = MASSEINHEITEN.get(einheit)
    if faktor is None:
        return None, f'Einheit „{einheit}" lässt sich keiner Masse zuordnen'
    return menge * faktor, None


def _passt(regel, h_menge):
    """Prüft eine Regel gegen die H-Satz-Menge eines Stoffes.

    Über die Schnittmenge mit 'h_saetze' hinaus können zwei Bedingungen greifen:
    'bedingung_h' verlangt zusätzlich mindestens einen dieser H-Sätze (trennt
    z. B. akut toxische Gase von toxischen Flüssigkeiten), 'ausschluss_h'
    schließt den Stoff aus, wenn er einen davon trägt (verhindert, dass ein Gas
    zusätzlich an der Zeile für Flüssigkeiten/Feststoffe gemessen wird).
    """
    if not h_menge & set(regel['h_saetze']):
        return False
    bedingung = regel.get('bedingung_h') or ()
    if bedingung and not (h_menge & set(bedingung)):
        return False
    ausschluss = regel.get('ausschluss_h') or ()
    if ausschluss and (h_menge & set(ausschluss)):
        return False
    return True


def _regeln_fuer_stoff(h_menge, lagerklasse):
    """Regeln, die auf einen Stoff zutreffen - H-Sätze zuerst.

    Trifft mindestens eine H-Satz-Regel, gelten diese; die Lagerklasse dient
    nur als Ersatz, wenn die H-Sätze keine Zuordnung erlauben. Das verhindert
    falsche Treffer: ein Stoff der LGK 3 mit H226 soll nicht zusätzlich an der
    20-kg-Regel für H224/H225 gemessen werden.
    """
    h_treffer = [r for r in SCHWELLEN if r['h_saetze'] and _passt(r, h_menge)]
    if h_treffer:
        return h_treffer

    lk = (lagerklasse or '').strip().upper()
    if not lk:
        return []
    return [r for r in SCHWELLEN if r['lgk'] and lk in set(r['lgk'])]


def _befund(regel, treffer):
    """Aus Regel und Trefferliste den Status ableiten.

    'treffer' ist eine Liste von (name, kg). Rückgabe: Befund-Dict, oder None,
    wenn die Kleinmenge eingehalten ist (dann gehört der Abschnitt nicht in die
    Arbeitsliste).
    """
    summe = sum(kg for _, kg in treffer)
    kleinmenge = regel['kleinmenge_kg']
    zusatz = regel['zusatz_ab_kg']

    if zusatz is not None and summe > zusatz:
        status = 'zusatz'
    elif summe > kleinmenge:
        status = 'ueberschritten'
    else:
        return None

    return {
        'gruppe': regel['gruppe'],
        'bezeichnung': regel['bezeichnung'],
        'summe_kg': summe,
        'kleinmenge_kg': kleinmenge,
        'zusatz_ab_kg': zusatz,
        'status': status,
        'stoffnamen': [name for name, _ in treffer],
        'ueberschreitung_kg': summe - kleinmenge,
        'hinweis': regel.get('hinweis'),
        'quelle': regel['quelle'],
        'massnahmen_gruppen': MASSNAHMEN_JE_REGEL.get(regel['gruppe'], ()),
    }


def pruefe_unterbereich(stoffe):
    """Mengenprüfung für einen Lagerabschnitt (Liste von Gefahrstoffen).

    Jeder Stoff wird über seine H-Sätze (ersatzweise Lagerklasse) einer Regel
    zugeordnet; je Regel werden die Massen summiert und mit der Kleinmenge
    verglichen. Zusätzlich wird die Gesamtmenge gegen die Obergrenze für alle
    Kleinmengen eines Brandabschnitts geprüft.

    Rückgabe: Liste von Befunden (Dicts), in denen die Kleinmenge überschritten
    ist. Eingehaltene Gruppen erscheinen nicht - das Ergebnis ist als
    Arbeitsliste gedacht, nicht als vollständige Bilanz.
    """
    nach_regel = {}
    nicht_rechenbar = []
    gesamt_kg = 0.0

    for stoff in stoffe:
        if getattr(stoff, 'is_deleted', False):
            continue
        kg, hinweis = menge_in_kg(getattr(stoff, 'menge', None),
                                  getattr(stoff, 'mengeneinheit', None))
        if kg is None:
            nicht_rechenbar.append(getattr(stoff, 'name', '?'))
            continue
        gesamt_kg += kg
        for regel in _regeln_fuer_stoff(h_codes(getattr(stoff, 'h_saetze', None)),
                                        getattr(stoff, 'lagerklasse', None)):
            nach_regel.setdefault(regel['gruppe'], (regel, []))[1].append(
                (getattr(stoff, 'name', '?'), kg))

    befunde = []
    for _, (regel, treffer) in sorted(nach_regel.items()):
        befund = _befund(regel, treffer)
        if befund:
            befunde.append(befund)

    if gesamt_kg > GESAMT_KLEINMENGEN_KG:
        befunde.append({
            'gruppe': 'gesamt',
            'bezeichnung': 'Gesamtmenge aller Kleinmengen im Lagerabschnitt',
            'summe_kg': gesamt_kg,
            'kleinmenge_kg': GESAMT_KLEINMENGEN_KG,
            'zusatz_ab_kg': None,
            'status': 'gesamt',
            'stoffnamen': [],
            'ueberschreitung_kg': gesamt_kg - GESAMT_KLEINMENGEN_KG,
            'hinweis': None,
            'quelle': 'TRGS 510 Nr. 1 Abs. 8 und Tabelle 1 '
                      '(Summe aller Kleinmengen > 1.500 kg je Brandabschnitt)',
            'massnahmen_gruppen': ('gesamt',),
        })

    for befund in befunde:
        befund['ohne_menge'] = nicht_rechenbar
    return befunde


def alle_befunde(stoffe):
    """Befunde für alle Lagerabschnitte.

    'stoffe' ist eine Liste von Gefahrstoffen (Objekte mit den Feldern menge,
    mengeneinheit, h_saetze, lagerklasse, unterbereich_id und name). Stoffe
    ohne Standort werden übersprungen - ohne Lagerabschnitt gibt es keine
    Summe.

    Rückgabe: Liste von Befunden, jeder mit 'unterbereich_id'. Dringlichste
    zuerst: erreichte Zusatzschwellen vor reinen Kleinmengen-Überschreitungen,
    innerhalb dessen die größte Überschreitung vorn.
    """
    je_abschnitt = {}
    for stoff in stoffe:
        ub_id = getattr(stoff, 'unterbereich_id', None)
        if ub_id is None:
            continue
        je_abschnitt.setdefault(ub_id, []).append(stoff)

    befunde = []
    for ub_id, abschnitt_stoffe in je_abschnitt.items():
        for befund in pruefe_unterbereich(abschnitt_stoffe):
            befund['unterbereich_id'] = ub_id
            befunde.append(befund)

    rang = {'zusatz': 0, 'gesamt': 1, 'ueberschritten': 2}
    befunde.sort(key=lambda b: (
        rang.get(b['status'], 9),
        -b['ueberschreitung_kg'],
        b['bezeichnung'],
    ))
    return befunde


def stoffe_ohne_menge(stoffe):
    """Stoffe im Zugriffsbereich, die in keine Mengensumme eingehen können.

    Nur die Zahl für den Kopfbereich: 'Stück'-Stoffe und Stoffe ohne Menge
    fehlen in jeder Summe, ohne dass das in der Liste sichtbar wäre.
    """
    anzahl = 0
    for stoff in stoffe:
        if getattr(stoff, 'is_deleted', False):
            continue
        kg, _ = menge_in_kg(getattr(stoff, 'menge', None),
                            getattr(stoff, 'mengeneinheit', None))
        if kg is None:
            anzahl += 1
    return anzahl
