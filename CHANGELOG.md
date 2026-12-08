# Changelog

Alle nennenswerten Änderungen an diesem Projekt werden in dieser Datei dokumentiert.

### v3.51 – Zusammenlagerung nach TRGS 510 (Dezember 2026, APP_VERSION 2.6.7)

* **Neu: Seite _Zusammenlagerung (TRGS 510)_** als zweite Registerkarte neben
  den Mengenschwellen – kein zusätzlicher Navigationspunkt, weil die Leiste an
  der Breitengrenze ist. Beide Seiten prüfen dieselbe Ebene, den
  **Lagerabschnitt** (Unterbereich des Standorts).
* **Vollständige Tabelle 12** aus TRGS 510, Abschnitt 13.3 (Ausgabe Dezember
  2020, Fassung 16.02.2021): 24 Lagerklassen, Werte `+` (erlaubt), `−`
  (Separatlagerung) und `1`–`8` (Auflagen), dazu die Erläuterungen 1–8 im
  Volltext. Die Matrix wurde am 08.12.2026 aus der amtlichen BAuA-PDF
  extrahiert, auf Symmetrie geprüft und mit bekannten Zellen abgesichert.
* **Die alte vereinfachte Matrix ist ersetzt.** Sie war im Modul selbst als
  „vereinfacht" gekennzeichnet und meldete u. a. LGK 3/5.1B und LGK 8A/8B/4.2
  fälschlich als verboten; beides sind Auflagen (Erläuterung 4 bzw. 6). Die
  Übersicht und die Detailseite markieren jetzt nur noch echte
  Separatlagerungen (und nicht prüfbare Lagerklassen).
* **Prüfung je Lagerabschnitt:** Paare werden nach Lagerklassenkombination
  gruppiert (nicht je Stoffpaar), mit betroffenen Stoffen, Status und
  Erläuterung. Zwei Stoffe derselben Klasse nutzen den Diagonalwert der
  Tabelle (z. B. zwei Gase: Erläuterung 3).
* **Nicht prüfbare Angaben werden ausgewiesen**, nicht stillschweigend
  übergangen: Stoffe ohne Lagerklasse und unvollständige Angaben wie „8"
  stehen als Warnung auf der Seite. Die Matrix bewertet das Klassenpaar, nicht
  die Produktverträglichkeit; Tabellen 13/14 (Brandmelde- und Löschanlagen)
  nennt sie nur.
