"""Zusammenlagerung nach TRGS 510.

Quelle
------
TRGS 510 "Lagerung von Gefahrstoffen in ortsbeweglichen Behältern",
Ausgabe Dezember 2020, Fassung 16.02.2021, Abschnitt 13.3, Tabelle 12
(Seite 42) und Erläuterungen 1-8 (Seiten 42-44). Abgeglichen am 08.12.2026
gegen die amtliche PDF-Fassung der BAuA.

Die Tabelle enthält 24 Lagerklassen. Die TRGS führt zusätzlich eine
zusammengefasste Spalte "10-13"; diese App kennt die Einzelklassen 10, 11,
12 und 13 (siehe die Auswahlliste im Stoffformular) und nutzt deshalb die
optionalen Einzelspalten der TRGS ("10*", "11*", "12*", "13*"). Für eine
einzelne Klasse sind beide Wege gleichwertig; für 10, 11, 12 und 13
unterscheiden sie sich.

Werte der Matrix
----------------
    '+'      Zusammenlagerung erlaubt
    '-'      Separatlagerung erforderlich (unterschiedliche Lagerabschnitte
             mit mindestens 90 min Feuerwiderstand)
    '1'-'8'  eingeschränkt erlaubt; die Erläuterung mit dieser Nummer gilt

Was dieses Modul nicht leistet
------------------------------
* Es bewertet das Lagerklassenpaar, nicht die Verträglichkeit jedes
  konkreten Produktpaars. Sicherheitsdatenblatt (Abschnitte 7 und 10),
  H-/EUH-/P-Sätze und die Gefährdungsbeurteilung bleiben maßgeblich.
* Die Bedingungen der Erläuterungen 2-8 (Gebindezahlen, Brandmelde- und
  Löschanlagen, Feuerwehr-Eintreffzeit, brennbare Materialien) kann die App
  nicht prüfen. Sie nennt sie, behauptet aber keine Einhaltung.
* Die Matrix gilt für ortsbewegliche Behälter. Sie ist eine Arbeitshilfe und
  kein Ersatz für die Gefährdungsbeurteilung.
"""

QUELLE = ('TRGS 510, Abschnitt 13.3, Tabelle 12 – Ausgabe Dezember 2020, '
          'Fassung 16.02.2021')

LAGERKLASSEN = (
    '1', '2A', '2B', '3', '4.1A', '4.1B', '4.2', '4.3',
    '5.1A', '5.1B', '5.1C', '5.2',
    '6.1A', '6.1B', '6.1C', '6.1D', '6.2', '7',
    '8A', '8B', '10', '11', '12', '13',
)