* **Lagerklassen-Validierung beim Anlegen und Bearbeiten:** Nur die 24
  kanonischen Klassen werden gespeichert. Kleinschreibung und Leerzeichen
  werden normalisiert („8a" → „8A"); unvollständige Angaben („8", „4.1",
  „6.1", „2", „10-13") werden mit einer Meldung abgelehnt. Vorher galt ein
  unbekannter Wert in der Prüfung als „erlaubt".
* **Rollen:** Die Seite ist für alle angemeldeten Rollen lesbar; die
  Standortauswahl folgt derselben Berechtigungsgrenze wie die Übersicht.
* **Keine Migration, keine neue Tabelle.** Die Matrix ist statische Fachlogik
  in `trgs510.py`; die Mengen kommen aus `mengenschwellen.py`.
* **APP_VERSION 2.6.7**, weil `style.css` die Registerzeile und die
  Matrixdarstellung ergänzt.
* **438 Tests grün**, davon 15 neu in `test_zusammenlagerung.py` (Matrix,
  Auswertung, Seite, Berechtigung, Validierung).

### v3.50 – Inventur aus der Gefahrstoff-Übersicht erreichbar (Dezember 2026, APP_VERSION 2.6.6)

* **Neu: Der Knopf _Inventur_ in der Standortansicht.** Die Schnell-Inventur hing
  bisher nur an der Stoffzahl in der Standortverwaltung und an der Fristenliste;
  im Alltag war sie dort kaum zu finden. In der Kopfzeile der
  Gefahrstoff-Übersicht steht jetzt neben Import und _Neuer Gefahrstoff_ ein
  eigener Knopf für den angezeigten Standort.
* **Der Rückweg führt dorthin, wo man herkam.** Die Route nimmt dafür
  `?zurueck=standort` an; „Zurück", „Abbrechen" und das Speichern landen wieder
  in der Standortansicht. Ohne die Angabe bleibt der bisherige Weg in die
  Standortverwaltung — der Einstieg über die Stoffzahl ändert sich nicht.
* **Keine offene Weiterleitung:** Beide Ziele werden serverseitig aus dem
  geprüften Unterbereich gebaut. Ein unbekannter Wert im Request fällt auf die
  Standortverwaltung zurück.
* **Nur für schreibberechtigte Rollen.** Leser sehen den Knopf nicht, statt in
  die Fehlermeldung der Inventurroute zu laufen.
* Kein Eintrag in der Navigationsleiste: die ist laut `base.html` an der
  Breitengrenze. Kein Eingriff in `style.css` oder Skripte, daher bleibt
  APP_VERSION unverändert.
* **423 Tests grün**, davon 6 neu: zwei in `test_standort_ansicht.py`
  (Knopf vorhanden bzw. für Leser unsichtbar) und vier in `test_inventur.py`
  für den Rückweg in beide Richtungen und den Umgang mit fremden Zielen.

### v3.49 – DOM-XSS-Prüfung der Skripte (November 2026, APP_VERSION 2.6.6)

* **Geprüft:** `static/autofill.js`, `hp_modal.js`, `mengenschwellen_vorschau.js`,
  `sdb_import.js` und die Inline-Skripte der Vorlagen — Quellen und Senken, jede Fundstelle mit
  ihrer Herkunft. Ergebnis als Abschnitt 8 im Sicherheitsbericht.
* **Ein latenter Befund, behoben:** `hp_modal.js` baute den H-Satz-Katalog per Template in
  `innerHTML`. Die Werte stammen aus der mitgelieferten `static/hp_data.json` und sind heute
  nicht beeinflussbar — sobald der Katalog aber einmal aus der Anwendung kommt (eigene Sätze,
  Import), wäre es eine echte Lücke. Jetzt: `<strong>`-Element mit `textContent`, Text als
  Textknoten.
* **Ohne Befund:** Wikidata-Namen, Dateinamen aus dem Upload und der Katalog nutzen
  `textContent`; kein `eval`, `new Function`, `document.write` oder `insertAdjacentHTML`;
  `setAttribute` nur mit festen Werten; das Kachel-Fragment ist serverseitig escaped.
* **Neuer Regressionstest** `test_dom_xss.py`: kein `innerHTML` mit `${…}` in `static/*.js`,
  keine der Ausführungsflächen, und die drei Skripte mit fremden Daten bleiben bei
  `textContent`. Gegen die alte Zeile gegengeprüft — der Test schlägt dort an.
* **APP_VERSION 2.6.6**, weil `hp_modal.js` am Cache-Buster hängt.
* Gesamtstand **417 Tests**.

### v3.48 – Gelöschte Gefahrstoffe wiederherstellen (November 2026, APP_VERSION 2.6.5)

* **Neu: Wiederherstellen aus der Systemhistorie.** Das Löschen setzt seit jeher nur
  `is_deleted` — der Datensatz blieb also liegen, war über die Oberfläche aber
  unerreichbar (TOM, R-8). Neben dem Eintrag eines gelöschten Gefahrstoffs steht jetzt
  ein Knopf **Wiederherstellen**, der `is_deleted` und `deleted_at` zurücksetzt.
  Der Stoff ist danach wieder sichtbar, an seinem bisherigen Standort.
* **Nur Administratoren.** Wer schreiben darf, darf löschen; das Rückgängigmachen
  bleibt der Verwaltung. Moderator und Benutzer bekommen eine Meldung, der Datensatz
  bleibt gelöscht. Die Route ist POST und damit CSRF-geschützt wie jede andere.
* **Die Historie bleibt ehrlich:** Der Löschvorgang bleibt stehen, die
  Wiederherstellung schreibt einen eigenen Eintrag (`RESTORE`) — keine stille
  Rücknahme. Ohne das ließe sich später nicht mehr sagen, dass gelöscht wurde.
* **Der Knopf erscheint nur, wo es etwas zu holen gibt:** Die Historie prüft einmal
  gegen die gelöschten Datensätze; für bereits wiederhergestellte oder endgültig
  entfernte Stoffe steht kein Knopf. Ein Knopf ins Leere wäre ein Versprechen ohne
  Deckung.
* **Neue CSS-Klasse `.form-inline`** für das Ein-Knopf-Formular in der Tabellenzelle —
  deshalb **APP_VERSION 2.6.5** (Cache-Buster).
* Test: neu `test_wiederherstellen.py` (6 Tests: Anmeldepflicht, Wiederherstellen durch
  den Administrator, verweigerte Rolle, unberührter nicht gelöschter Stoff, 404 bei
  unbekannter ID, Knopf erscheint und verschwindet). Gesamtstand **414**.

### v3.47 – Gedrucktes Gesamtverzeichnis (November 2026, APP_VERSION 2.6.4)

* **Neu `/verzeichnis/druck`**: das vollständige Gefahrstoffverzeichnis auf Papier — Titel und
  **Inhaltsverzeichnis** mit Stoffzahl je Standort auf Seite 1, danach **je Standort eine eigene
  Seite** mit Kopfzeile (Q6/Q12 der Spec). Damit lässt sich das Verzeichnis lagerabschnittsweise
  abheften, ohne dass die Zuordnung beim Umblättern verloren geht.
* **Gedruckt wird nur, was das Konto sehen darf** — dieselbe Grenze `get_gefahrstoff_query()`.
  Für den Administrator ist das das vollständige Verzeichnis, für einen Benutzer seine Bereiche.
* **Sortierung:** Standorte nach Bereich und Name, innerhalb eines Standorts die Stoffe nach
  Namen über die Unter-Standorte hinweg. Der Unter-Standort steht je Zeile dabei, wenn er nicht
  die Gruppe selbst ist; `Lagerort` ebenso.
* **Leere Standorte fehlen nicht stillschweigend**, sie stehen mit „keine Gefahrstoffe
  eingetragen" im Verzeichnis — ein Verzeichnis, das einen Standort verschweigt, ist keines.
* Spalten wie in der Schrank-Druckansicht: Name, CAS-Nr., Menge, LGK, GHS-Kennzeichnung.
* Einstieg über den Knopf „Verzeichnis drucken" auf der Auswahlseite.
* Test: neu `test_verzeichnis_druck.py` (6 Tests: Anmeldung, Berechtigungsgrenze, leerer
  Standort, Inhaltsverzeichnis und Umbruch je Standort, Sortierung, Admin sieht alles).
  Gesamtstand **408**.
* **Damit ist die Spec `SPEC-uebersicht-standort.md` vollständig umgesetzt.**

### v3.46 – Stoffsuche über alle Standorte (November 2026, APP_VERSION 2.6.4)

* **Neu `/suche`**: durchsucht Name, CAS-, EG-Nummer und H-Sätze in allen Standorten, die
  der Benutzer sehen darf. Bisher filterte die Livesuche nur die Zeilen, die gerade im DOM
  standen — mit standortbezogenen Ansichten hätte „wo liegt Aceton" damit nicht mehr
  funktioniert.
* **Die Berechtigungsgrenze ist dieselbe** wie überall (`get_gefahrstoff_query()`); ein
  fremder Bereich erscheint nicht im Ergebnis. Die Standortspalte ist auf die
  Standortansicht verlinkt.
* **Groß-/Kleinschreibung mit Umlauten:** gefiltert wird in Python über `casefold()`, nicht
  per SQL-`LIKE` — SQLite vergleicht nur ASCII ohne Rücksicht auf die Schreibweise, „äth"
  hätte „Äthanol" sonst nicht gefunden. Gelesen werden dafür nur vier Textspalten; die
  Objekte lädt erst die Trefferliste.
* **Treffer gedeckelt** auf `SUCHERGEBNISSE_MAX` (200), die Gesamtzahl wird trotzdem
  gemeldet („5 Treffer, die ersten 2 werden gezeigt"). Eine breite Suche würde sonst wieder
  tausende Zeilen rendern — genau der Fall, den v3.45 abgeschafft hat.
* **Messung, 3.000 Stoffe, serverseitig:** `q=Aceton` **89 ms**, `q=H226` (1.000 Treffer,
  gedeckelt) **138 ms**, breite Suche `q=e` **91 ms**. Messlatte der Spec war 500 ms.
  Zum Vergleich: `/standort/<id>` mit 3.000 Stoffen 190 ms.
* Einstieg ohne neuen Navigationseintrag (die Leiste ist an der Breitengrenze): Knopf
  „Stoff suchen" auf der Auswahlseite und Link „in allen Standorten suchen" im Kopf der
  Standortansicht.
* Test: neu `test_suche.py` (8 Tests: Berechtigungsgrenze, CAS, H-Satz, Umlaut-Schreibweise,
  leere Suche, Deckel). Gesamtstand **402**.
* Noch offen aus der Spec: die Druckroute `/verzeichnis/druck`.

### v3.45 – Übersicht nach Standort (November 2026, APP_VERSION 2.6.4)

* **Die Übersicht zeigt einen Standort, nicht mehr das ganze Verzeichnis.** Neu ist
  `/standort/<id>`; gerendert wird der Standort samt seiner Unter-Standorte. Grund und
  Abwägung stehen in `docs/specs/SPEC-uebersicht-standort.md`: Bei über 3.000 Stoffen
  insgesamt, verteilt auf Standorte, ist die Gesamtliste die einzige teure Ansicht — und
  der Administrator war der einzige, der sie überhaupt zu sehen bekam.
* **`/` führt hinein**: genau ein Bereich mit genau einem Standort geht direkt auf, sonst
  die zuletzt gewählte Ansicht aus der Sitzung, sonst die Auswahl. Kein Cookie.
* **Neu `/standorte`**: flache Liste der sichtbaren Standorte, nach Bereich gruppiert,
  mit Stoffzahl (inklusive Unter-Standorten) und Marke bei einer Mengenschwellen-
  Überschreitung nach TRGS 510. Der Überblick, den die Liste nicht mehr tragen muss.
* **Alte Adressen bleiben gültig**: `?unterbereich_id=` leitet auf `/standort/<id>`, `?bereich_id=`
  auf die gefilterte Auswahl. Auch gedruckte QR-Etiketten und Lesezeichen laufen weiter.
* **Der Bereich ist nur noch Gliederung**, kein eigenes Ziel; die Seitenleiste führt zu den
  Standorten, „Standort wechseln" steht zusätzlich im Kopfbereich.
* **Berechtigung unverändert**: `darf_unterbereich()` zieht dieselbe Grenze wie
  `get_gefahrstoff_query()` — ein fremder Standort führt auf die Auswahl, nicht auf Daten.
* Test: neu `test_standort_ansicht.py` (10 Tests: Weiterleitungen, direkter Einstieg,
  Merkregel und ihr Verfall bei Rechteverlust, gesperrter Standort, Teilbaum-Zählung,
  Warnmarke). Gesamtstand **394**.
* Noch offen aus der Spec: globale Suche und die Druckroute `/verzeichnis/druck`.

### v3.44 – Kachelansicht wird nachgeladen (November 2026, APP_VERSION 2.6.4)

* Die Übersicht liefert nur noch die Tabelle. Die Kacheln kommen von **`/index/kacheln`** (`templates/_kacheln.html`), wenn der Umschalter sie zum ersten Mal braucht.
* Die aktuellen Filter (`bereich_id`, `unterbereich_id`) reisen in `data-kacheln-url` mit; nach dem Einsetzen läuft der Suchfilter erneut, eine bereits getippte Suche gilt also weiter.
* Bleibt das Laden aus, schaltet die Ansicht **nicht** um und zeigt einen Hinweis – die Tabelle bleibt stehen, statt dass eine leere Fläche erscheint.
* Gemessen mit 3000 Stoffen: **15,0 → 9,8 MB** HTML, 437 → 365 ms.
* Test: neu `test_kacheln.py` (6 Tests: Fragment ohne Seitenrahmen, Bereichsfilter, fremder Bereich 403, Anmeldung, gesperrte Downloads für die Leser-Rolle). Gesamtstand 384.

### v3.43 – Übersicht skaliert mit der Zahl der Stoffe (November 2026, APP_VERSION 2.6.4)

* **Zusammenlagerung einmal statt je Zeile** (`trgs_warnungen_fuer` in `main.py`): Die Übersicht prüft je Lagerabschnitt über die vorkommenden Lagerklassen statt je Stoffpaar; `Gefahrstoff.trgs_warnings` bleibt für die Detailseite. Gemessen mit 3000 Stoffen: **2,9 s → 0,44 s**, 3057 → 38 SQL-Abfragen.
* **`standort_text()` wird in `fristen_liste` und `mengenschwellen_liste` je Aufruf zwischengespeichert.** Die Sitzung hält Objekte nur schwach fest, deshalb wurde derselbe Unterbereich je Stoff neu geladen (1000 Abfragen für 10 Standorte). `/fristen` bei 3000 Stoffen: **871 → 160 ms**, 6065 → 45 Abfragen.
* **Test:** neu `test_trgs_warnungen.py` (6 Tests), darunter die Gegenprobe der Listenberechnung gegen die Eigenschaft je Stoff. Gesamtstand 378.
* **Bekannt, nicht geändert:** Die Übersicht rendert Tabelle **und** Kachelansicht. Bei 3000 Stoffen sind das 15 MB HTML (Instanz mit 671 Stoffen: rund 3,3 MB). Das belastet den Browser, nicht den Server.

### v3.42 – Import toleranter gegenüber fremden Tabellen (November 2026, APP_VERSION 2.6.4)

* **Fremde Beschriftungen werden gedeutet.** Alias-Liste um „Produkt“, „Raum“, „Gebinde-Nummer“ und weitere erweitert; zusätzlich greifen einzelne Wörter einer Beschriftung. Eine Datei mit „Produkt“ statt „Name“ wurde bisher vollständig abgelehnt.
* **Rückfall über den Zellinhalt** (`ergaenze_aus_inhalt`): CAS-Muster, H-/P-Sätze, GHS-Codes und Signalwort werden erkannt, die überzeugendste Textspalte gilt als Stoffname. Tabellen ohne Kopfzeile werden gelesen. Welche Spalte was wurde, steht in der Vorschau unter „Erkannte Spalten“.
* **Blattauswahl:** Alle Blätter werden bewertet, gelesen wird das passendste; die Kopfzeile wird bis Zeile 100 gesucht.
* **Zeilenfehler sind Warnungen:** unbekanntes Piktogramm, unlesbare oder negative Menge, zu langer Name (wird gekürzt). Fehler bleiben nur bei fehlendem Namen und unauflösbarem Standort ohne Ziel.
* **Spalten `CMR` und `Aufgebraucht`:** CMR aus der Quelle erzwingt die Freigabe auch ohne H-Sätze; aufgebrauchte Zeilen werden nicht angelegt.
* **Gebinde statt Duplikate** (`markiere_duplikate`): gleicher Stoff am selben Standort und Lagerort wird zusammengefasst, Mengen gleicher Einheit addiert. Bisher fielen diese Zeilen als „doppelt“ weg.
* Vorschau, Abschlussmeldung und Audit-Log zählen zusammengefasste und aufgebrauchte Zeilen. Gesamtstand 369 Tests.

### v3.41 – Import aus Excel und CSV (November 2026, APP_VERSION 2.6.3)

* **Neu: `/import`** – Gefahrstoffe aus `.xlsx`, `.xlsm` oder `.csv` übernehmen. Zwei Schritte: Vorschau prüfen, dann bestätigen. Grenzen 5 MB und 5000 Zeilen, `.xls` wird abgelehnt.
* **`import_gefahrstoffe.py`** – Datei lesen, Spalten über Aliase erkennen, Zeile prüfen; ohne Flask und SQLAlchemy. Deutsches CSV (Semikolon, cp1252) und eine Kopfzeile unterhalb von Zeile 1 werden erkannt.
* **Standort** über „Bereich"/„Unterbereich" oder eine kombinierte Spalte „Standort". Ohne Angabe gilt der beim Upload gewählte Ziel-Standort, bei der Bestätigung erneut geprüft.
* **Unbekannter Standort ist eine Warnung, kein Fehler** (04.11.2026): Die Zeile landet im Ziel-Standort, die Vorschau zeigt in der Standort-Spalte „statt ‚…‘" und zählt die Fälle in der Zusammenfassung. Ohne gewählten Ziel-Standort bleibt es ein Fehler. Das gilt auch für Bereiche ohne Berechtigung — die Meldung verrät deren Existenz nicht.
* **Duplikate** am selben Standort: überspringen (Standard) oder nur leere Felder füllen. Vorhandene Werte werden nie überschrieben; derselbe Stoff an einem zweiten Standort gilt nicht als Duplikat.
* **CMR-Stoffe** aus dem Import warten auf Freigabe; ergänzt der Import H-Sätze, die einen vorhandenen Stoff zum CMR-Stoff machen, fällt er auf „wartet" zurück.
* **Vorlage** unter `/import/vorlage` (`.xlsx`, zweites Blatt mit Hinweisen). Piktogramme und Signalwort werden aus den H-Sätzen abgeleitet, wenn sie fehlen.
* **Zwischenstand** als JSON unter `APP_DATA_DIR/_import/` (Zufallstoken, an die Benutzer-ID gebunden, nach 60 Minuten gelöscht).
* **Excel-Export** um `Bereich`, `Unterbereich`, `Menge (Zahl)` und `Einheit` erweitert – Export und Import bilden einen Rundlauf.
* **Audit-Log:** Aktion `IMPORT` mit Dateiname und Zählern, in der Ansicht übersetzt. Rolle `Lesen` darf weder importieren noch die Vorlage laden.
* Doku: Handbuch 10.1, TOM 5.4, `DATENSCHUTZ_UND_TOM` 2.1/2.2. Gesamtstand 358 Tests.

### v3.40 – Abhängigkeiten und Python 3.13 (Oktober 2026, APP_VERSION 2.6.3)

* Die fünf Dependabot-PRs zu pip (#5 bis #9) sind in einem Lockfile zusammengeführt; die Einzel-PRs hätten sich in `requirements.txt` gegenseitig überschrieben. Neu aufgelöst mit `pip-compile --generate-hashes`, Hash-Liste vollständig aus PyPI, `--require-hashes` bleibt.
* **`cryptography` 48.0.1 → 50.0.2** — von keinem Dependabot-PR abgedeckt, aber die offenen Meldungen (2 × Hoch, 1 × Mittel) verlangen ≥ 49.0.0 bzw. ≥ 50.0.0.
* **`mako` 1.3.12 → 1.4.3** (Mittel, ≤ 1.4.1 betroffen). Kommt über Alembic/Flask-Migrate.
* **`reportlab` 4.4.10 → 5.1.0** — Hauptversionssprung. Der PDF-Export (`/export/pdf`) ist gegengeprüft: erzeugt weiterhin ein gültiges PDF, Piktogramme über `svglib` 2.0.2 → 2.3.2.
* **`pillow` 13.0.0** war bereits mit v3.38 erledigt; PR #5 entfällt damit.
* Weiter aus der Sammel-PR: `sqlalchemy` 2.0.40 → 2.1.6, `pandas` 3.0.1 → 3.1.0, `numpy` 2.4.2 → 2.5.4, `alembic` 1.18.5 → 1.20.1, `pdfplumber` 0.11.9 → 0.11.10, `lxml` 6.1.1 → 6.1.3, `pdfminer-six` 20251230 → 20260107, `tzdata` 2025.3 → 2026.5, dazu `cffi`, `click`, `greenlet`, `markupsafe`, `pycparser`, `pypdfium2`, `typing-extensions`, `webencodings`, `wtforms`.
* **Basis-Image `python:3.11-slim` → `python:3.13-slim`** (neuer Digest). Grund: Dependabots `numpy` 2.5.4 verlangt Python ≥ 3.12 — die Sammel-PR war auf 3.11 nicht installierbar. Betroffen sind nur das Image und die native Installation: **wer die App nativ ohne Docker betreibt, braucht jetzt Python 3.13** und ein neu gebautes venv. Das Datenbankschema ist unverändert. `requirements.txt` ist für 3.13 aufgelöst, README, TOM und Datenschutzdokument entsprechend angepasst.
* Gesamtstand 291 Tests, grün gegen den neuen Satz unter Python 3.13; zusätzlich PDF-Rauchtest (Export mit zwei Stoffen samt Piktogrammen).

### v3.39 – Weitere Sicherheitsfixes aus der IT-Prüfung (Oktober 2026, APP_VERSION 2.6.3)

* **F-05 (Mittel): Ein gleichnamiger LDAP-Benutzer erbt keine lokale Rolle mehr.** Wurde ein bestehendes lokales Konto beim ersten LDAP-Login übernommen, blieb seine Rolle erhalten — bis hin zu Administratorrechten. Die Umstellung setzt die Rolle jetzt auf `LDAP_DEFAULT_ROLE` zurück und protokolliert die Änderung; neue LDAP-Konten bleiben unverändert.
* **F-07 (Mittel): Uploads prüfen den Dateikopf, PDF-Parsing hat Grenzen.** Die Upload-Prüfung verließ sich auf die Endung; eine als `.pdf` getarnte ausführbare Datei und eine 0-Byte-Datei wurden gespeichert. Endung und Dateikopf werden jetzt verglichen (PDF, PNG, JPEG, DOC/OLE2, DOCX/ZIP), der Stream wird nach der Prüfung zurückgesetzt. SDB-PDFs über 200 Seiten werden abgelehnt; das Auslesen läuft in einem Arbeits-Thread mit 30 s Zeitlimit (`signal.alarm` ist unter Waitress nicht nutzbar).
* **F-08 (Mittel): LDAP erzwingt SSL oder StartTLS.** Bei `LDAP_USE_SSL=false` band die Anwendung auf Port 389 im Klartext, obwohl `.env.example` StartTLS nannte. Neu: `LDAP_START_TLS` (Standard `true`) zieht die Verbindung vor dem Bind per StartTLS hoch, mit derselben Zertifikatsprüfung wie SSL. Sind beide Verfahren aus, verweigert der Login mit klarer Meldung, und beim Start erscheint eine Warnung im Log. Nebenbei korrigiert: `escape_rdn` wurde aus dem falschen Modul importiert, wodurch LDAP nie aktiv war; richtig ist `ldap3.utils.dn`.
* **F-32 (Mittel): Audit-Log verliert nach der Kontolöschung den Klartextnamen.** Anlage, Rollenwechsel, Bereichszuweisung, Änderung und Löschung trugen den Benutzernamen in `details`; nach dem Löschen blieb er unbegrenzt lesbar. Die Einträge bleiben samt Zeitstempel und Benutzer-ID erhalten, der Name wird jetzt durch „gelöschter Nutzer <hash8>“ ersetzt (SHA-256, erste acht Zeichen). Das umfasst den Lösch-Eintrag selbst und frühere Namen aus Umbenennungen; fremde Konten mit ähnlichem Namen bleiben unberührt.
* **F-09 (Mittel): Alle ausgehenden Verbindungen dokumentiert.** `DATENSCHUTZ_UND_TOM.md` und `TOM.md` nannten PubChem als einzige Verbindung. Ergänzt sind die Wikidata-SPARQL-Abfrage nach der deutschen Stoffbezeichnung (CAS-Nummer, Server-IP, fester User-Agent, 8 s Limit) und der `git fetch` gegen GitHub bei `/admin/system` bzw. `git pull` beim Update (Repository-Metadaten, Server-IP). Jeweils mit Zweck und übertragenen Daten; die Aussage „einzige Verbindung“ ist korrigiert.
* Neu/erweitert: `test_pruefbericht_mittel_fixes.py` (21 Tests zu F-05, F-07, F-08, F-32 und der Dokumentation), `test_audit_log.py` an die Pseudonymisierung angepasst. Gesamtstand 291.

### v3.38 – Sicherheitsfixes aus der IT-Prüfung (Oktober 2026, APP_VERSION 2.6.3)

* **F-01 (Hoch): `pillow` 12.3.0 → 13.0.0.** 41 GHSA-Meldungen, fünf davon kritisch, waren erst in 13.0.0 behoben; erreichbar über die PNG-Prüfung der gezeichneten Unterschrift. Die Hash-Liste in `requirements.txt` ist aus den PyPI-Metadaten neu erzeugt (`--require-hashes` bleibt). Pillow 13 verlangt Python ≥ 3.11, das Image läuft auf 3.11. API-Gegenprobe: `Image.open`, `.format` und `verify()` sind unverändert, `main.py` braucht keine Anpassung.
* **F-02 (Mittel): Passwort-Mindestlänge auch in `/users/edit`.** Ein Administrator oder Moderator konnte dort ein Ein-Zeichen-Passwort setzen, obwohl Registrierung, Benutzeranlage und Profil 12 Zeichen verlangen. Die Prüfung läuft jetzt vor jeder Änderung; bei zu kurzem Passwort bleibt der Datensatz unberührt.
* **F-03 (Mittel): CMR-Freigabe-Gate über `/edit/<id>` geschlossen.** `can_edit_gefahrstoff()` verlangt für normale Benutzer jetzt `is_approved`; damit sind Lesen, Bearbeiten, Verschieben, Kopieren und Löschen eines wartenden CMR-Stoffs gesperrt. Der Edit kann die Freigabe außerdem nur noch entziehen: Wird ein freigegebener Stoff durch neue H-Sätze zum CMR-Stoff, fällt er auf „wartet" zurück. Freigeben lässt sich nur noch über `/approve`.
* **F-04 (Mittel): Bereiche nur noch für Besitzer oder Administrator verwaltbar.** Ein Moderator, dem ein Bereich nur zugewiesen war, durfte ihn samt Unterbereichen löschen; die Gefahrstoffe verloren dabei ihren Standort. Zugewiesene Moderatoren verwalten dort weiterhin die Gefahrstoffe, aber nicht den Standort. README und HANDBUCH an die Regel angepasst.
* **F-34 (Niedrig): Logout invalidiert die Sitzung serverseitig.** Bisher löschte der Logout nur das Cookie im Browser; ein kopiertes Cookie blieb bis zu 12 Stunden gültig. Eine Sitzungsliste im Prozessspeicher stellt beim Login einen Token aus, prüft ihn bei jeder Anfrage und entfernt ihn beim Logout. Zugriff über ein `threading.Lock`, weil Waitress mehrthreadig läuft. Grenze: Die Liste ist prozesslokal — ein Neustart meldet alle Sitzungen ab.
* Neu: `test_pruefbericht_fixes.py` (14 Tests). Gesamtstand 270.

### v3.37 – Standort-Menü: Baum mit Schienen, lange Namen brechen um (Oktober 2026, APP_VERSION 2.6.2)

* Lange und tief verschachtelte Standortnamen liefen aus der 220 px breiten Seitenleiste heraus und wurden vom `overflow: hidden` der Karte abgeschnitten — gemessen bis 120 px Überlauf bei Ebene 5. Grund: der Name war ein nackter Textknoten und damit ein anonymer Flex-Eintrag, der nicht mitschrumpft; das `overflow-wrap` am Link griff dort nicht.
* Der Name steht jetzt in `<span class="location-name">` und bricht mit `overflow-wrap: break-word` und `hyphens: auto` um. Silbentrennung, weil „Lösungsmittel-schrank" sonst ohne Trennstrich mitten im Wort bricht.
* **Unterbereiche als Baum:** jede Ebene ist eine eigene `.location-kinder`-Box mit durchgehender 1-px-Schiene links (`--border-strong`). Eine Ebene kostet 8 px statt 16 px, und die Tiefe bleibt ablesbar — vorher musste die Einrückung ab Ebene 2 gedeckelt werden, tiefere Ebenen waren nicht mehr zu unterscheiden.
* **Bereichskopf** bekommt eine neutrale Tönung (`--bg-subtle`) und 600er-Schrift, damit sichtbar ist, wo ein Bereich beginnt und was zu ihm gehört; der aktive Eintrag bleibt blau.
* Die Pfeilsymbole im Baum entfallen (sie wiederholten nur die Schiene und kosteten 26 px); „Alle Standorte" und der Bereichskopf behalten ihr Symbol. Einrückung ab Ebene 6 gedeckelt.
* Symbole oben ausgerichtet, damit ein zweizeiliger Name sie nicht in die Mitte zieht; Standortname zusätzlich als `title`.
* Seitenleiste bleibt 220 px. Gemessen an der laufenden App bei 1280 und 1400 px, hell und dunkel: `scrollWidth` 218, kein Überlauf, längste Namen zwei Zeilen.

### v3.36 – Abhängigkeiten und Lieferkette (Oktober 2026, APP_VERSION 2.6.0)

* `pillow` 12.1.1 → 12.3.0 (57 Advisories, erreichbar über hochgeladene Unterschriften), `Flask` 3.1.0 → 3.1.3, `Werkzeug` 3.1.3 → 3.1.9, `cryptography` 48.0.0 → 48.0.1.
* `playwright`, `beautifulsoup4` und `soupsieve` entfernt — im Code nicht verwendet. `requirements.txt` von UTF-16 auf UTF-8 umgestellt.
* **Prüfsummen:** `pip install --require-hashes` in Dockerfile und Entrypoint. Ergänzt: `pyasn1`, eine fehlende Abhängigkeit von `ldap3`.
* **Basis-Image auf Digest festgelegt** (`python:3.11-slim@sha256:…`); ein Rebuild zieht keinen anderen Stand mehr.
* `update.sh` bricht bei Fehlern ab (`set -euo pipefail`); `update.ps1` startet `run_prod.py` statt des Entwicklungsservers.
* `.github/dependabot.yml` für pip, Docker und GitHub Actions; Alerts und Security-Updates aktiviert, `main` und `beta` gegen Force-Push und Löschen geschützt.

### v3.35 – Container und Deployment gehärtet (Oktober 2026, APP_VERSION 2.6.0)

* Container läuft als Benutzer `app` (UID/GID 1000) statt als root. **Bestehende Installationen** brauchen `chown -R 1000:1000` auf die eingehängten Verzeichnisse und einmalig auf das Daten-Volume, sonst schlägt der Datenbankzugriff fehl (README).
* Port 5000 wird nur noch auf `127.0.0.1` veröffentlicht. `BIND_ADDR=0.0.0.0` öffnet ihn fürs LAN — dann geht die Anmeldung unverschlüsselt über HTTP (Abwägung im README).
* **Optionales TLS-Profil, gegen eine laufende Installation geprüft:** `docker compose --profile tls up -d` startet Caddy auf 80/443 mit Zertifikat aus Caddys lokaler CA; `CADDYFILE=Caddyfile.acme` und eine öffentliche `SITE_ADDRESS` ergeben Let's Encrypt. Gemessen: HTTPS 200, HTTP → 308, Secure-Cookie, Healthcheck gesund.
* Im TLS-Profil sind Subnetz und Adressbereich über `TLS_SUBNET`/`TLS_IP_RANGE` verschiebbar; `default_sni` trägt den Aufruf über eine IP-Adresse. `TRUSTED_PROXY` zeigt auf die feste Adresse des Proxys.
* Compose ergänzt `restart: unless-stopped`, Speicher-/CPU-/PID-Limits und einen Healthcheck; das obsolete `version`-Feld entfällt.
* Python-Abhängigkeiten werden beim Image-Bau installiert, nicht mehr bei jedem Start — ein Neustart dauert rund eine halbe Minute statt mehrerer. Der Entrypoint installiert nur bei geänderter `requirements.txt` nach.
* `.dockerignore` schließt `.env`, `data/`, `*.db`, `*.log` und `openwiki/` aus; `error.log` ist nicht mehr versioniert, `update.sh` schreibt sein Log nach `data/logs/`.

### v3.34 – Anmeldung und Update-Weg gehärtet (Oktober 2026, APP_VERSION 2.6.0)

* **`FLASK_SECRET_KEY` ist Pflicht.** Der öffentlich bekannte Rückfallwert ist entfernt; ohne die Variable bricht der Start ab. `docker-compose.yml` liest sie aus der `.env` (Erzeugen: `openssl rand -base64 32`). Wer bisher ohne eigene Variable lief, sollte den Schlüssel neu erzeugen — der alte Wert bleibt in der Git-Historie lesbar.
* **Verzeichniskonten (`auth_source='ldap'`):** Wer sich über LDAP anmeldet, kann sich nicht mehr mit einem lokal gesetzten Passwort an einer AD-Sperre vorbeimelden. Im Profil ist die Passwortänderung für solche Konten gesperrt; bestehende Konten werden beim ersten erfolgreichen LDAP-Login umgestellt.
* **Bremse gegen Passwortraten:** fünf Fehlversuche sperren Benutzername und Quelladresse für 15 Minuten. **Passwortwechsel** erhöht eine Sitzungsversion und meldet alle anderen Geräte des Kontos ab.
* **In-App-Update nur noch auf `UPDATE_REPO_URL`.** Die URL im Adminformular kann die Herkunft nicht ersetzen, Branch-Namen werden geprüft, `protocol.ext.allow=never` schließt den `ext::`-Transport aus, alle git-Aufrufe haben ein Zeitlimit.
* **Secure-Cookie richtet sich nach dem Zugriffsweg:** HTTPS hinter dem Proxy → Flag gesetzt, HTTP im LAN → nicht. Grundlage ist `X-Forwarded-Proto`, das Waitress jetzt durchreicht; `TRUSTED_PROXY` beschränkt die Header auf den Proxy. `SESSION_COOKIE_SECURE=true|false` bleibt als Notbehelf.
* Neu: `test_cookie_sicherheit.py` (3 Tests).

### v3.33 – Sicherheitsfixes aus dem Audit (Oktober 2026, APP_VERSION 2.6.0)

* **Behoben (IDOR): `/uploads/<datei>` lieferte jedes Dokument an jeden angemeldeten Nicht-Leser.** Die Route prüfte nur die Rolle, nicht den Bereich des Stoffes. Jetzt muss die Datei zu einem Stoff gehören, den `get_gefahrstoff_query()` liefert — sonst 404.
* **Behoben: die Inventurliste zeigte nicht freigegebene CMR-Stoffe** — sie lief am Freigabefilter vorbei.
* **Behoben: offenes Weiterleiten in `approve_stoff`** (`next=//beispiel.de`).
* **Passwort-Policy:** mindestens 12 Zeichen statt 4, erstmals auch bei Registrierung und Benutzeranlage geprüft. Bestehende Konten bleiben unverändert.
* **Behoben: SPARQL-Injection über die CAS-Nummer** im Autofill-Pfad und **LDAP-Filter-/DN-Injection** über den Benutzernamen.
* **LDAP-Zertifikatsprüfung standardmäßig an** (`LDAP_REQUIRE_CERT=true`); für interne PKIs gibt es `LDAP_CA_CERT_FILE` statt abschalten.
* **Behoben: Markup-Injection im PDF-Export** (`Paragraph()` wertet Mini-HTML aus). Keine internen Fehlertexte mehr in API-Antworten.
* **Sitzung und Header:** Ablauf nach 12 Stunden statt 31 Tagen; CSP, `Referrer-Policy`, `Cache-Control: no-store`; HSTS nur über HTTPS; `getattr` nicht mehr als Jinja-Global.
* Neu: `test_sicherheitsfixes.py` (12 Tests). Gesamtstand 256 Tests.

### v3.32 – Sicherheitsdatenblätter zuverlässiger auslesen (Oktober 2026, APP_VERSION 2.6.0)

* **Der SDB-Parser liest jetzt Abschnitt für Abschnitt.** Neues Modul `sdb_parser.py`: `zerlege()` schneidet die 16 Abschnitte heraus, jedes Feld wird nur an seiner Stelle gesucht. Die Route `parse_sdb` reicht nur noch Seitentexte und Tabellen durch. Anlass waren drei Fehler, die sich an echten Datenblättern nachweisen ließen.
* **Behoben: die Index-Nummer wurde zur CAS-Nummer.** Im Roth-SDB zu Aceton stand „Index-Nr. in CLP Anhang VI 606-001-00-8" vor der eigentlichen CAS-Nummer; gelesen wurde `001-00-8`. Eine CAS-Nummer gilt jetzt nur noch, wenn sie beschriftet ist und nicht Teil einer längeren Nummer (`(?<![\d-])`).
* **Behoben: deutsch ausgeschriebene Gefahrenklassen gingen verloren.** Datenblätter mit „Entzündbare Flüssigkeiten Kategorie 2" (D-Tack) verloren die gesamte Einstufung, weil der Parser nur CLP-Kürzel kannte. Jetzt werden deutsche Klassennamen zugeordnet **und** die Kategorien aus den H-Sätzen nach Anhang I abgeleitet.
* **Behoben: „Überarbeitet am: 20-Mai-2025" blieb leer.** Datumsangaben mit Monatsnamen (deutsch und englisch) werden gelesen, ebenso „May 20, 2025".
* **Behoben: das Druckdatum galt als SDB-Datum.** Ein altes Datenblatt mit frischem Druckdatum hätte seine 3-/5-Jahres-Frist verloren. Ohne Revisionsdatum bleibt das Feld jetzt leer und der Import sagt das.
* **Gegenprobe gegen Anhang VI der CLP.** `plausibilisiere()` vergleicht CAS-Nummer, H-Sätze, Kategorien und Signalwort mit der amtlichen Einstufung. Fehlende Kategorien werden ergänzt, Widersprüche als Hinweis gemeldet – nichts wird stillschweigend überschrieben.
* **Gemische:** Bestandteile aus Abschnitt 3 werden erkannt; die CAS-Nummer eines Bestandteils wandert nicht mehr als Stoff-CAS ins Verzeichnis.
* **Herkunft und Warnungen im Formular.** Die Antwort enthält `quellen` (Abschnitt, Seite, Fundstelle) und `warnungen`. Der Import zeigt beides an und **überschreibt keine vorhandenen Werte** – Unterschiede erscheinen als Konflikt.
* **Kein Text = klare Meldung.** Ein PDF ohne Textebene (Scan) ergibt 422 mit Begründung statt eines stillen Leererfolgs.
* **SDB-Import auch beim Bearbeiten** (`edit.html`), mit demselben Kasten wie beim Anlegen.
* Neu: `test_sdb_parser.py` (31 Tests), `werkzeuge/sdb_qualitaet.py` für echte Datenblätter. Gesamtstand 241.
* Gemessen an zwei öffentlichen Aceton-Datenblättern (Carl Roth, D-Tack): 14 von 14 Sollwerten getroffen, vorher 10 von 14.

### v3.31 – Amtliche Einstufung aus Anhang VI der CLP (Oktober 2026, APP_VERSION 2.5.2)

* **Neu `echa_anhang_vi.json` + `echa_anhang_vi.py`:** die harmonisierte Einstufung nach Anhang VI der CLP-Verordnung, 4.643 Einträge, lokal und ohne Netzzugriff. Erzeugt von `werkzeuge/echa_import.py` aus der ECHA-Tabelle.
* Der Autofill nimmt H-Sätze, Gefahrenkategorien, Piktogramme und Signalwort jetzt von dort, wenn der Stoff harmonisiert eingestuft ist. P-Sätze weiter aus PubChem — die sind nicht harmonisiert, sondern werden vom Hersteller gewählt.
* Das Feld **Gefahrenkategorien** wird damit erstmals automatisch gefüllt.
* Der Knopf sagt, woher die Daten kommen: **„Fertig! (amtlich)"** aus Anhang VI, **„Fertig! (abgeleitet)"** aus den H-Sätzen, wenn der Stoff dort nicht steht.
* **Warum die amtliche Quelle besser ist als die Ableitung:** Das Piktogramm folgt nach CLP aus der **Gefahrenklasse**, nicht aus dem Gefahrenhinweis. Chlorwasserstoff ist „Press. Gas" und trägt deshalb GHS04 — aus H331 und H314 allein lässt sich das nicht herleiten. Die Ableitung bleibt für selbsteingestufte Stoffe.
* ⚠️ **Die ECHA-Datei führt auch noch nicht geltendes Recht** (ATP23 gilt ab 01.02.2027). Der Ausleser wählt je Index-Nummer die letzte Fassung mit Geltungsbeginn ≤ Stichtag; ein Test sichert ab, dass keine künftige Fassung in den Daten landet.
* Mehrstoff-Einträge (166) sind unter jeder ihrer CAS-Nummern auffindbar, 475 Einträge ohne CAS über die EG-Nummer. Über die EG-Nummer erreichbar ist zum Beispiel **„Salzsäure … %" (017-002-01-X)** — die Lösung hat einen eigenen Eintrag ohne CAS, der über 7647-01-0 nicht gefunden würde.
* Fällt Wikidata aus, wird die dann englische Bezeichnung (amtlich oder aus PubChem) nur nach Rückfrage übernommen statt still eingetragen.
* Neu: `test_echa_anhang_vi.py` (13 Tests). Gesamtstand 210.

### v3.30 – Deutsche Bezeichnungen und Piktogramme aus der CLP (Oktober 2026, APP_VERSION 2.5.1)

* Die Autovervollständigung holt den Stoffnamen jetzt deutsch aus Wikidata (CAS-Nummer → P231). PubChem kennt nur englische Namen („formaldehyde", „Isopropanol").
* Bei mehreren Treffern erscheint ein Auswahldialog (Salzsäure: „Chlorwasserstoff" oder „Salzsäure"); der Treffer mit passender PubChem-Kennung steht vorn. Schlägt Wikidata fehl, bleibt der PubChem-Name — die Rückfrage sagt dann, dass er nicht übersetzt ist.
* **Neu `piktogramme.py`:** Zuordnung H-Code → Piktogramm und Signalwort nach Anhang I/V der CLP-VO, alle 91 H-Sätze inklusive der zwölf Kombinationssätze.
* Piktogramme und Signalwort werden daraus **abgeleitet** statt von PubChem übernommen — dort mischen sich zu einer CAS-Nummer EU- und Nicht-EU-Quellen (zu Salzsäure auch japanisches Recht).
* Der SDB-Parser nutzt dieselbe Ableitung; seine frühere `if/elif`-Kette lieferte je H-Satz nur **ein** Piktogramm (H241 trägt GHS01 und GHS02) und kannte 31 Codes nicht.
* **Behoben:** `EUH014` wurde als H-Satz `H014` gelesen — im Autofill und im Parser.
* **Behoben:** `body` behielt über `animation: fadeIn … both` dauerhaft ein `transform`. Das macht ein Element zum Bezugsrahmen für `position: fixed`; beide Dialoge richteten sich am Dokument statt am Fenster aus und öffneten außerhalb des sichtbaren Bereichs.
* Cache-Buster an `autofill.js` und `hp_modal.js` ergänzt (er fehlte).
* Neu: `test_piktogramme.py` (21 Tests), `test_wikidata.py` (8). Gesamtstand 197.

### v3.29 – Layout nutzt große Schirme (Oktober 2026, APP_VERSION 2.5.0)

* Inhaltsrahmen wächst mit dem Fenster bis 1600 px (vorher fest 1280 px).
* Formularkarten 640 → 900 px, Systemansicht 800 → 900 px.
* add.html und edit.html: Breitenbegrenzung ergänzt (hatten bisher gar keine).
* Navigation: verdichtet 1200–1399 px, volle Schrift ab 1400 px.
* Neu: werkzeuge/seitenbreiten.py; navbreiten.py nimmt Fensterbreiten als Argument.
* Unverändert mit Absicht: Login- und Fehlerseiten bleiben schmal, .data-table--dense bleibt.

### v3.28 – Hauptmenü gebündelt (Oktober 2026, APP_VERSION 2.4.0)

* Menü mit elf Einträgen lief über den Rand; die Leiste sitzt im gedeckelten `.container` (1280 px).
* „Verwalten ▾" bündelt Standorte, Benutzer und Historie; Leser bekommen den Auslöser gar nicht.
* Konto-Menü „● benutzername ▾" bündelt Profil und Logout; der Freigabe-Zähler bleibt am Auslöser sichtbar.
* Beide sind `<details>`-Elemente; das Skript liegt in `base.html` und bedient auch die Spaltenauswahl.
* Eine Schwelle statt zwei: 1200 px (vorher 1290 und 1610); die volle Fassung ist entfallen.
* Nebenbei behoben: ungeschützter Menüknopf in `base.html` (TypeError auf Anmeldeseiten).
* Aufgeräumt: `.nav-profile`/`.nav-bubble` entfallen; neues Werkzeug `werkzeuge/navbreiten.py`.

### v3.27 – Mengenschwellen-Prüfung im Formular (Stufe 3, Oktober 2026)

* Nach `/add` und `/edit` meldet die Anwendung überschrittene Kleinmengen oder erreichte Zusatzschwellen als Hinweis; sie blockiert nichts.
* Live-Vorschau im Formular über den neuen Endpunkt `/api/mengenschwellen_vorschau` (prüft ungespeicherte Werte mit dem Bestand).
* Ohne JavaScript bleibt die Box verborgen; verbindliche Prüfung bleibt `/mengenschwellen`.
* Der Endpunkt verlangt Schreibrecht; Prüffehler stören das Speichern nie.
* Für Gase entfällt der LGK-Rückfall (ohne H-Sätze wurden sie doppelt gemeldet).
* Neuer Test (jetzt 167); der Skript-Verweis trägt den `APP_VERSION`-Cache-Buster.
* Bewusst nicht gebaut: eine Admin-Seite zum Bearbeiten der Schwellen (Werte bleiben im Quelltext).

### v3.26 – Mengenschwellen-Prüfung nach TRGS 510 (Oktober 2026)

* Neue Prüfung: ab welcher Menge eine Lagerung außerhalb eines Lagers unzulässig ist (zweite Hälfte der TRGS 510).
* Bezugsebene ist der Lagerabschnitt; Zuordnung primär über H-Sätze, Lagerklasse nur als Ersatz.
* Zahlen an einer Stelle (`mengenschwellen.py`, Tabelle `SCHWELLEN`), jede mit Quelle; gegen Tabelle 1 der TRGS 510 abgeglichen.
* Erfasste Gruppen u. a. (kg): entzündbare Flüssigkeiten 20/100, Feststoffe 200, akut toxische/CMR 50, Gase 0,5–50; Gesamtgrenze 1.500 je Brandabschnitt.
* Ohne Dichte gilt 1 L = 1 kg; „Stück" zählt nicht mit. Arbeitshilfe, kein Ersatz für die Gefährdungsbeurteilung.
* Neue Seite `/mengenschwellen` samt Warnhinweis auf der Stoff-Detailseite und Symbol in der Übersicht; Test (jetzt 158).

### v3.25 – Neues Erscheinungsbild: „Amt & Akte" (Oktober 2026)

* Neuer eigenständiger Entwurf „Amt & Akte" (drei Richtungen standen zur Wahl).
* Schrift: Source Sans 3 (Fließtext), Source Serif 4 (Überschriften), lokal ausgeliefert über `static/fonts/schriften.css`; Zahlen mit `tabular-nums`.
* Farbe: Papierweiß statt Reinweiß, gedecktes Marine als Akzent, gedämpfte Statusfarben.
* Form: Radien 6–12 → 2–3 px, Schlagschatten und Farbverläufe entfallen, Symbole ohne Kachel, Abzeichen eckig.
* Dunkelmodus auf dunkles Papier umgestellt.
* Unberührt: Druckansichten behalten ihre eigene Gestaltung.
* Navigations-Schwellen mitgezogen (1375/1785 → 1290/1610).

### v3.24 – Nicht freigegebene CMR-Stoffe waren für den Administrator unsichtbar (Oktober 2026)

* Fehler: `get_gefahrstoff_query()` filterte `is_approved` für jeden weg; der Freigabe-Link lief in „Keine Berechtigung, diesen Gefahrstoff anzusehen".
* Administrator und Moderator sehen jetzt nicht freigegebene Stoffe; für reguläre Benutzer bleiben sie bis zur Freigabe unsichtbar.
* Kennzeichnung ergänzt: Abzeichen „Wartet auf Freigabe" in der Detailansicht, Sanduhr-Symbol in der Übersicht.
* Das Abzeichen ist zugleich der Freigabe-Knopf; danach bleibt die Detailseite stehen.
* Neuer Test (jetzt 120).

### v3.23 – Aussehens-Runde: Feinschliff und umschaltbarer Dunkelmodus (Oktober 2026)

* Dunkelmodus per Kopfzeilen-Knopf umschaltbar; Wahl in `localStorage`, sonst Systemvorliebe, vor dem Laden gesetzt.
* Druckansichten (Betriebsanweisung, Standortaushang, QR-Aushang) bleiben in beiden Modi hell — bewusst.
* Eigenes Token für Text und Rahmen des Primär-Blaus; `--bg-subtle` war weiß wie eine Karte.
* Zusammenlagerungshinweis stand als Zeile; Zebra-Tabellen, markierter Menüpunkt, 404/500 gestylt.
* Standortverwaltung: ein Formular mit Umschalter „Bereich/Unterbereich" statt zwei Karten, Liste als Baum.
* Handy bis 600 px: Zusatzspalten aus, Knöpfe nur als Symbol; Schwellen 1375/1785 px.
* Sieben nie benutzte oder doppelte Farbvariablen entfernt (`--info`, `--info-light`, `--gold`).

### v3.22 – Informationsarchitektur der Startseite (Oktober 2026)

* Aus drei Kennzahl-Kacheln wurde eine; die Zahlen stehen jetzt in der Unterzeile des Seitentitels.
* Filter links, Ansichtssteuerung (Tabelle/Kacheln, Spaltenauswahl) rechts — vorher umgekehrt.
* „Neuer Gefahrstoff" ist der einzige kräftige Knopf; Excel und PDF sind neutrale Umrissknöpfe.
* Spaltenauswahl: sechs Spalten der Übersicht ausblendbar, „Name" bleibt immer sichtbar; Wahl im Browser gemerkt.
* Die Fristen-Kachel ist entfallen; die Fristenzahl steht nur noch am Menüpunkt.

### v3.21 – Barrierefreiheit und Kohärenz der Oberfläche (September–Oktober 2026)

* Sprungmarke „Zum Inhalt springen", `scope="col"` an allen Tabellenköpfen, Fokusringe (`:focus-visible`), versteckte Beschriftung an jeder Tabelle.
* Piktogramm-Auswahl jetzt mit der Tastatur bedienbar (Kästchen standen auf Größe 0).
* `--text-light` war als Text zu blass (2,96:1) und steht jetzt bei 4,55:1.
* Alle 14 Seiten von Inline-Stilen auf Klassen umgestellt: 445 → 12 (Rest absichtlich); eigene Farbwerte 49 → 0; 13 Schriftgrößen auf drei Stufen vereinheitlicht.
* Vier nie definierte Farbvariablen (`--dark`, `--glass-border`, `--bg-color`, `--text`) und mehrere nie definierte Klassen entfernt; `date` und `url` in die globale Feldregel aufgenommen.

### v3.20 – Produktionsserver in beiden Startwegen, Debugger standardmäßig aus (September 2026)

* Container startete den Entwicklungsserver (`exec flask run` in `docker-entrypoint.sh`); jetzt `exec python run_prod.py`.
* `main.py` startete mit `app.run(debug=True)` den Werkzeug-Debugger; jetzt aus, nur mit `FLASK_DEBUG=1` aktiv.
* `run_prod.py` legt fehlende Tabellen an (`db.create_all()`); neue Spalten ergänzt `migrate_db.py`.
* `FLASK_ENV=production` im nativen Startweg ergänzt (setzt `SESSION_COOKIE_SECURE`); `run_prod.py` liest `PORT`/`HOST`.
* TOM: Risiko „Container startet den Entwicklungsserver" entfallen, zehn Risiken neu nummeriert; `DATENSCHUTZ_UND_TOM.md` nennt wieder Waitress.
* Nicht geändert: Abhängigkeiten werden bei jedem Containerstart installiert (R-6).

### v3.19 – Substitutionsprüfung als Frist (September 2026)

* Neue Spalte `substitution_geprueft_am` am Gefahrstoff: Datumsfeld in Erfassung/Bearbeitung, Datum in der Detailansicht, Eintrag in der Fristenliste.
* Drei getrennte Zustände: `fehlt` (keine Prüfung), `ohne_datum` (Prüfung ohne Datum), `faellig` (älter als das Intervall).
* `SUBSTITUTION_FRIST_MONATE = 24` ist interne Konvention, keine Vorschrift; „nie geprüft" wird immer ausgewiesen.
* `FRISTEN_RANG` jetzt nach `(Kategorie, Stufe)` geschlüsselt; Kopfbereich-Zählung filtert zusätzlich nach Kategorie (zwei Tests).
* „Noch nie geprüft" als Zahl im Kopfbereich, nicht als Zeile; die Kachelzahl bleibt die Zahl der Zeilen.
* Migration: eine Zeile in `migrate_db.py` (31 → 32 Spalten); `test_fristen.py` jetzt 33 Tests, gesamt 119.

### v3.18 – Fristen: aus der toten Kennzahl wird eine Arbeitsliste (September 2026)

* Neue Seite `/fristen` als Arbeitsliste, dringlichste zuerst, Sprung zur Aktion (`/edit/<id>`, `/location/<id>/inventur`); Kachel „Veraltete SDBs" als Einstieg.
* Entscheidung fällt in `sdb_status()` in `main.py`; Template und Kachel lesen nur das Ergebnis; neu: `fehlt` und `ohne_datum`.
* Inventur: Standort fällig, wenn sein jüngstes `last_inventur_datum` älter als 12 Monate ist oder nie inventarisiert wurde; Frist = Maximum.
* Ohne neue Tabelle und Migration; Schwellen als Konstanten (`SDB_FRIST_JAHRE`, `SDB_DRINGEND_JAHRE`, `INVENTUR_FRIST_MONATE`).
* Navigationseintrag „Fristen" mit Zähler-Badge; Schwellen 1340/1750 px; `APP_VERSION` 2.0.3.
* Neue Testdatei `test_fristen.py` (17 Tests), gesamt 103.

### v3.17 – Einträge gelöschter Benutzer bleiben zuordenbar; drei Datenbank-Sicherheitsfehler (September 2026)

* Benutzerlöschung setzte `user_id` aller Einträge auf NULL — danach nicht mehr zuordenbar.
* Fix: `passive_deletes=True` an der `audit_logs`-Beziehung; ID bleibt, `log.user` ist None. Keine Schemaänderung.
* Keine Namensspalte: `DATENSCHUTZ_UND_TOM.md` Abschnitt 5 sagt pseudonymisierte Aufbewahrung zu.
* Testdateien löschten die echte DB: `:memory:` in `setUp` wirkungslos, `db.drop_all()` traf `data/gefahrstoffe.db`.
* Fix: `testkonfiguration.py` setzt `APP_DATA_DIR` auf `/tmp`, vor `main` importiert.
* `migrate_db.py` ignorierte `APP_DATA_DIR` und migrierte eine fremde Datei; Fix `get_db_path()` mit Vorrang.
* 86 Tests; Dokumentation ergänzt.

### v3.16 – Die letzten drei Lücken in der Systemhistorie (September 2026)

* Passwortänderung im eigenen Profil (`/profile`) erzeugt `USER_PASSWORD` — nur das Ereignis, nie das Passwort.
* Der lokale Login wird protokolliert; bisher nur der LDAP-Login.
* `SYSTEM_UPDATE` für `/admin/system/update_repo` (neue Repository-URL) und `/admin/system/do_update` (Ziel-Branch).
* Der Update-Eintrag entsteht im Request, nicht im Update-Thread (der beendet den Prozess mit `os._exit(0)`).
* Anzeige: kein „System #None" ohne `entity_id`; Beschriftungen „Passwort geändert" und „Systemänderung".
* Bewusst nicht protokolliert: fehlgeschlagene Anmeldungen (keine Sperre gegen Passwortraten) und abgewiesene Rechteprüfungen.
* Fünf neue Tests in `test_audit_log.py` (21); Gesamtstand 84.

### v3.15 – Anlegen von Standorten wird protokolliert (September 2026)

* Beide Zweige von `/locations` (`add_bereich`, `add_unterbereich`) schreiben `CREATE` mit `entity_type` `Bereich` bzw. `Unterbereich`; v3.12 hatte nur das Löschen.
* `standort_text()` nennt jetzt die vollständige Elternkette; verschachtelte Standorte wie `Unterbereich.get_full_path()`.
* Die Schleife über die Eltern ist auf 20 Ebenen begrenzt (Zyklusschutz); `get_full_path()` im Modell hat diesen Schutz nicht.
* Drei neue Tests in `test_audit_log.py` (16): Bereich, Unterbereich mit Pfad, verschachtelter Unterbereich mit Elternkette.
* Gesamtstand: 79 Tests.
* Weiterhin nicht protokolliert: Passwortänderung im Profil, `/admin/system/update_repo`/`do_update`, lokaler Login.

### v3.14 – Anlegen und Bearbeiten prüfen den Ziel-Standort vollständig (September 2026)

* `/add` und `/edit` nutzen jetzt `ziel_standort_pruefen()` wie `/move` und `/copy`; die zuvor inline geschriebene Prüfung war unvollständig.
* Eine ID ohne zugehörigen Unterbereich wurde übernommen und blieb als toter Verweis in der Datenbank; wird jetzt mit „Der gewählte Ziel-Standort existiert nicht." abgelehnt.
* Ein nicht numerischer Wert wurde stillschweigend zu `None` — der Stoff entstand ohne Standort; jetzt Meldung „Ungültiger Ziel-Standort."
* Verhaltensänderung: Ein unsinniger Wert führt zu einer Fehlermeldung statt zu einem Datensatz ohne Standort; reguläre Formulare sind nicht betroffen.
* Sechs neue Tests in `test_gefahrstoff_operationen.py` (16); Gesamtstand 76 Tests.

### v3.13 – Kopieren verliert keine Daten mehr, Verschieben prüft das Ziel (September 2026)

* Die Kopie umging die CMR-Freigabe: `copy_stoff` setzte `is_approved` nicht, sie war sofort sichtbar; jetzt `is_approved = not is_cmr_stoff(h_saetze)` wie `/add`.
* Die Kopie verlor `lagerklasse` und `gefahrenkategorien` (Grundlage der TRGS-510-Warnungen); beide werden jetzt mitkopiert.
* `/move` und `/copy` prüften den Ziel-Standort nicht (fremder Bereich per Request möglich); beide nutzen jetzt `ziel_standort_pruefen()`.
* Die Prüfung lehnt ein Ziel ohne existierenden Unterbereich ab; leer bleibt „ohne Standort".
* Testdatei `test_gefahrstoff_operationen.py` (10 Tests); Gesamtstand 70.
* Nicht mitkopiert mit Absicht: `ba_texte`/`ba_gebotszeichen` (doppelte `ba_nummer`) und `ba_unterschrift`.

### v3.12 – Verschieben, Kopieren und Standort-Löschungen protokolliert (September 2026)

* `move_stoff`, `copy_stoff`, `delete_bereich` und `delete_unterbereich` schreiben jetzt Audit-Einträge (vier Lücken geschlossen).
* Neue Aktionen `MOVE` und `COPY`, dazu `DELETE` mit `entity_type` `Bereich`/`Unterbereich`.
* Verschieben protokolliert alten und neuen Standort, Kopieren die Quelle; Löschen nennt Folgen (Unterbereiche, standortlose Gefahrstoffe).
* Namen werden vor dem Löschen gesichert (Bereich/Unterbereich/Benutzer).
* Neue Hilfsfunktion `standort_text()` für Klartext-Standorte statt `get_full_path()`; verträgt `None`.
* `MOVE`/`COPY` erhalten Beschriftungen und Symbole in `audit_logs.html`; vier neue Tests (`test_audit_log.py`, jetzt 13).
* Bewusst weiterhin nicht protokolliert: Anlegen von Bereichen, Passwortänderung, `/admin/system`-Updates, lokaler Login.

### v3.11 – Benutzerverwaltung wird protokolliert (September 2026)

* Benutzerverwaltung schrieb bis hierher keine Einträge; jetzt fünf Ereignisse `USER_CREATE`, `USER_UPDATE`, `USER_ROLE`, `USER_BEREICHE`, `USER_DELETE`.
* Rollenwechsel mit alter und neuer Rolle, Bearbeiten nur mit geänderten Feldern, Löschen mit Name und Rolle; ohne Änderung steht „Ohne inhaltliche Änderung".
* Passwörter nie im Klartext, nur „Passwort neu gesetzt" (ein Test hält das fest).
* Fehler behoben: `register` rief `log_audit_event` mit falschen Argumenten auf; die Funktion nimmt jetzt ein optionales `user_id` entgegen.
* `audit_logs.html`: neue Aktionen sowie `LOGIN`, `APPROVE`, `REJECT`, `INVENTUR` mit deutschen Beschriftungen und Symbolen.
* Neue Testdatei `test_audit_log.py` (9 Tests); Gesamtstand 56 Tests.
* Wort „manipulationssicher" in `HANDBUCH.md` und `README.md` entfernt.

### v3.10 – Rechteprüfung korrigiert, Administrator-Schutz an die Rolle gebunden (September 2026)

* `delete_user` und `locations` prüften als einzige Stellen `role == 'benutzer'` statt `role in ('benutzer','lesen')`: die Rolle „Lesen" konnte Benutzer und Administratoren löschen.
* Der Zweig `action=add_bereich` prüfte keine Berechtigung und ist jetzt von der Prüfung am Routenanfang erfasst.
* Neue Prüfung `is_last_admin()` schützt den letzten Administrator anhand der **Rolle** statt am Namen `admin` (in `set_role`, `edit_user`, `delete_user`).
* Moderatoren können Administratoren nicht mehr verwalten (Zusatzprüfung `not current_user.is_admin and user.role == 'admin'`).
* Fünf Regressionstests in `test_ldap_and_roles.py` (jetzt 9 Tests).
* Nicht Teil dieser Änderung: `FLASK_SECRET_KEY` fällt weiterhin auf einen Standardwert im Quelltext zurück; `docker-compose.yml` setzt sie nicht.

### v3.9 – Keine externen CDNs mehr, responsiv auf allen Breiten (September 2026)

* Keine externen Ressourcen mehr (base/ba_print/location_print/print_qr): Google Fonts und Font Awesome kamen zuvor von Dritten.
* Inter und Font Awesome 6.4.0 liegen unter `static/fonts/` und `static/vendor/font-awesome/`; Lizenzen/SHA-256 in `static/vendor/SOURCES.md`.
* Der tote Arial-Aufruf in `ba_print.html` entfällt; `APP_VERSION` auf 2.0.2 (Cache-Buster für `style.css`).
* Navigation überlief 901–1465 px: Zwischenbereich 1240–1500 px verdichtet, unter 1240 px Hamburger-Menü.
* Überläufe behoben via `min-width: 0`, `flex-wrap: wrap`, `overflow-wrap`; `.table-responsive` auch in `audit_logs.html`, `betriebsanweisungen.html`, `sicherheitsdatenblaetter.html`.
* `ba_print.html` erhält `viewport`-Meta und Scrollbereich; `print_qr.html`/`location_print.html` korrigiert; Ausdruck unverändert.

### v3.8 – Betriebsanweisung speicherbar, korrigierte Gebotszeichen (September 2026)

* Betriebsanweisung dauerhaft gespeichert: angepasste Texte (Tätigkeit, H-Sätze, Schutzmaßnahmen, Verschütten, Brand, Erste Hilfe, Entsorgung) und gewählte Gebotszeichen bleiben am Gefahrstoff. Drei neue Spalten `ba_texte`, `ba_gebotszeichen`, `ba_unterschrift`; neue Route `/gefahrstoff/<id>/betriebsanweisung/speichern`; Knöpfe **Speichern** und **Zurücksetzen**.
* Gespeicherte `contenteditable`-Inhalte laufen serverseitig durch eine Tag-Whitelist (Attribute verworfen); die Rolle `lesen` kann nicht speichern.
* Bewusst nicht gespeichert: Arbeitsbereich und Stoffname — beide kommen live aus der Datenbank.
* Unterschrift: zeichnen (PNG) oder Name eintragen („gez. M. Mustermann"); streng geprüft, nur `data:image/png;base64,` (geprüft, Länge begrenzt) oder reiner Name (normalisiert, 80 Zeichen), `svg+xml` verworfen. Inhalt **nicht** im Audit-Log, dort nur „Unterschrift gesetzt"/„entfernt".
* Unterschriftsbild echt geprüft (muss sich als PNG lesen lassen, PIL); eigener Meldungsblock auf der BA-Seite (nur am Bildschirm).
* Fehler behoben — Nummernfeld nicht bearbeitbar (leeres `<span>` hat Breite 0): leere inline-Eingabefelder bekommen Mindestgröße; „Nummer" wird über die bestehende Feldliste gespeichert (kein neues Datenbankfeld).
* Gebotszeichen-Beschriftungen korrigiert: fünf von elf passten nicht zur Grafik (`M002`, `M003`, `M004`, `M024`); Vorbelegung wechselt von `M003` auf `M004`. `M009` und `M013` bleiben bewusst vom amtlichen Wortlaut abweichend.
* `M014` (Kopfschutz) und `M022` (Hautschutzmittel) ergänzt; `M002.svg` entfernt (CC BY-SA 3.0, einzige nicht gemeinfreie Datei); `M024.svg` nur aus der Auswahl entfernt (gemeinfrei). Auswahl umfasst 11 Zeichen.
* Herkunft der Symbole: `static/symbols/SOURCES.md` mit SHA-256 und Quell-URLs; alle Dateien byte-identisch mit den Commons-Originalen.
* Auswahlfenster auf 6 Zeichen begrenzt, mit Zähler und Sperre freier Kästchen; Zeichen 38 px groß in zwei Spalten.
* Druck auf genau eine Seite: `page-break-after` entfernt, Padding auf `body` (5 mm, `border-box`), `line-height` 1.05, `@page { margin: 0 }` unterdrückt Kopf-/Fußzeile; Abschnitte wachsen proportional zum Inhalt.
* Formular ohne Template-Umbau (JS hängt editierbare Bereiche beim Absenden in ein `<form>`, Knöpfe via `form="ba-form"`); Tests: `test_ba_persistenz.py` (21 Tests).

### v3.7 – LDAPs, Schreibgeschützte Rolle, Schnell-Inventur & Aushang (Juli 2026)

* **LDAPs-Authentifizierung**: Vollständige Anbindung an Unternehmens-Directories (Active Directory & OpenLDAP) über sichere SSL/TLS-Socket-Verbindungen (`ldaps://` Port 636 / StartTLS). Automatische Anlegung neuer LDAP-Benutzer mit konfigurierbarer Standardrolle (`LDAP_DEFAULT_ROLE`).
* **Schreibgeschützte Rolle „Lesen“**: Neue feingranulare Benutzerrolle `lesen` für Betrachter. Leser sehen zugewiesene Bereiche, dürfen jedoch keine Daten bearbeiten, löschen, exportieren (Excel/PDF) oder Sicherheitsdokumente herunterladen.
* **📱 Schnell-Inventur-Modus**: Neue touch-optimierte Mobile-Checkliste (`/location/<id>/inventur`) zum schnellen Abhaken und Anpassen von Schrank-Lagermengen direkt vor Ort. Automatische Protokollierung im Audit-Log (`INVENTUR`) und Erfassung des Prüfdatums (`last_inventur_datum`).
* **🖨️ Schrank-Aushang & Druckansicht**: Neue A4-optimierte Druckseite (`/location/<id>/print`) für Schrank-Inhaltsverzeichnisse inkl. GHS-Piktogrammen, Mengenangaben, TRGS 510 Lagerklassen, Notfallhinweisen und QR-Code.
* **Selbstheilende Auto-Migration**: Das System prüft und aktualisiert die SQLite-Datenbank beim Anwendungsstart (`migrate_db.py`) vollautomatisch auf fehlende Spalten, um Serverfehler nach Updates zu verhindern.
* **DSB & IT-Dokumentation**: Neue ausführliche technische Systemdokumentation und Technisch-Organisatorische Maßnahmen (`DATENSCHUTZ_UND_TOM.md`) zur Vorlage beim Datenschutzbeauftragten (DSB).

### v3.6 – Clinical & Clean Design Update (Juli 2026)

*   **Neues UI-Theme**: Das gesamte Design wurde auf ein helles, aufgeräumtes "Clinical & Clean" Theme (Labor/Corporate) umgestellt. 
*   **Verbesserte UI**: Reines Weiß für Inhalts-Karten, tiefe Blau-Töne für primäre Aktionen, eine helle Navigationsleiste und weichere Schatten.

### v3.5 – Mobile & Responsive Update (Juli 2026)

*   **Vollständig Responsives Design**: Die Applikation wurde für die Nutzung auf Smartphones und kleineren Monitoren optimiert.
*   **Dynamische Tabellen**: Unwichtige Tabellenspalten (wie Standort, Menge, Dokumente) werden auf mobilen Geräten automatisch ausgeblendet, um horizontales Scrollen zu vermeiden.
*   **Flexible Layouts**: Suchleisten, Filter und Eingabe-Formulare (inkl. Buttons für Autofill & SDB-Upload) stapeln sich nun auf schmalen Bildschirmen sauber untereinander.
*   **Optimierte Modals**: Modal-Fenster für H- und P-Sätze sind nun in der Höhe begrenzt (`max-height`) und intern scrollbar, sodass sie auch auf Handys jederzeit bedienbar bleiben.

### v3.4 – Gefahrenkategorien & PubChem Optimierung (Juli 2026)

*   **Gefahrenkategorien (CLP)**: Neues Feld für CLP-Gefahrenkategorien (wie z.B. "Met. Corr. 1" oder "Skin Corr. 1A"). Diese können beim Auslesen eines Sicherheitsdatenblatts (SDB) komplett automatisch erkannt und über ein übersichtliches Modal bearbeitet werden.
*   **PubChem Autofill Update**: Die Automatik zum Abrufen von Daten anhand der CAS-Nummer aus der PubChem-Datenbank wurde signifikant verbessert. Es werden nun gezielt europäische Quellen (ECHA / Verordnung (EC) No 1272/2008) bevorzugt, um nur noch die tatsächlich in Europa relevanten GHS-Hinweise abzurufen (verhindert Widersprüche durch weltweite Aggregation).
*   **Aktualisierte P-Sätze**: Die Datenbank für die auswählbaren P-Sätze (Sicherheitshinweise) wurde direkt über *gefahrstoffdaten.de* auf den neusten Stand gebracht.

### v3.3 – QR-Codes, PubChem Autofill & Proxy-Support (Juli 2026)

*   **CAS-Nummer Autofill**: Neue Funktion, mit der sich Gefahrstoffe via PubChem-API anhand der CAS-Nummer automatisch ausfüllen lassen (inkl. Piktogramme, Signalwort, H- & P-Sätze).
*   **QR-Code Generierung**: Für jeden Standort (Unterbereich) kann nun lokal ein QR-Code für den Etikettendruck generiert werden. Beim Scannen öffnet sich die App direkt mit der vorgefilterten Inventarliste.
*   **Proxy-Support**: Integration der `ProxyFix` Middleware für den fehlerfreien Betrieb hinter Reverse-Proxies (wie Nginx/Apache) auf Subdomains.
*   **UI/UX KPI-Dashboard**: Neue Statistik-Kacheln auf der Startseite zur besseren Übersicht über Gesamtbestand, Standorte und abgelaufene Sicherheitsdatenblätter.
*   **Excel Export Styling**: Der Excel-Export formatiert nun automatisch die Spaltenbreiten und setzt fettgedruckte Spaltenüberschriften.

### v3.2 – Docker Fixes, Excel Update & Dokumentation (Juli 2026)

*   **Docker & Unraid Kompatibilität**: Automatischer Switch auf absolute Pfade (`/app/gefahrstoffe.db` und `/app/uploads`) via `RUNNING_IN_DOCKER` Variable. Verhindert Rechteprobleme in Containern, ohne die lokale Ausführung zu beeinträchtigen.
*   **Erweiterter Excel-Export**: Der Excel-Export (`.xlsx`) wurde an den PDF-Export angeglichen und beinhaltet nun Piktogramme (als Textliste), Lagerklassen (LGK), Datum der SDBs sowie Details der Substitutionsprüfungen.
*   **Handbuch**: Ein vollständiges `HANDBUCH.md` mit detaillierter Beschreibung aller Funktionen, Dokumentenzentralen, Freigabe-Workflows (Approve/Reject) und Rollensystem (Admin, Moderator, Benutzer) hinzugefügt.

### v3.1 – Erweiterte Such- & Filterfunktionen (Juni 2026)

*   **Live-Filter**: Neue Dropdowns zum gezielten Filtern nach GHS-Piktogrammen und Signalwörtern in der Gefahrstoff-Übersicht.
*   **Erweiterte Suchleiste**: Die Freitext-Suche bezieht nun auch H-Sätze in die Suche mit ein, parallel zu Name und CAS-Nummer.
*   **UI-Fixes**: Optimiertes Padding für die Suchleiste.

### v3.0 – Security, Auto-Parsing & Glassmorphism UI (Juni 2026)

*   **Sicherheit & Architektur**: Systemweite CSRF-Protection per Flask-WTF, Audit Logs (System-Historie für Admins), und Soft-Delete-Mechanismus für Gefahrstoffe.
*   **SDB Auto-Parsing**: PDF-Inhalte (CAS, EG, Signalwort, H/P-Sätze) werden beim Dateiupload vollautomatisch ausgelesen und in das HTML-Formular injiziert. Intelligente Umbenennung beim Speichern.
*   **Betriebsanweisungen**: Neue globale Übersicht (`/betriebsanweisungen`) für alle hochgeladenen Betriebsanweisungen.
*   **UI/UX (Clinical Glassmorphism)**: Komplettes Redesign in "Clinical/Medical Glassmorphism" mit sanften Blauschattierungen, durchsichtigen Flächen, abgerundeten Karten und modernsten Micro-Animationen.