# Zeilen in der Reihenfolge von LAGERKLASSEN; die erste Spalte jeder Zeile ist
# die Zeilenklasse, danach folgen die 24 Spaltenwerte in derselben Reihenfolge.
# '-' = Separatlagerung, '+' = erlaubt, '1'-'8' = eingeschränkt erlaubt.
# Die drei leeren Zellen der PDF-Extraktion (5.1B/4.1A, 6.1C/5.1A, 6.1D/5.1A)
# wurden über die Symmetrie der Tabelle ergänzt; ein Test prüft das.
MATRIX = (
    ('1', '1', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-'),
    ('2A', '-', '3', '2', '-', '-', '-', '-', '-', '-', '-', '1', '-', '-', '-', '-', '-', '-', '-', '2', '+', '-', '2', '+', '+'),
    ('2B', '-', '2', '+', '+', '-', '-', '-', '-', '-', '-', '1', '-', '+', '+', '+', '+', '-', '-', '+', '+', '+', '+', '+', '+'),
    ('3', '-', '-', '+', '+', '-', '-', '-', '-', '-', '4', '-', '-', '+', '-', '+', '6', '-', '-', '+', '+', '+', '5', '+', '+'),
    ('4.1A', '-', '-', '-', '-', '1', '1', '-', '-', '-', '-', '-', '1', '-', '-', '-', '-', '-', '-', '1', '1', '1', '1', '1', '1'),
    ('4.1B', '-', '-', '-', '-', '1', '+', '6', '6', '-', '4', '-', '1', '8', '-', '+', '6', '-', '-', '+', '+', '+', '+', '+', '+'),
    ('4.2', '-', '-', '-', '-', '-', '6', '+', '6', '-', '-', '-', '-', '-', '-', '6', '6', '-', '-', '6', '6', '6', '6', '+', '+'),
    ('4.3', '-', '-', '-', '-', '-', '6', '6', '+', '-', '-', '-', '-', '-', '-', '6', '6', '-', '-', '6', '6', '6', '6', '6', '+'),
    ('5.1A', '-', '-', '-', '-', '-', '-', '-', '-', '+', '+', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '+', '+'),
    ('5.1B', '-', '-', '-', '4', '-', '4', '-', '-', '+', '+', '1', '-', '4', '4', '6', '6', '-', '-', '7', '+', '7', '7', '+', '+'),
    ('5.1C', '-', '1', '1', '-', '-', '-', '-', '-', '-', '1', '1', '-', '-', '-', '-', '-', '-', '-', '1', '1', '1', '1', '1', '1'),
    ('5.2', '-', '-', '-', '-', '1', '1', '-', '-', '-', '-', '-', '+', '-', '-', '-', '-', '-', '-', '-', '-', '1', '1', '+', '+'),
    ('6.1A', '-', '-', '+', '+', '-', '8', '-', '-', '-', '4', '-', '-', '+', '+', '+', '+', '-', '-', '+', '+', '+', '5', '+', '+'),
    ('6.1B', '-', '-', '+', '-', '-', '-', '-', '-', '-', '4', '-', '-', '+', '+', '+', '+', '-', '-', '+', '+', '+', '5', '+', '+'),
    ('6.1C', '-', '-', '+', '+', '-', '+', '6', '6', '-', '6', '-', '-', '+', '+', '+', '+', '-', '-', '+', '+', '+', '+', '+', '+'),
    ('6.1D', '-', '-', '+', '6', '-', '6', '6', '6', '-', '6', '-', '-', '+', '+', '+', '+', '-', '-', '+', '+', '+', '+', '+', '+'),
    ('6.2', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '+', '-', '-', '-', '-', '-', '-', '-'),
    ('7', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '1', '-', '-', '-', '-', '-', '-'),
    ('8A', '-', '2', '+', '+', '1', '+', '6', '6', '-', '7', '1', '-', '+', '+', '+', '+', '-', '-', '+', '+', '+', '+', '+', '+'),
    ('8B', '-', '+', '+', '+', '1', '+', '6', '6', '-', '+', '1', '-', '+', '+', '+', '+', '-', '-', '+', '+', '+', '+', '+', '+'),
    ('10', '-', '-', '+', '+', '1', '+', '6', '6', '-', '7', '1', '1', '+', '+', '+', '+', '-', '-', '+', '+', '+', '+', '+', '+'),
    ('11', '-', '2', '+', '5', '1', '+', '6', '6', '-', '7', '1', '1', '5', '5', '+', '+', '-', '-', '+', '+', '+', '+', '+', '+'),
    ('12', '-', '+', '+', '+', '1', '+', '+', '6', '+', '+', '1', '+', '+', '+', '+', '+', '-', '-', '+', '+', '+', '+', '+', '+'),
    ('13', '-', '+', '+', '+', '1', '+', '+', '+', '+', '+', '1', '+', '+', '+', '+', '+', '-', '-', '+', '+', '+', '+', '+', '+'),
)

_INDEX = {klasse: i for i, klasse in enumerate(LAGERKLASSEN)}

# Matrix als Nachschlagewerk für die Vorlage: MATRIX_DICT['3']['5.1B'] == '4'.
MATRIX_DICT = {zeile[0]: dict(zip(LAGERKLASSEN, zeile[1:]))
               for zeile in MATRIX}

ERLAEUTERUNG_TITEL = {
    '1': 'Sondervorschriften',
    '2': 'Druckgasbehälter abtrennen',
    '3': 'Gase im Lagerraum',
    '4': 'Tabelle 13 (Mengen und Brandschutz)',
    '5': 'Keine brennbaren Materialien',
    '6': 'Keine wesentliche Gefährdungserhöhung',
    '7': 'Tabelle 13 und Erläuterung 5',
    '8': 'Tabelle 14 (Mengen und Brandschutz)',
}

ERLAEUTERUNGEN = {
    '1': (
        'Für Gefahrstoffe der folgenden Lagerklassen sind die spezifischen '
        'gesetzlichen Vorschriften mit den darin enthaltenen Anforderungen an '
        'die Zusammenlagerung zu beachten: LGK 1 und LGK 4.1A – 2. SprengV; '
        'LGK 5.1C – GefStoffV Anhang I Nummer 5 sowie TRGS 511; LGK 5.2 – '
        'DGUV Vorschrift 13 (kann auch für selbstzersetzliche Gefahrstoffe '
        'angewendet werden, soweit ohne Zuordnung zu einer Gefahrgruppe '
        'möglich); LGK 7 – AtG, StrlSchG und StrlSchV.'
    ),
    '2': (
        'Getrenntlagerung in Räumen (statt Separatlagerung) ist zulässig, wenn '
        'a) maximal 50 gefüllte Druckgasbehälter gelagert werden, darunter '
        'nicht mehr als 25 mit akut toxischen Gasen Kat. 3 (H331) oder Kat. 4 '
        '(H332) – nicht Kat. 1 oder 2 (H330) –, entzündbaren Gasen oder '
        'oxidierenden Gasen, und b) die Behälter durch eine mindestens 2 m '
        'hohe Wand aus nichtbrennbaren Baustoffen abgetrennt sind und zwischen '
        'Wand und anderen brennbaren Lagergütern mindestens 5 m Abstand '
        'bestehen.'
    ),
    '3': (
        'Mit verschiedenen Gasen gefüllte Druckgasbehälter dürfen gemeinsam in '
        'einem Lagerraum gelagert werden, wenn entzündbare, oxidierende und '
        'akut toxische Gase Kat. 3 (H331) zusammen höchstens 150 '
        'Druckgasbehälter oder 15 Druckfässer umfassen; inerte Gase sind '
        'unbegrenzt zulässig. Zusätzlich sind höchstens 15 Druckgasbehälter '
        'oder ein Druckfass mit akut toxischen Gasen Kat. 1 und 2 (H330) '
        'zulässig; größere Mengen sind separat zu lagern. Zwischen '
        'entzündbaren und oxidierenden Behältern ist ein Abstand von '
        'mindestens 2 m einzuhalten. Für die Lagerung im Freien bestehen '
        'keine Einschränkungen.'
    ),
    '4': (
        'Zusammenlagerung darf unter den Bedingungen nach Tabelle 13 erfolgen: '
        'bis 1 t keine Einschränkungen; bis 20 t in Gebäuden eine automatische '
        'Feuerlöschanlage oder eine automatische Brandmeldeanlage in '
        'Verbindung mit einer nicht automatischen Feuerlöschanlage und einer '
        'anerkannten Werkfeuerwehr.'
    ),
    '5': (
        'Im selben Lagerabschnitt dürfen Materialien, die ihrer Art und Menge '
        'nach zur Entstehung oder schnellen Ausbreitung von Bränden beitragen '
        'können – z. B. Papier, Textilien, Holz, Holzwolle, Kartonagen, Folien '
        'oder brennbare Verpackungsfüllstoffe –, nicht gelagert werden, sofern '
        'sie nicht für Lagerung und Transport eine Einheit mit den '
        'ortsbeweglichen Behältern bilden.'
    ),
    '6': (
        'Die Gefahrstoffe dürfen mit Gefahrstoffen anderer Lagerklassen, denen '
        'in Tabelle 12 die Nr. 6 zugeordnet ist, und mit anderen Materialien '
        'nur zusammen gelagert werden, wenn dadurch eine wesentliche '
        'Gefährdungserhöhung nicht eintreten kann. Eine wesentliche '
        'Gefährdungserhöhung kann durch eine Getrenntlagerung vermieden werden.'
    ),
    '7': (
        'Zusammenlagerung mit brennbaren Lagergütern darf unter den '
        'Bedingungen nach Tabelle 13 und Erläuterung Nr. 5 erfolgen.'
    ),
    '8': (
        'Zusammenlagerung darf unter den Bedingungen nach Tabelle 14 erfolgen: '
        'bis 10 t keine Einschränkungen; bis 20 t in Gebäuden eine automatische '
        'Brandmeldeanlage, im Freien eine automatische Brandmeldeanlage oder '
        'stündliche Kontrollen mit Brandmeldemöglichkeit; bis 50 t eine '
        'automatische Brandmeldeanlage und Eintreffen der Feuerwehr innerhalb '
        'von zehn Minuten; bis 100 t eine automatische Feuerlöschanlage oder '
        'eine automatische Brandmeldeanlage in Verbindung mit einer nicht '
        'automatischen Feuerlöschanlage und einer anerkannten Werkfeuerwehr.'
    ),
}


def normalisiere_lgk(wert):
    """Liefert die kanonische Lagerklasse oder None.

    Akzeptiert Groß-/Kleinschreibung und Leerzeichen ("8a", "4.1 b"). Eine
    unvollständige oder unbekannte Angabe ergibt None: "8" ist nicht eindeutig
    (8A/8B), "4.1" nicht (4.1A/4.1B), "6.1" nicht (6.1A-6.1D), "2" nicht
    (2A/2B), "10-13" ist keine einzelne Klasse. Diese Fälle dürfen nicht als
    "erlaubt" durchgehen - sonst meldet die Prüfung ein falsches "alles in
    Ordnung".
    """
    if wert is None:
        return None
    text = str(wert).strip().upper().replace(' ', '')
    if not text:
        return None
    return text if text in _INDEX else None


def ist_gueltige_lgk(wert):
    """True, wenn der Wert eine kanonische Lagerklasse ist."""
    return normalisiere_lgk(wert) is not None


def pruefe_zusammenlagerung(lgk1, lgk2):
    """Prüft ein Lagerklassenpaar nach Tabelle 12.

    Rückgabe (Dict):
        status       'zulaessig' | 'auflagen' | 'separat' | 'unbekannt'
        wert         '+', '-', '1'-'8' oder None (unbekannt)
        erlaeuterung '1'-'8' bei Auflagen, sonst None
        text         Begründung bzw. Handlungshinweis
        klasse_a     kanonische Klasse oder None
        klasse_b     kanonische Klasse oder None
    """
    klasse_a = normalisiere_lgk(lgk1)
    klasse_b = normalisiere_lgk(lgk2)

    if klasse_a is None or klasse_b is None:
        fehlend = []
        for original, kanonisch in ((lgk1, klasse_a), (lgk2, klasse_b)):
            if kanonisch is None:
                roh = str(original).strip() if original is not None else ''
                fehlend.append(f'„{roh}“' if roh else 'leer')
        return {
            'status': 'unbekannt',
            'wert': None,
            'erlaeuterung': None,
            'text': ('Lagerklasse nicht eindeutig: ' + ', '.join(fehlend) +
                     '. Bitte die vollständige Klasse nach TRGS 510 angeben '
                     '(z. B. „8A“ oder „8B“ statt „8“).'),
            'klasse_a': klasse_a,
            'klasse_b': klasse_b,
        }

    wert = MATRIX_DICT[klasse_a][klasse_b]
    if wert == '+':
        status = 'zulaessig'
        erlaeuterung = None
        text = 'Zusammenlagerung erlaubt.'
    elif wert == '-':
        status = 'separat'
        erlaeuterung = None
        text = ('Separatlagerung erforderlich: unterschiedliche Lagerabschnitte '
                'mit mindestens 90 min Feuerwiderstand.')
    else:
        status = 'auflagen'
        erlaeuterung = wert
        text = ERLAEUTERUNGEN[wert]

    return {
        'status': status,
        'wert': wert,
        'erlaeuterung': erlaeuterung,
        'text': text,
        'klasse_a': klasse_a,
        'klasse_b': klasse_b,
    }


def check_zusammenlagerung(lgk1, lgk2):
    """Schmale Fassung für die bestehenden Aufrufer: (erlaubt, Meldung).

    Nur Separatlagerung und nicht prüfbare Klassen gelten als Konflikt.
    "Auflagen" ist eine Zusammenlagerung, die unter Bedingungen erlaubt ist -
    sie erscheint auf der Zusammenlagerungsseite, nicht als Verbotssymbol in
    der Übersicht.
    """
    ergebnis = pruefe_zusammenlagerung(lgk1, lgk2)
    if ergebnis['status'] in ('separat', 'unbekannt'):
        return False, ergebnis['text']
    return True, ''


def pruefe_lagerabschnitt(stoffe):
    """Prüft alle Stoffe eines Lagerabschnitts paarweise nach Tabelle 12.

    'stoffe' sind Objekte mit mindestens name und lagerklasse. Stoffe ohne
    Lagerklasse und Stoffe mit unvollständiger Angabe werden nicht stillschweigend
    übergangen, sondern getrennt ausgewiesen.

    Rückgabe (Dict):
        befunde             alle geprüften Klassenkombinationen (auch zulässige)
        relevant            nur 'separat' und 'auflagen' (Arbeitsliste)
        zaehler             Anzahl je Status
        ohne_lagerklasse    Namen ohne Angabe
        unklare_lagerklasse [{'name', 'lagerklasse'}] mit unvollständiger Angabe
        klassen             vorhandene kanonische Klassen in Tabellenreihenfolge
        nicht_pruefbar      Anzahl der Stoffe, die nicht in die Prüfung eingehen
    """
    gruppen = {}
    ohne = []
    unklar = []

    for stoff in stoffe:
        if getattr(stoff, 'is_deleted', False):
            continue
        name = getattr(stoff, 'name', '?')
        roh = getattr(stoff, 'lagerklasse', None)
        klasse = normalisiere_lgk(roh)
        if klasse is None:
            roh_text = str(roh).strip() if roh is not None else ''
            if roh_text:
                unklar.append({'name': name, 'lagerklasse': roh_text})
            else:
                ohne.append(name)
            continue
        gruppen.setdefault(klasse, []).append(name)

    klassen = [k for k in LAGERKLASSEN if k in gruppen]
    befunde = []
    for i, klasse_a in enumerate(klassen):
        for klasse_b in klassen[i:]:
            # Eine Klasse mit nur einem Stoff hat kein Partnerpaar. Die
            # Diagonalwerte der Tabelle sind trotzdem relevant, sobald zwei
            # Stoffe derselben Klasse im Abschnitt stehen (z. B. zwei Gase).
            if klasse_a == klasse_b and len(gruppen[klasse_a]) < 2:
                continue
            ergebnis = pruefe_zusammenlagerung(klasse_a, klasse_b)
            if klasse_a == klasse_b:
                namen = list(gruppen[klasse_a])
            else:
                namen = list(gruppen[klasse_a]) + list(gruppen[klasse_b])
            ergebnis['stoffnamen'] = namen
            befunde.append(ergebnis)

    rang = {'separat': 0, 'auflagen': 1, 'zulaessig': 2}
    befunde.sort(key=lambda e: (
        rang.get(e['status'], 9),
        _INDEX[e['klasse_a']],
        _INDEX[e['klasse_b']],
    ))

    zaehler = {status: sum(1 for e in befunde if e['status'] == status)
               for status in rang}

    return {
        'befunde': befunde,
        'relevant': [e for e in befunde
                     if e['status'] in ('separat', 'auflagen')],
        'zaehler': zaehler,
        'ohne_lagerklasse': ohne,
        'unklare_lagerklasse': unklar,
        'klassen': klassen,
        'nicht_pruefbar': len(ohne) + len(unklar),
    }
