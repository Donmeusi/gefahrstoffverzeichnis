# 📘 Benutzerhandbuch: Gefahrstoffverzeichnis

**Version 3.54 · Stand 9. Dezember 2026**

Willkommen im Gefahrstoffverzeichnis. Diese Anwendung verwaltet Gefahrstoffe,
ihre Lagerorte, Sicherheitsdatenblätter und Betriebsanweisungen — und sie
erinnert daran, was als Nächstes zu tun ist.

Dieses Handbuch beschreibt alle Funktionen und das Berechtigungskonzept. Es
setzt keine Vorkenntnisse voraus. Wo eine Angabe rechtlich relevant ist, steht
die Vorschrift dabei, damit Sie sie prüfen können.

---

## 1. Über dieses Handbuch

* **Zielgruppe:** alle Nutzerinnen und Nutzer der Anwendung — vom Auszubildenden
  mit Lesezugriff bis zur Laborleitung.
* **Was es nicht ersetzt:** die *Sicherheitsdatenblätter* und die
  *Betriebsanweisungen* selbst. Dieses Handbuch erklärt die Anwendung, nicht die
  Gefahren einzelner Stoffe.
* **Angaben zur Datenschutz-Dokumentation:** Für den Datenschutzbeauftragten gibt
  es das gesonderte Dokument `DATENSCHUTZ_UND_TOM.md` (Technisch-Organisatorische
  Maßnahmen).

## 2. Erste Schritte

### 2.1 Anmeldung

![Anmeldung](handbuch-bilder/00-login.png)

Rufen Sie die Adresse der Anwendung im Browser auf und melden Sie sich mit
Benutzername und Passwort an. Die Anwendung läuft im Intranet; eine Installation
auf Ihrem Rechner ist nicht nötig.

Nach **fünf Fehlversuchen** ist die Anmeldung für diesen Benutzernamen und
dieses Gerät **15 Minuten gesperrt**. Die Sperre endet von selbst; ein Neustart
der Anwendung hebt sie ebenfalls auf.

### 2.2 Der erste Administrator

Beim allerersten Start ist die Anwendung leer. Der **erste** Account, der über
die Registrierung angelegt wird, erhält Administratorrechte. Diese Rolle kann
später nur ein anderer Administrator ändern (Abschnitt 12.2). Danach ist die
Selbstregistrierung abgeschaltet — weitere Konten legen Administratoren oder
Moderatoren an (siehe Abschnitt 13).

> ⚠️ **Prüfen Sie den Benutzernamen des ersten Kontos.** Er lässt sich später
> zwar ändern, aber die Anmeldung läuft darüber. Bewahren Sie das Passwort
> sicher auf: Ohne einen Administrator kommt niemand mehr in die
> Benutzerverwaltung.

### 2.3 Passwort ändern

Über **Profil** im Konto-Menü oben rechts (am Benutzernamen). Das Passwort muss
mindestens **zwölf Zeichen** haben. Nach der Änderung bleiben alle anderen
Geräte dieses Kontos abgemeldet; die eigene Sitzung läuft weiter. Jede Änderung
wird in der Systemhistorie vermerkt — ohne das Passwort selbst (Abschnitt 14).

Konten, die über **LDAP** angemeldet werden, ändern ihr Passwort im
Verzeichnisdienst, nicht in der Anwendung. Das Profil zeigt dafür einen
entsprechenden Hinweis statt des Formulars.

### 2.4 Abmelden

Über **Logout** im Konto-Menü oben rechts. Schließen Sie den Browser auf
gemeinsam genutzten Geräten zusätzlich, damit die Sitzung nicht
wiederhergestellt wird. Sitzungen enden spätestens nach **zwölf Stunden**; ein
Neustart der Anwendung meldet alle Konten ab.

## 3. Die Oberfläche

![Standortansicht](handbuch-bilder/01-dashboard.png)

### 3.1 Navigation

Die Leiste oben führt zu allen Bereichen. Was Sie sehen, hängt von Ihrer Rolle
ab:

| Menüpunkt | Wofür |
|---|---|
| **Übersicht** | Der Einstieg: die Standortauswahl, bzw. direkt der zuletzt geöffnete Standort |
| **Betriebsanweisungen** | Sammelliste der **hochgeladenen** Betriebsanweisungs-Dokumente |
| **Sicherheitsdatenblätter** | Sammelliste aller Datenblätter mit Aktualitätsstand |
| **Fristen** | Offene Aufgaben, mit der Anzahl im Menüpunkt |
| **Mengenschwellen** | Überschrittene Mengenschwellen nach TRGS 510, mit der Anzahl im Menüpunkt |
| **Verwalten ▾** | Aufklappmenü: **Standorte** (Bereiche und Unterbereiche, QR-Codes, Inventur), **Benutzer** (Benutzerverwaltung) — beide ab Moderator — und **Historie** (Systemhistorie, nur Administrator). Leser sehen diesen Punkt nicht. |
| **Konto-Menü** (oben rechts am Benutzernamen) | Aufklappmenü: **Profil** (eigenes Passwort, offene Freigaben) und **Logout**. Die Zahl offener Freigaben steht als roter Zähler am Benutzernamen. |

Auf schmalen Bildschirmen — auf dem Tablet oder Telefon unter etwa 1200 Pixel —
klappt die Navigation zu einem Menüknopf zusammen. Das Konto-Menü und der
Hell/Dunkel-Knopf bleiben dabei sichtbar.

Die beiden Aufklappmenüs geöffnet:

![Navigationsleiste mit geöffneten Menüs](handbuch-bilder/01b-dashboard-menue.png)

**Hell und dunkel:** Rechts in der Kopfzeile sitzt ein kleiner Knopf mit einem
Mond- (oder Sonnen-)Symbol. Er schaltet die Oberfläche zwischen der hellen und
der dunklen Darstellung um; die Wahl wird im Browser gemerkt. Ohne eigene Wahl
folgt die Anwendung der Einstellung Ihres Betriebssystems. **Ausdrucke sind
davon nicht betroffen** — die Betriebsanweisung und der Standortaushang werden
immer hell gedruckt.

### 3.2 Der Einstieg: ein Standort, nicht das ganze Verzeichnis

Seit Version 3.45 zeigt der Bildschirm **einen Standort** statt aller Stoffe
zusammen. Das ist der wichtigste Unterschied zu früheren Fassungen: Ein
Verzeichnis mit einigen tausend Stoffen wurde im Browser unhandlich, und gelesen
wird ohnehin standortweise.

Was beim Aufruf passiert:

* Wer **genau einen Bereich mit genau einem Standort** sieht, landet sofort dort.
* Alle anderen kommen im **zuletzt geöffneten** Standort an — gemerkt für die
  laufende Sitzung, nicht dauerhaft gespeichert.
* Beim ersten Aufruf, oder wenn die Berechtigung für den gemerkten Standort
  entfallen ist, erscheint die **Standortauswahl**.

![Standortauswahl](handbuch-bilder/01-standortauswahl.png)

Die Standortauswahl listet alle Standorte, die Sie sehen dürfen, nach Bereichen
gruppiert. Je Zeile stehen die Zahl der Gefahrstoffe (einschließlich der
Unter-Standorte) und, falls zutreffend, die Marke **Mengenschwelle**. Von hier
führen zwei Knöpfe weiter: **Stoff suchen** und **Verzeichnis drucken**.

### 3.3 Die Standortansicht

* **Kopfzeile:** Standortpfad, die Zahl der Gefahrstoffe und die Zahl der
  *belegten* Standorte. Daneben die Links **Standort wechseln** und **in allen
  Standorten suchen**. Die fälligen Fristen stehen im Menüpunkt **Fristen**
  (mit Zähler) und in der Fristenliste.
* **Standort-Spalte links:** die Hierarchie Ihrer Bereiche. Ein Klick wechselt
  den Standort; der Bereich selbst ist nur noch Gliederung.
* **Suche und Filter:** Suchfeld für die **angezeigten** Stoffe (Name,
  CAS-Nummer, H-Sätze), Filter nach Signalwort und Piktogrammen. Für die Suche
  über alle Standorte siehe 3.4.
* **Zwei Ansichten:** Tabelle (Liste) und Kacheln — die Wahl wird im Browser
  gemerkt. Die Kacheln werden erst beim Umschalten geladen. In der
  Tabellenansicht lassen sich über **Spalten** einzelne Spalten ausblenden; der
  Name bleibt immer sichtbar.
* **Export:** Alle Stoffe des geöffneten Standorts als Excel-Tabelle oder PDF
  (die Live-Suche und die Filter wirken dabei nicht mit, siehe Abschnitt 10).
* **TRGS-510-Hinweis:** Liegen im Standort Befunde vor, steht über der Tabelle
  ein Hinweis mit der Zahl der Mengen-Befunde und Zusammenlagerungskonflikte;
  die Links führen in die beiden TRGS-510-Seiten.
* **Inventur:** Der Knopf **Inventur** in der Kopfzeile öffnet die
  Schnell-Inventur des angezeigten Standorts (Abschnitt 5.4). Nach dem
  Speichern und über **Zurück** geht es wieder in diese Ansicht.

### 3.4 Suche über alle Standorte

![Suche über alle Standorte](handbuch-bilder/07-suche.png)

Das Suchfeld in der Standortansicht findet nur, was gerade angezeigt wird. Für
die Frage „wo liegt Aceton" gibt es **Übersicht → Stoff suchen** (`/suche`):

* Durchsucht **Name, CAS-Nummer, EG-Nummer und H-Sätze** in allen Standorten,
  die Sie sehen dürfen — fremde Bereiche erscheinen nicht.
* Die Trefferliste nennt zu jedem Stoff den **Standort**, der direkt verlinkt
  ist.
* Angezeigt werden höchstens 200 Treffer; die Gesamtzahl steht darüber
  („5 Treffer, die ersten 2 werden gezeigt"). Für ein vollständiges Ergebnis
  nehmen Sie einen genaueren Suchbegriff oder das gedruckte Verzeichnis.

### 3.5 Verzeichnis drucken

![Gesamtverzeichnis drucken](handbuch-bilder/08-verzeichnis-druck.png)

**Übersicht → Verzeichnis drucken** (`/verzeichnis/druck`) erzeugt das
**vollständige** Gefahrstoffverzeichnis als Druckseite:

* Seite 1 trägt Titel, Stand, die Zahl der Standorte und Gefahrstoffe sowie ein
  **Inhaltsverzeichnis** mit der Stoffzahl je Standort.
* Danach beginnt **jeder Standort auf einer neuen Seite** mit eigener Kopfzeile.
  So lässt sich das Verzeichnis abschnittsweise abheften.
* Innerhalb eines Standorts sind die Stoffe nach Namen sortiert; der
  Unter-Standort und der Lagerort stehen in der Zeile.
* **Gedruckt wird nur, was Ihr Konto sehen darf.** Administratoren erhalten das
  vollständige Verzeichnis, Moderatoren ihre eigenen und zugewiesenen Bereiche,
  Benutzer und Leser ihre Bereiche.
* Standorte ohne Gefahrstoffe stehen ausdrücklich mit „keine Gefahrstoffe
  eingetragen" im Verzeichnis. Ein Verzeichnis, das einen Standort
  verschweigt, wäre irreführend.

### 3.6 Was Sie sehen — und was nicht

Sie sehen nur Gefahrstoffe aus Ihren Bereichen und die, die Sie selbst angelegt
haben. Das gilt überall in der Anwendung, auch für Exporte und die Fristenliste.

## 4. Gefahrstoffe verwalten

### 4.1 Anlegen

![Gefahrstoff anlegen](handbuch-bilder/02-gefahrstoff-anlegen.png)

**Standortansicht → Neuer Gefahrstoff** (oder `/add`). Das Formular ist in vier
Abschnitte gegliedert:

1. **Grunddaten** — Name (Pflicht), CAS-Nummer, EG-Nummer
2. **Gefahrenhinweise (GHS)** — Gefahrenkategorien, Signalwort, H- und P-Sätze,
   Piktogramme
3. **Bestand & Lagerung** — Menge und Einheit, Lagerklasse, Standort, Lagerort
4. **Dokumente** — Sicherheitsdatenblatt, Betriebsanweisung,
   Gefährdungsbeurteilung (jeweils als PDF, DOC oder DOCX)

### 4.2 Die Felder im Einzelnen

| Feld | Bedeutung |
|---|---|
| **Name** | Bezeichnung, wie sie im Verzeichnis erscheint. Pflichtfeld. |
| **CAS-Nummer** | Eindeutige Nummer des Stoffes (z. B. `67-64-1` für Aceton). |
| **EG-Nummer** | Nummer aus dem europäischen Stoffverzeichnis. |
| **Gefahrenkategorien** | Einstufung nach CLP (z. B. „Entzündbare Flüssigkeiten"). |
| **Signalwort** | „Gefahr" oder „Achtung" — abhängig von der Einstufung. |
| **H-Sätze** | Gefahrenhinweise, z. B. `H225` („Flüssigkeit und Dampf leicht entzündbar"). |
| **P-Sätze** | Sicherheitshinweise, z. B. `P210` („Von Hitze fernhalten"). |
| **Piktogramme** | Die rot-umrandeten GHS-Symbole. Mehrfachauswahl. |
| **Menge / Einheit** | Bestandsmenge, z. B. `2,5` Liter. |
| **Lagerklasse** | LGK nach TRGS 510 (z. B. `3`, `8B`, `5.1B`). Grundlage der Zusammenlagerungsprüfung. |
| **Standort** | Bereich und Unterbereich aus der Standortverwaltung. |
| **Lagerort** | Freitext für die Feinheit, z. B. „Schrank 2, Fach A". |
| **Datum SDB** | Datum des Sicherheitsdatenblatts. Steuert die Frist (Abschnitt 8). |
| **Substitutionsprüfung** | „Ja" (Ersatzstoff vorhanden) oder „Nein" (keiner möglich), dazu **„Zuletzt geprüft am"**. |
| **Ersatzstoff / Begründung** | Je nach Auswahl: welcher Ersatzstoff, oder warum keiner möglich ist. |

H- und P-Sätze wählen Sie über ein Auswahlfenster: Klicken Sie in das Feld, dann
öffnet sich eine durchsuchbare Liste. Sie können die Sätze auch direkt tippen.

### 4.3 Automatisches Ausfüllen

Die Anwendung nimmt Ihnen die Tipparbeit ab:

**Sicherheitsdatenblatt auslesen.** Laden Sie im oberen Feld ein
SDB-PDF hoch und klicken auf **Ausfüllen**. Die Anwendung liest CAS- und
EG-Nummer, Signalwort, Piktogramme sowie H- und P-Sätze aus dem PDF. Das
funktioniert beim Anlegen und beim Bearbeiten eines Gefahrstoffs.

Zu jedem übernommenen Wert zeigt die Anwendung, **wo er im Dokument steht**
(Abschnitt und Seite). Darunter erscheinen Hinweise, wenn etwas unsicher ist –
etwa wenn das SDB keine Gefahrenkategorien nennt und sie aus den H-Sätzen
abgeleitet wurden, oder wenn die Einstufung von Anhang VI der CLP-Verordnung
abweicht. Bereits ausgefüllte Felder werden **nicht überschrieben**; weicht das
Datenblatt ab, steht der Unterschied als Konflikt im Ergebnis.

Findet die Anwendung im PDF keinen Text (typisch für einen Scan ohne
Textebene), sagt sie das und füllt nichts aus. Bitte dann das Original-PDF des
Herstellers verwenden.

**CAS-Nummer nachschlagen.** Tippen Sie eine CAS-Nummer ein und klicken auf
**Autofill**. Die H-Sätze, Gefahrenkategorien, Piktogramme und das Signalwort
kommen dann aus **Anhang VI der CLP-Verordnung** (die amtliche Liste der
harmonisierten Einstufungen, mitgeliefert in der Anwendung). Der Knopf zeigt
danach **„Fertig! (amtlich)"**. Steht der Stoff nicht in Anhang VI — das ist bei
selbsteingestuften Stoffen der Normalfall —, wird die Einstufung aus den
PubChem-Daten abgeleitet und der Knopf zeigt **„Fertig! (abgeleitet)"**.

Die **P-Sätze** sind nicht amtlich harmonisiert; sie werden vom Hersteller
ausgewählt. Die Anwendung holt sie deshalb in beiden Fällen von PubChem. Die
**deutsche Bezeichnung** kommt aus Wikidata. Gibt es dort mehrere (zu Salzsäure
etwa „Chlorwasserstoff" und „Salzsäure"), erscheint eine Auswahl. Ist Wikidata
nicht erreichbar, wird ersatzweise die amtliche — dann englische — Bezeichnung
angeboten; die Rückfrage sagt das dazu.

> ⚠️ **Zum Autofill:** Beim Autofill überträgt die Anwendung die CAS-Nummer an
> **PubChem** (P-Sätze, Ersatzdaten) und an **Wikidata** (deutscher Name) —
> auch dann, wenn der Stoff in Anhang VI steht. Nur die amtliche Einstufung
> selbst liegt lokal. Ohne Netzzugriff füllt Autofill deshalb zwar H-Sätze,
> Gefahrenkategorien, Piktogramme und Signalwort aus Anhang VI, aber keine
> P-Sätze; die Bezeichnung bleibt dann englisch. Die Anwendung selbst lädt
> sonst **keine** externen Ressourcen. Wenn Ihr Betrieb keine Verbindung nach
> außen zulassen will, lassen Sie das Feld von Hand ausfüllen oder nutzen Sie
> das SDB-Auslesen, das vollständig lokal arbeitet.

**Immer prüfen.** Beide Verfahren liefern Vorschläge, keine Gewissheit. Lesen Sie
besonders Signalwort, H-Sätze und Piktogramme gegen das Original nach — sie
bestimmen den Inhalt der Betriebsanweisung.

### 4.4 Ansehen, Bearbeiten, Kopieren, Verschieben

![Gefahrstoff-Detail](handbuch-bilder/03-gefahrstoff-detail.png)

* **Ansehen:** Klick auf den Namen. Die Detailansicht zeigt alle Angaben, die
  angehängten Dokumente und — falls vorhanden — Zusammenlagerungshinweise.
* **Bearbeiten:** Bleistiftsymbol. Zuständig sind alle, die den Stoff verwalten
  dürfen (siehe Abschnitt 12).
* **Kopieren:** Erzeugt einen vollständigen zweiten Eintrag für einen anderen
  Standort. Lagerklasse, Gefahrenkategorien und die Substitutionsprüfung werden
  mitgenommen.
* **Verschieben:** Ändert nur den Standort des Stoffes.

### 4.5 Löschen und Archivieren

Gefahrstoffe werden beim Löschen **nicht** entfernt, sondern archiviert
(`is_deleted`) — sie verschwinden aus allen Listen, bleiben aber in der Datenbank
und in der Systemhistorie.

> **Wiederherstellen:** Administratoren holen einen gelöschten Stoff in der
> **Systemhistorie** zurück (Abschnitt 14): Neben dem Lösch-Eintrag steht der
> Knopf **Wiederherstellen**. Der Stoff ist danach wieder sichtbar — an seinem
> bisherigen Standort, sofern dieser noch existiert; wurde der Standort
> inzwischen gelöscht, steht er ohne Standort da. Benutzer und Moderatoren
> können nicht wiederherstellen; sie wenden sich an einen Administrator.
> Prüfen Sie trotzdem vor dem Löschen, ob der Stoff nicht besser verschoben
> oder korrigiert wird.

## 5. Standorte, QR-Codes und Inventur

### 5.1 Aufbau

Standorte sind hierarchisch: **Bereiche** (z. B. „Laborgebäude A") enthalten
**Unterbereiche** (z. B. „Raum 102 – Chemikalienschrank"), und Unterbereiche
können weitere Unterbereiche enthalten. **Wer einen Bereich anlegt, wird sein
Besitzer.** Diese Zuordnung entsteht beim Anlegen und lässt sich in der
Oberfläche nicht nachträglich ändern; Bereiche aus früheren Fassungen gehören
dem ersten Administrator.

Bereiche und Unterbereiche legen Sie unter **Standorte** an (ab Moderator). Oben
wählen Sie mit einem Umschalter, ob Sie einen **Bereich** oder einen
**Unterbereich** anlegen; ein Unterbereich braucht dabei einen übergeordneten
Standort. Darunter stehen die vorhandenen Standorte als Baum — die
Verschachtelung ist an der Einrückung zu erkennen. Ein Klick auf die Stoffzahl
eines Unterbereichs öffnet dessen Schnell-Inventur.

### 5.2 QR-Codes

Für jeden Unterbereich lässt sich in der Standortverwaltung ein QR-Code als
druckbare Ansicht erzeugen. Hängen Sie ihn am Schrank aus: Wer ihn mit der
Telefonkamera scannt, landet direkt in der auf diesen Standort gefilterten Liste
— einschließlich der Unter-Standorte, falls der Unterbereich solche hat. Der
Code wird lokal erzeugt.

### 5.3 Schrank-Aushang

Über das Druckersymbol neben einem Unterbereich in der Standortverwaltung
entsteht eine druckfertige A4-Seite mit dem Inhalt dieses Schranks:
Gefahrstoffe mit Piktogrammen, Mengen, Lagerklassen, Notfallhinweisen und
QR-Code.

![Schrank-Aushang](handbuch-bilder/05-schrank-aushang.png)

### 5.4 Schnell-Inventur

Die Inventur ist für die Bedienung am Telefon gedacht: große Kästchen zum
Abhaken, Mengen direkt korrigierbar. Wer die Inventur durchführt, wird mit Datum
am Stoff vermerkt — und die Inventurfrist beginnt von vorn (Abschnitt 8).

Es gibt zwei Wege hinein: den Knopf **Inventur** in der Kopfzeile der
Standortansicht (Abschnitt 3.3) und die Stoffzahl eines Unterbereichs in der
Standortverwaltung. Beide öffnen die Inventur genau dieses Unterbereichs; die
Standortansicht führt danach auch wieder dorthin zurück.

### 5.5 Einen Standort löschen — was dabei passiert

> ⚠️ **Dieser Punkt hat Folgen, die man kennen muss.** Beim Löschen eines
> Standorts werden die enthaltenen **Gefahrstoffe nicht gelöscht**. Sie verlieren
> nur ihre Zuordnung.

* Beim Löschen eines **Bereichs** verschwinden alle seine Unterbereiche mit.
* Die Gefahrstoffe bleiben erhalten und stehen danach **ohne Standort** da.
* **Die Folge:** Ein Gefahrstoff ohne Standort ist nur noch für seinen
  **Ersteller** und für Administratoren sichtbar. Alle anderen, die vorher über
  den Bereich Zugriff hatten, sehen ihn danach nicht mehr.
* Die Systemhistorie hält fest, wie viele Unterbereiche und Gefahrstoffe
  betroffen waren.

Prüfen Sie deshalb vor dem Löschen, ob die Stoffe vorher verschoben werden
sollten.

## 6. Betriebsanweisungen

Die Betriebsanweisung ist nach §14 GefStoffV vorgeschrieben und die Grundlage
jeder Unterweisung. Die Anwendung erzeugt sie aus den Stoffdaten und lässt sie
anpassen.

![Betriebsanweisung](handbuch-bilder/06-betriebsanweisung.png)

### 6.1 Aufrufen

In der Detailansicht eines Gefahrstoffs öffnet der Knopf **Betriebsanweisung**
die Anweisung; auf der geöffneten Seite druckt **Betriebsanweisung drucken /
als PDF speichern** sie aus. Die erzeugte Anweisung gibt es für **jeden**
Gefahrstoff, auch ohne hochgeladenes Dokument.

Der Menüpunkt **Betriebsanweisungen** zeigt dagegen nur Stoffe, an denen ein
**hochgeladenes** Dokument hängt (PDF, DOC oder DOCX). Das ist die Sammelliste
der abgelegten Dateien, nicht der erzeugbaren Anweisungen. Wie die Liste der
Sicherheitsdatenblätter hat sie eine Live-Suche nach dem Stoffnamen.

### 6.2 Inhalte bearbeiten

Klicken Sie auf einen Text, um ihn zu ändern — Tätigkeit, H-Sätze,
Schutzmaßnahmen, Verhalten beim Verschütten, bei Brand, Erste Hilfe und
Entsorgung. Die Felder sind direkt auf der Seite schreibbar.

Nicht bearbeitbar sind **Arbeitsbereich und Stoffname**: Beide kommen live aus
der Datenbank. So bleibt die Anweisung richtig, wenn ein Stoff später umbenannt
oder verschoben wird.

### 6.3 Gebotszeichen

Bis zu **sechs** Gebotszeichen (blau-weiße Symbole, z. B. Augenschutz,
Schutzhandschuhe) wählen Sie über das Auswahlfenster. Der Zähler zeigt, wie viele
noch frei sind.

### 6.4 Unterschrift

Unter „Unterschrift" öffnet ein Klick ein Feld mit zwei Möglichkeiten:

* **Zeichnen** mit Maus oder Finger — wird als Bild gespeichert.
* **Namen eintragen** — erscheint im Ausdruck als „gez. M. Mustermann".

Eine bereits gesetzte Unterschrift lässt sich im selben Fenster über
**Unterschrift entfernen** wieder löschen.

Ist keine Unterschrift gesetzt, bleibt im Ausdruck ein leeres umrandetes Feld
stehen — die Zeile zum handschriftlichen Unterschreiben.

> **Rechtsnatur:** Eine gezeichnete oder eingetippte Unterschrift ist eine
> *einfache* elektronische Signatur im Sinne von eIDAS, **keine qualifizierte
> (QES)**. Eine Identitätsprüfung findet nicht statt. Für die interne
> Dokumentation ist das üblich; verlangt eine Nachweispflicht eine QES, reicht
> es nicht.

### 6.5 Speichern und Zurücksetzen

**Speichern** legt die Texte, Gebotszeichen und die Unterschrift am Gefahrstoff
ab. **Zurücksetzen** stellt die Standardwerte wieder her. Beides wird in der
Systemhistorie vermerkt — der Inhalt der Unterschrift steht dort **nicht**.

### 6.6 Drucken

**Betriebsanweisung drucken / als PDF speichern** erzeugt den Ausdruck: eine
A4-Seite, ohne Kopf- und Fußzeile des Browsers.

> ⚠️ **Wenn der Ausdruck schwarzweiß herauskommt:** Prüfen Sie zuerst, ob im
> Druckdialog unter „Weitere Einstellungen" die **Hintergrundgrafiken**
> angehakt sind. Die Farben der Anweisung kommen überwiegend aus
> Hintergrundflächen; ohne diesen Haken druckt der Browser sie weiß. Die
> Unterscheidung: bleibt der **rote Rahmen** rot und nur Balken und Felder sind
> weiß, war es diese Einstellung. Ist **alles** dunkelgrau, steht der Drucker
> oder der Dialog auf Graustufen — dann hilft nur eine Änderung dort.

## 7. Sicherheitsdatenblätter

Die Sammelliste unter **Sicherheitsdatenblätter** zeigt alle hinterlegten
Datenblätter mit ihrem Alter:

| Anzeige | Bedeutung |
|---|---|
| **Aktuell** (grün) | jünger als 3 Jahre |
| **Aktualisierung prüfen** (gelb) | 3 Jahre und älter |
| **Dringend aktualisieren** (rot) | 5 Jahre und älter |
| **Kein Datum erfasst** | Dokument vorhanden, aber ohne Datum |

Stoffe **ohne** hinterlegtes Datenblatt erscheinen in dieser Liste nicht — sie
stehen aber in der Fristenliste (Abschnitt 8). Ein Gefahrstoff ohne
Sicherheitsdatenblatt sollte nicht in Gebrauch sein. Über das Suchfeld über der
Liste lassen sich die Einträge nach dem Stoffnamen filtern.

## 8. Fristen — was zu tun ist

![Fristen](handbuch-bilder/04-fristen.png)

Die Seite **Fristen** sammelt die offenen Aufgaben aus Ihren Gefahrstoffen, die
dringlichsten zuerst. Jede Zeile hat für schreibberechtigte Rollen einen Knopf,
der direkt zur erledigenden Aktion führt; die Rolle Lesen sieht die Liste ohne
diese Knöpfe. Die Zahl im Menüpunkt entspricht der Anzahl der Zeilen.

### 8.1 Wann etwas fällig ist

| Prüfung | Frist | Was zu tun ist |
|---|---|---|
| Sicherheitsdatenblatt | Datum 3 Jahre und älter | „SDB-Datum eintragen" → neues Datum setzt die Frist zurück |
| Sicherheitsdatenblatt | Datum 5 Jahre und älter (dringend) | ebenso |
| Kein Sicherheitsdatenblatt | immer fällig | Dokument am Gefahrstoff hinterlegen |
| Dokument ohne Datum | immer fällig | Datum nachtragen |
| Substitutionsprüfung | keine Prüfung dokumentiert | **als Zahl**, siehe unten |
| Substitutionsprüfung | Prüfung vermerkt, aber ohne Datum | Datum nachtragen |
| Substitutionsprüfung | letzte Prüfung 24 Monate und älter | Datum der erneuten Prüfung eintragen |
| Inventur | jüngste Inventur des Lagerabschnitts (Unterbereichs) älter als 12 Monate — oder noch nie | „Inventur starten" → die Inventur setzt das Datum |

### 8.2 Zeile oder Zahl — der Unterschied

**„Noch nie geprüft" erscheint als Zahl, nicht als Zeile.** Wäre jeder Stoff ohne
Substitutionsprüfung eine eigene Zeile, würde die Liste bei einem gewachsenen
Verzeichnis unbrauchbar. Die Zahl steht unter der Substitutions-Kachel
(„12 noch nie geprüft") und zählt **nicht** in die Kachelzahl hinein — diese
bleibt die Zahl der Zeilen, damit Kachel und Liste zusammenpassen.

Die Kachel **„Veraltete SDBs"** auf dem Dashboard ist entfallen — die Fristen
stehen als Menüpunkt in der Kopfzeile (mit Zähler). Oben auf der Fristenseite
stehen die veralteten Sicherheitsdatenblätter, die fehlenden Dokumente, die
offenen Substitutionsprüfungen und die fälligen Inventuren, jeweils als Kachel
mit der Zahl der Zeilen.

### 8.3 Woher die Intervalle kommen — bitte genau lesen

* **Sicherheitsdatenblatt: 3 und 5 Jahre.** Die Anwendung mahnt nach drei Jahren
  zur Prüfung und nach fünf Jahren dringend. Ein gesetzliches Intervall gibt es
  dafür nicht — der Hersteller muss das Datenblatt aktualisieren, wenn sich
  etwas ändert. Die Werte sind betriebliche Konvention.
* **Inventur: 12 Monate.** Ebenfalls betriebliche Konvention; passen Sie sie an
  Ihre Praxis an.
* **Substitutionsprüfung: 24 Monate.** §7 GefStoffV verlangt die Prüfung und ihre
  Dokumentation, TRGS 600 beschreibt das Vorgehen. Wiederholt wird sie bei neuen
  Erkenntnissen, nicht nach festen Jahren. Die 24 Monate sind **eine interne
  Konvention dieses Betriebs, keine Vorschrift**.
* **Der Fall „nie geprüft" ist dagegen keine Konvention**, sondern eine Lücke:
  §7 verlangt die Prüfung für jeden Gefahrstoff.

Die Werte stehen als Konstanten im Programm (`SDB_FRIST_JAHRE`,
`SDB_DRINGEND_JAHRE`, `INVENTUR_FRIST_MONATE`, `SUBSTITUTION_FRIST_MONATE`) und
lassen sich an einer Stelle ändern.

## 9. Mengenschwellen (TRGS 510)

Die Seite **Mengenschwellen** prüft, ob in einem Lagerabschnitt die Mengen
zusammen so groß werden, dass eine Lagerung außerhalb eines Lagers nicht mehr
zulässig ist. Die Zahl im Menüpunkt entspricht der Anzahl der Befunde.

Oben lässt sich ein **Lagerabschnitt** wählen; **Alle Lagerabschnitte** zeigt
die Gesamtliste. Die Auswahl filtert Liste, Kennzahlen und Maßnahmenkarten;
der Zähler im Menü bleibt die Gesamtzahl. Geprüft wird der gewählte Abschnitt
selbst — Stoffe in Unter-Standorten zählen nicht mit.

Seit v3.51 hat die Seite eine zweite Registerkarte **Zusammenlagerung** (9.5):
Sie prüft, ob die Lagerklassen der Stoffe im selben Lagerabschnitt zusammen
gelagert werden dürfen.

### 9.1 Wovon die Prüfung ausgeht

* **Bezugsebene ist der Lagerabschnitt** — in der Anwendung der **Unterbereich**
  des Standorts (Schrank, Regal, Fach). Nicht der einzelne Stoff zählt, sondern
  die Summe aller Stoffe im selben Unterbereich. Zwei Stoffe, die einzeln unter
  der Grenze liegen, können zusammen darüber liegen.
* **Zuordnung über die H-Sätze**, ersatzweise über die Lagerklasse. Das ist die
  Systematik der TRGS 510: die Kleinmengen hängen an der Einstufung, nicht an
  der Lagerklasse. Nur wenn ein Stoff keinen passenden H-Satz trägt, greift
  seine Lagerklasse.
* Geprüft werden die **Kleinmengen** (bis hierher gilt die Lagerung als
  Kleinmenge) und — wo die TRGS eine nennt — die **Zusatzschwellen** (ab hier
  greifen zusätzliche Schutzmaßnahmen), außerdem die **Gesamtmenge** aller
  Kleinmengen im geprüften Lagerabschnitt (1.500 kg). Die TRGS-510-Grenze gilt
  je **Brandabschnitt**; liegen mehrere Lagerabschnitte in einem Brandabschnitt,
  sind sie zusammen zu betrachten. Das kann die App nicht automatisch — sie
  prüft je Lagerabschnitt und nennt die Grenze in der Maßnahmenkarte.

### 9.2 Die drei Arten von Befund

| Befund | Bedeutung |
|---|---|
| **Kleinmenge überschritten** | Die Menge liegt über der Kleinmenge der Gruppe — Lagerung nur noch im Lager zulässig |
| **Zusätzliche Schutzmaßnahmen erforderlich** | Die Zusatzschwelle der Gruppe ist erreicht (z. B. entzündbare Flüssigkeiten Kat. 1/2 ab 200 kg, Kat. 3 ab 1.000 kg) |
| **Gesamtmenge über 1.500 kg** | Alle Kleinmengen des Lagerabschnitts zusammen überschreiten die Obergrenze |

Die Liste zeigt je Zeile den Lagerabschnitt, die Gruppe, die erreichte Menge im
Verhältnis zur Kleinmenge und die betroffenen Stoffe. Nur überschrittene
Schwellen erscheinen — eingehaltene Gruppen stehen nicht in der Liste.

### 9.3 Was die Prüfung nicht kann — bitte lesen

* **Liter werden wie Kilogramm gerechnet** (1 L = 1 kg). Die Anwendung kennt
  keine Dichte; ein entsprechendes Feld gibt es bewusst nicht. Bei Flüssigkeiten
  mit deutlich anderer Dichte ist das eine Näherung.
* **„Stück“ zählt nicht mit.** Stoffe in Stück-Einheit und Stoffe ohne erfasste
  Menge gehen in keine Summe ein. Ihre Zahl steht im Kopfbereich der Seite
  („… Stoff(e) ohne rechenbare Menge“), damit die Lücke sichtbar bleibt.
* **Die Gebindezahl kennt die Anwendung nicht.** Einige Zeilen der Tabelle 1
  sind zusätzlich an die Zahl der Gebinde geknüpft (Gase: „und > 1 Flasche“,
  Kartuschen und Aerosole: „oder > 50 Stück“). Solche Fälle werden allein über
  die Masse geprüft — das kann zu wenig melden. Der Hinweis steht an der
  betroffenen Zeile.
* **Die Werte sind eine Arbeitshilfe, kein Ersatz für die
  Gefährdungsbeurteilung.** Maßgeblich ist der Text der TRGS 510 in der jeweils
  geltenden Fassung. Die Zahlen stehen in `mengenschwellen.py`, jede mit
  Quellenangabe, und wurden am 04.10.2026 gegen Tabelle 1 der amtlichen Fassung
  (Ausgabe Dezember 2020) abgeglichen.

Ein Hinweis auf überschrittene Mengenschwellen erscheint auch auf der
Detailseite eines Stoffes — dort aber nur, wenn **dieser** Stoff am Befund
beteiligt ist (oder es um die Gesamtmenge des Abschnitts geht) — und als
Symbol in der Übersicht neben dem Stoffnamen.

### 9.4 Prüfung beim Anlegen und Bearbeiten

Die Prüfung greift nicht nur auf der Mengenschwellen-Seite, sondern auch dort,
wo die Menge entsteht:

* **Nach dem Speichern** erscheint eine Meldung, wenn der Lagerabschnitt eine
  Schwelle überschreitet. Sie **blockiert nichts** — gespeichert wird, was Sie
  eingetragen haben.
* **Während des Ausfüllens** zeigt das Formular unter den Feldern eine
  Hinweisbox, die beim Ändern von Menge, Einheit, H-Sätzen, Lagerklasse oder
  Standort neu rechnet — auch nach einem SDB-Autofill. Sie bezieht die bereits
  im Lagerabschnitt liegenden Stoffe ein; beim Bearbeiten wird der bearbeitete
  Stoff nicht doppelt gezählt.
* Die Box braucht JavaScript. Ist es abgeschaltet, bleibt sie einfach leer; die
  verbindliche Liste steht weiterhin auf der Seite **Mengenschwellen**.

### 9.5 Zusammenlagerung (TRGS 510)

Seit v3.52 tragen beide TRGS-510-Seiten denselben Kopf: ein Teal-Band mit dem
Kicker **TRGS 510 · Lagerung**, einen gemeinsamen Titelbereich und ein Register
für den Wechsel zwischen **Mengenschwellen** und **Zusammenlagerung**. Auf den
Mengenschwellen fasst eine Statuszeile die Lage zusammen („Handlungsbedarf: …"
oder „Kein Handlungsbedarf"); die linke Kante der Kacheln und Tabellenzeilen
zeigt den Schweregrad, eine Legende erklärt die Farben. Der Methodenhinweis ist
zugeklappt und öffnet sich auf Klick.

Die Registerkarte **Zusammenlagerung** beantwortet die zweite Frage der
TRGS 510: Nicht nur die Menge, sondern auch die **Kombination der
Lagerklassen** entscheidet, ob Stoffe im selben Lagerabschnitt stehen dürfen.

**Aufbau der Seite**

* Oben wählen Sie einen **Lagerabschnitt**. Geprüft werden die Stoffe, die
  dort direkt liegen — dieselbe Ebene wie bei den Mengenschwellen.
* Die Befunde sind **nach Lagerklassenkombination gruppiert**, nicht je
  Stoffpaar: „LGK 3 × LGK 5.1B: Auflagen Nr. 4, betroffen: Aceton, …".
* Darunter steht die vollständige **Tabelle 12** mit allen 24 Lagerklassen.
  Über das Auswahlfeld lassen sich Zeile und Spalte einer Klasse hervorheben;
  die Zahlen verweisen auf die Erläuterungen 1–8 unterhalb der Tabelle.

**Was die Zeichen bedeuten**

| Zeichen | Bedeutung |
|---|---|
| **+** | Zusammenlagerung erlaubt |
| **−** | Separatlagerung erforderlich: unterschiedliche Lagerabschnitte mit mindestens 90 min Feuerwiderstand |
| **1–8** | eingeschränkt erlaubt; die Erläuterung mit dieser Nummer nennt die Bedingungen |

Ein anderes Regal im selben Raum genügt bei **−** nicht. Die Erläuterungen
nennen u. a. Höchstzahlen für Druckgasbehälter (Nr. 2 und 3), die Bedingungen
der Tabellen 13 und 14 für Mengen und Brandschutz (Nr. 4, 7 und 8) sowie das
Verbot zusätzlicher brennbarer Materialien (Nr. 5).

**Unvollständige Lagerklassen**

Eine Angabe wie „8" ist nicht eindeutig — gemeint ist „8A" oder „8B".
Solche Stoffe gehen in keine Paarprüfung ein und werden auf der Seite
ausdrücklich unter **Nicht geprüft** genannt, ebenso Stoffe ohne Lagerklasse.
Seit v3.51 lehnt das Stoffformular unvollständige Angaben beim Speichern ab
und normalisiert die Schreibweise („8a" wird zu „8A").

**Grenzen — bitte lesen**

* Die Matrix bewertet das **Lagerklassenpaar**, nicht die Verträglichkeit
  jedes konkreten Produktpaars. Sicherheitsdatenblatt (Abschnitte 7 und 10),
  H-/EUH-/P-Sätze und die Gefährdungsbeurteilung bleiben maßgeblich.
* Die Bedingungen der Erläuterungen (Gebindezahlen, Brandmelde- und
  Löschanlagen, Feuerwehr-Eintreffzeit, brennbare Materialien) kann die App
  nicht prüfen. Sie nennt sie, behauptet aber keine Einhaltung.
* Die Mengenangabe auf der Seite ist eine Näherung (Liter werden wie
  Kilogramm gerechnet). Unter 200 kg greifen die Maßnahmen des Abschnitts 13
  grundsätzlich nicht (TRGS 510 Nr. 13.1 Abs. 2), außer bei Sondervorschriften.
* Quelle ist **TRGS 510, Abschnitt 13.3, Tabelle 12**, Ausgabe Dezember 2020,
  Fassung 16.02.2021; die Matrix wurde am 08.12.2026 gegen die amtliche
  BAuA-PDF abgeglichen. Maßgeblich bleibt die jeweils geltende Fassung.

### 9.6 Erklärungen und Maßnahmen auf der Seite

Unter den Kennzahlen erklärt **Was bedeuten die Stufen?** die drei Stufen in
kurzen Absätzen: Kleinmenge, Zusatzschwelle und Gesamtmenge. Damit stehen die
Fachbegriffe nicht mehr allein neben der Zahl.

Unter der Arbeitsliste stehen die **Maßnahmenkarten**. Sie erscheinen nur für
die Stoffgruppen, die in den aktuellen Befunden vorkommen:

* **Allgemeine Maßnahmen im Lager** (TRGS 510 Abschnitt 5): Zugang und
  Unterweisung, Lagerordnung, Kennzeichnung, standsichere Lagerung,
  Beleuchtung/Belüftung, Notfall-Ausrüstung, Alarmierung und Fluchtwege,
  PSA/Hygiene/Erste Hilfe, Kontrollen.
* **Stoffartspezifische Karten** für entzündbare Flüssigkeiten (Abschnitt 12),
  oxidierende Stoffe (9), akut toxische Stoffe (8), CMR- und
  zielorgantoxische Stoffe (7), Gase unter Druck (10), Druckgaskartuschen und
  Aerosole (11), Brandschutz (6), besondere Gefahrstoffe (6/7) sowie die
  Gesamtmenge im Brandabschnitt.

Statuszeile und jede Befundzeile führen über **Maßnahmen** direkt zu den
Karten. Die Abschnittsnummern in den Punkten ermöglichen das Nachlesen im
amtlichen Text. Die Karten sind eine **Arbeitshilfe**; maßgeblich bleiben
Gefährdungsbeurteilung, Sicherheitsdatenblatt und die örtlichen Gegebenheiten.
Die App prüft die Einhaltung der Maßnahmen nicht.

## 10. Suche, Filter und Exporte

* **Suche in der Standortansicht**: Name, CAS-Nummer, H-Sätze — nur in den
  angezeigten Zeilen.
* **Suche über alle Standorte** (Kapitel 3.4): Name, CAS-, EG-Nummer, H-Sätze,
  mit Standortspalte.
* **Filter**: Signalwort und Piktogramme, kombinierbar mit der Suche.
* **Standortwechsel**: über die Standort-Spalte links oder **Standort wechseln**
  in der Kopfzeile.
* **Excel-Export**: alle Spalten des geöffneten Standorts, auch
  Substitutionsprüfung und Lagerklasse.
* **PDF-Export**: druckfertige Liste des geöffneten Standorts.

Exportiert wird der **gerade geöffnete Standort** mit allen Stoffen darin —
einschließlich seiner Unter-Standorte. Die Live-Suche und die Filter
(Signalwort, Piktogramme) wirken nur auf die Tabelle im Browser und ändern den
Export **nicht**. Wer eine gefilterte Auswahl braucht, nutzt das gedruckte
Verzeichnis je Standort (Abschnitt 3.5) oder filtert die Exportdatei. Die Rolle
`Lesen` darf nicht exportieren.

### 10.1 Import aus Excel oder CSV

Über die Schaltfläche **Import** in der Standortansicht (neben „Neuer Gefahrstoff")
lassen sich Stoffe aus einer Tabelle übernehmen. Es sind zwei Schritte:
hochladen und prüfen, dann auswählen und übernehmen. **Gespeichert wird erst
nach Ihrer Bestätigung** — im ersten Schritt passiert nichts.

**Die Datei.** `.xlsx`, `.xlsm` oder `.csv`, bis 5 MB und 5000 Zeilen. Die
Kopfzeile muss nicht in der ersten Zeile stehen; Titelzeilen und Deckblätter
davor stören nicht. Bei einer Arbeitsmappe mit mehreren Blättern wird das Blatt
mit der passendsten Tabelle gelesen, nicht einfach das erste. Deutsches Excel
schreibt CSV mit Semikolon; das wird erkannt, Sie müssen beim Speichern nichts
umstellen. Das alte Format `.xls` wird nicht unterstützt — bitte als `.xlsx`
speichern.

**Die Spalten.** Die Beschriftungen dürfen heißen, wie sie in Ihrem Verzeichnis
heißen: „Produkt", „Stoff", „Stoffname" oder „Handelsname" für den Namen,
„CAS-Nr." oder „CAS" für die Nummer, „Raum" oder „Lagerplatz" für den Lagerort,
„Datum SDB" oder „SDB-Datum" für das Datum, „Arbeitsbereich" für den Standort
und so weiter. Auch einzelne Wörter in einer längeren Beschriftung genügen
(„Produktbezeichnung nach CLP"). Eine Spalte mit unbekannter Beschriftung wird
übersprungen und in der Vorschau genannt — nichts wird stillschweigend
verworfen. Die Reihenfolge der Spalten ist beliebig.

**Wenn die Beschriftungen gar nicht passen,** bestimmt die App die Spalten aus
dem Zellinhalt: Eine Spalte mit CAS-Nummern wird als CAS-Nummer gelesen, eine
mit `H225`-Werten als H-Sätze, eine mit `GHS02` als Piktogramme, und die
überzeugendste Textspalte gilt als Stoffname. Eine Tabelle ganz ohne Kopfzeile
wird ebenfalls gelesen. Was die App wie gelesen hat, steht in der Vorschau
unter **Erkannte Spalten** — bitte dort nachsehen, wenn die Datei fremd
aussieht.

Wer keine eigene Tabelle hat, lädt unter **Import → Vorlage herunterladen** eine
leere `.xlsx` mit allen Spalten herunter. Das zweite Blatt erklärt jede Spalte.
Der **Excel-Export** lässt sich ebenfalls wieder importieren.

**Der Standort** kommt entweder aus zwei Spalten („Bereich" und „Unterbereich")
oder aus einer Spalte „Standort"/„Arbeitsbereich" in der Form
`Labor › Schrank 2`. Fehlt die Angabe in einer Zeile, gilt der Standort, den Sie
beim Hochladen ausgewählt haben.

**Nennt eine Zeile einen Standort, den es in der App nicht gibt** (oder einen
Bereich, für den Sie keine Berechtigung haben), ist das eine Warnung: Die Zeile
wird in den beim Hochladen gewählten Ziel-Standort übernommen, und die
Standort-Spalte der Vorschau zeigt beides — den Ziel-Standort und den Namen aus
der Datei, der nicht gefunden wurde. Die Zeile bleibt also importierbar, ohne
dass die falsche Angabe unbemerkt verschwindet. **Ohne Ziel-Standort** ist ein
unbekannter Standort dagegen ein Fehler; die App rät keinen Standort.

Ein Unterbereichsname, der in **zwei Bereichen** vorkommt, wird ebenfalls nicht
geraten, sondern nach derselben Regel in den Ziel-Standort gelegt — in dem Fall
bitte den vollständigen Pfad angeben, dann greift die Zeile richtig.

**Was in der Vorschau steht.** Jede Zeile bekommt einen Status:

* **bereit** — wird beim Bestätigen angelegt.
* **Warnung** — wird angelegt, aber etwas fehlt oder ist ungewöhnlich (keine
  CAS-Nummer, Menge ohne Einheit, unbekannter H-Satz, Standort nicht gefunden,
  ein Piktogramm, das es nicht gibt, eine unlesbare Menge). Bitte lesen.
* **Fehler** — wird **nicht** angelegt. Das trifft nur, wenn der Name fehlt oder
  ein genannter Standort ohne Ziel-Standort nicht aufgelöst werden kann; alles
  andere wird übernommen und gemeldet.
* **bereit / vorhanden** — der Stoff steht schon im Verzeichnis (gleicher Name
  oder gleiche CAS-Nummer **am selben Standort**). Was damit geschieht,
  entscheiden Sie über den Schalter *Überspringen* oder *Aktualisieren – nur
  leere Felder füllen*. Ein zweiter Standort gilt nicht als Duplikat.
* **zusammengefasst** — dieselbe Stoffangabe am selben Ort (gleiche CAS-Nummer
  oder gleicher Name, gleicher Standort, gleicher Lagerort) steht mehrfach in
  der Datei, etwa ein Gebinde je Zeile. Daraus wird **ein** Verzeichniseintrag;
  die Mengen werden addiert, sofern die Einheit gleich ist. Die erste Zeile
  zeigt, wie viele Gebinde zusammengefasst wurden.
* **aufgebraucht** — die Zeile ist laut Datei (Spalte „Aufgebraucht" mit „ja")
  verbraucht und wird nicht angelegt. Sie bleibt zur Kontrolle sichtbar.

An- und abwählen lassen sich alle Zeilen, die keinen Fehler haben. Fehlerhafte,
zusammengefasste und aufgebrauchte Zeilen sind gesperrt, damit sie nicht aus
Versehen halb übernommen werden.

**Was der Import nie tut:** vorhandene Werte überschreiben. Auch beim
Aktualisieren werden nur Felder gefüllt, die leer sind. Wenn ein Stoff mit seiner
Sicherheitsdatenblatt-Einstufung im Verzeichnis steht und die Tabelle etwas
anderes sagt, bleibt das Verzeichnis stehen.

**CMR-Stoffe** aus dem Import warten wie beim Anlegen auf Freigabe. Das gilt
auch, wenn die Datei CMR in einer eigenen Spalte führt, ohne H-Sätze zu nennen.
Ergänzt der Import bei einem vorhandenen Stoff H-Sätze, die ihn zum CMR-Stoff
machen, oder kennzeichnet er ihn als CMR-Stoff, fällt er auf „wartet" zurück.

Die Rolle `Lesen` darf weder importieren noch die Vorlage laden. Jeder Import
erscheint in der Systemhistorie (`IMPORT`) mit Dateiname und der Zahl der
angelegten, aktualisierten, übersprungenen und abgelehnten Zeilen.

## 11. Freigabe-Workflow

Stoffe mit **CMR-Einstufung** (z. B. H350 „Kann Krebs erzeugen") werden beim
Anlegen nicht sofort sichtbar. Sie warten auf eine Freigabe:

1. Wer den Stoff anlegt und **keine Freigaberechte** hat (Rolle Benutzer), sieht
   ihn danach **nicht** in der Liste — das ist gewollt, aber leicht zu
   übersehen. Merken Sie sich den Namen. Moderatoren und Administratoren sehen
   den wartenden Stoff dagegen in ihrem Bereich bzw. überall und erkennen ihn am
   Abzeichen **Wartet auf Freigabe**.
2. Moderatorinnen, Moderatoren und Administratoren sehen die offenen Fälle am
   **Konto-Menü** oben rechts (roter Zähler) und in ihrem **Profil**.
3. Dort wird **freigegeben** oder **abgelehnt**. Auf der Detailseite eines
   wartenden Stoffes ist das Abzeichen selbst der Freigabeknopf.

**Ablehnen entfernt den Datensatz endgültig** — anders als beim Löschen gibt es
dafür kein Zurück. Der Vorgang steht in der Systemhistorie.

Der Grund: Für CMR-Stoffe ist die Substitutionsprüfung nach §7 GefStoffV
besonders wichtig. Sie soll nicht am Verfahren vorbeigehen.

Auch eine **Kopie** eines CMR-Stoffs wartet wieder auf Freigabe — das Kopieren
umgeht den Workflow nicht.

## 12. Benutzer, Rollen und Rechte

### 12.1 Die vier Rollen

**👤 Benutzer** — die Standardrolle.

* Sieht nur Gefahrstoffe, die er selbst angelegt hat, und die aus den ihm
  zugewiesenen Bereichen.
* Darf eigene Datensätze anlegen, ändern, kopieren, verschieben, archivieren,
  importieren und exportieren.

**🛡️ Moderator** — Bereichs- oder Abteilungsleitung.

* Sieht die eigenen Gefahrstoffe und alles in den Bereichen, die ihm als
  Besitzer oder als zugewiesen zugeordnet sind.
* Darf dort Gefahrstoffe verwalten und **Freigaben erteilen oder ablehnen**.
* Standorte (Bereiche und Unterbereiche) darf er nur in Bereichen anlegen und
  löschen, deren **Besitzer** er ist. In einem ihm nur zugewiesenen Bereich
  sieht er die Standorte ein, verwaltet dort aber nur die Gefahrstoffe.
  Administratoren dürfen überall.
* Darf Benutzer der Rollen „Benutzer" und „Lesen" anlegen und diese Konten
  verwalten — er sieht in der Benutzerverwaltung aber nur die **von ihm selbst
  angelegten** Konten (Abschnitt 13).
* Kann keine Administratoren verwalten — auch nicht, wenn er sie angelegt hat.

**👑 Administrator** — uneingeschränkt.

* Sieht alle Gefahrstoffe im gesamten System.
* Verwaltet Benutzer, Rollen und Bereichszuweisungen, legt Standorte an und
  löscht sie.
* Hat als einzige Rolle Zugriff auf **Systemhistorie** und **In-App-Update**.

**👁️ Lesen** — schreibgeschützt, etwa für Prüfer oder Aushilfen.

* Sieht ausschließlich die zugewiesenen Bereiche.
* **Darf nicht:** anlegen, ändern, löschen, archivieren, importieren, Inventur
  durchführen, exportieren, Dokumente herunterladen, Betriebsanweisungen
  bearbeiten, Standorte oder Benutzer verwalten. Die Navigation blendet das aus,
  und der Server prüft jede Route zusätzlich.
* Bei LDAP-Anbindung ist `lesen` die Vorbelegung für neue Konten (Abschnitt 15).

### 12.2 Schutz vor dem Aussperren

* Der **letzte verbleibende Administrator** kann nicht degradiert oder gelöscht
  werden. Die Anwendung verhindert das unabhängig vom Benutzernamen.
* Ein **Administrator** kann nur von einem Administrator geändert werden.
* Man kann **sich selbst nicht löschen**.
* Das Konto mit dem Benutzernamen `admin` kann nicht gelöscht und seine Rolle
  nicht geändert werden.
* **Moderatoren** können Moderatoren nicht löschen; das kann nur ein
  Administrator.

## 13. Benutzerverwaltung

Administratoren sehen und verwalten **alle** Konten. Moderatoren sehen nur die
Konten, die **sie selbst angelegt** haben.

* **Anlegen:** Benutzername, Passwort, Rolle, Bereichszuweisung. Das Passwort
  muss mindestens zwölf Zeichen haben. Administratoren vergeben alle Rollen und
  wählen die Bereiche aus; Moderatoren legen nur „Benutzer" und „Lesen" an —
  diese Konten erhalten automatisch **alle Bereiche, auf die der Moderator
  selbst Zugriff hat**.
* **Rolle ändern:** Administratoren ändern sie direkt in der Liste.
  Moderatoren können bei selbst angelegten Konten im Bearbeiten-Formular
  zwischen „Benutzer" und „Lesen" wechseln.
* **Bereiche zuweisen:** Das geht nur als Administrator und bestimmt, was die
  Person sieht. Moderatoren können die Bereiche ihrer Konten nicht ändern.
* **Passwort zurücksetzen:** Administratoren bei jedem Konto, Moderatoren bei
  den von ihnen angelegten Konten.
* **Löschen:** entfernt das Konto. Administratoren können jedes Konto löschen
  (außer den Schutzfällen aus Abschnitt 12.2); Moderatoren in der Oberfläche nur
  selbst angelegte Konten der Rolle „Benutzer".

> **Wird ein Konto gelöscht,** bleiben seine bisherigen Einträge in der
> Systemhistorie erhalten, verlieren aber den Namen — sie erscheinen als
> „Benutzer #12 (gelöscht)". Die Nummer bleibt bewusst stehen, damit erkennbar
> bleibt, dass mehrere Einträge zu derselben Person gehören. Nur der Eintrag
> über die Löschung selbst nennt den Namen, sonst wäre nicht nachvollziehbar,
> wer gelöscht wurde.

## 14. Systemhistorie (Audit-Log)

Nur für Administratoren, unter **Historie**. Sie zeigt die letzten 100 Vorgänge:
wer wann was getan hat. Beim Rollenwechsel stehen die alte und die neue Rolle
darin, beim Verschieben alter und neuer Standort, beim Löschen eines Standorts
die Zahl der betroffenen Unterbereiche und Gefahrstoffe.

Erfasst werden Gefahrstoffe (anlegen, ändern, verschieben, kopieren, löschen,
wiederherstellen, freigeben, ablehnen, Inventur), Betriebsanweisungen, Benutzer
(anlegen, ändern, Rolle, Bereiche, löschen), Standorte (anlegen, löschen), die
Passwortänderung im eigenen Profil und durch die Benutzerverwaltung, jede
Anmeldung (lokal und LDAP) sowie die Wartungsaktionen.

**Wiederherstellen:** Neben dem Eintrag eines gelöschten Gefahrstoffs steht ein
Knopf **Wiederherstellen**. Löschen entfernt den Datensatz nicht, es setzt nur
ein Kennzeichen — der Stoff ist also noch vorhanden und wird damit wieder
sichtbar, an seinem bisherigen Standort (sofern dieser noch existiert). Der
Vorgang erscheint als eigener Eintrag „Wiederhergestellt"; die ursprüngliche
Löschung bleibt in der Liste stehen. Nur Administratoren sehen den Knopf, und er
steht nur dort, wo es wirklich etwas zu holen gibt.

**Bewusst nicht enthalten:** Passwörter (nur „Passwort neu gesetzt") und der
Inhalt einer Unterschrift (nur „Unterschrift gesetzt" bzw. „entfernt"). Beides
sind personenbezogene Daten, die in eine breit einsehbare Historie nicht
gehören.

## 15. Für Administratoren

### 15.1 System und Updates

Unter **Profil → System & Updates** (oder direkt `/admin/system`) sehen Sie die
Herkunft des Programms (Repository-Adresse), den aktuellen und den entfernten
Stand sowie den Branch. Von dort lässt sich ein Update auslösen; als Kanal
stehen **Stable (main)** und **Beta (beta)** zur Wahl. Die Repository-Adresse
ist auf den in `UPDATE_REPO_URL` hinterlegten Wert festgelegt.

Die Datenbank wird vor einem Update automatisch gesichert, in den Unterordner
`backups` des Datenverzeichnisses.

Vor einem Update: Prüfen Sie, ob gerade jemand arbeitet — die Anwendung startet
dabei neu.

### 15.2 LDAP-Anbindung

Die Anmeldung gegen ein Unternehmensverzeichnis (Active Directory, OpenLDAP) wird
über Umgebungsvariablen eingerichtet (siehe `.env.example`). Wesentliche Werte:

* `LDAP_ENABLED`, `LDAP_HOST`, `LDAP_PORT`, `LDAP_USE_SSL`
* `LDAP_START_TLS` — StartTLS für LDAP auf Port 389, **Vorbelegung `true`**
* `LDAP_BASE_DN`, `LDAP_USER_SEARCH_FILTER`
* `LDAP_DEFAULT_ROLE` — die Rolle für neu angelegte Konten, **Vorbelegung
  `lesen`**

Für den Transport gilt: Port 636 mit `LDAP_USE_SSL=true` (LDAPs) oder Port 389
mit `LDAP_START_TLS=true`. Sind beide abgeschaltet, verweigert die Anwendung
den LDAP-Login, damit Benutzername und Passwort nicht im Klartext übertragen
werden; beim Start erscheint dazu eine Warnung im Log. Die Zertifikatsprüfung
ist in beiden Fällen aktiv (`LDAP_REQUIRE_CERT=true`).

Neue Verzeichnisbenutzer werden beim ersten Login automatisch angelegt. Wenn
LDAP aktiv ist, aber die Anmeldung dort scheitert, prüft die Anwendung
anschließend ein lokales Passwort — das gilt nur für Konten, die **lokal**
angelegt wurden. Ein aus dem Verzeichnisdienst übernommenes Konto lässt sich
nicht mit einem lokalen Passwort anmelden. Wird ein vorhandenes lokales Konto
vom Verzeichnisdienst übernommen, erhält es die `LDAP_DEFAULT_ROLE`; eine lokal
vergebene höhere Rolle wird dabei bewusst nicht übernommen. Das Passwort wird
für solche Konten im Verzeichnisdienst geändert, nicht im Profil der Anwendung.

### 15.3 Datensicherung

Die Daten liegen in einer SQLite-Datei im Datenverzeichnis (`data/gefahrstoffe.db`)
sowie in den hochgeladenen Dokumenten (`data/uploads/`). Sichern Sie beide
zusammen — die Datenbank verweist auf die Dateien.

## 16. Datenschutz und Sicherheit

* **Keine externen Ressourcen beim Seitenaufruf.** Schriften und Symbole liegen
  in der Anwendung. Beim Aufruf einer Seite geht nichts an Dritte. Verbindungen
  nach außen entstehen nur durch Ihr eigenes Zutun: das **Autofill**
  (Abschnitt 4.3, PubChem und Wikidata), der GESTIS-Link auf der Stoffseite
  (öffnet eine externe Seite) und das **Update** im Administrationsbereich
  (lädt vom eingestellten Repository). Das SDB-Auslesen arbeitet vollständig
  lokal.
* **Kein Abfluss von Bestandsdaten.** Namen und Mengen bleiben im Haus.
* **Zugriff nach Bereichen.** Wer welchen Bereich sieht, steuert die
  Bereichszuweisung.
* **Unterweisung und Unterschrift.** Die Betriebsanweisung kann von Beschäftigten
  unterschrieben werden, die kein Benutzerkonto haben. Welche Rechtsgrundlage
  dafür trägt und wie lange solche Nachweise aufbewahrt werden, ist mit dem
  Datenschutzbeauftragten zu klären — die offenen Punkte stehen in
  `DATENSCHUTZ_UND_TOM.md`, Abschnitt 2.3.
* **Dokumente sind nicht wasserdicht geschützt.** Wer eine Betriebsanweisung am
  Bildschirm sehen darf, kann sie drucken oder abfotografieren. Der Schutz stützt
  sich auf die Bereichszuweisung, nicht auf eine technische Sperre.

## 17. Häufige Fragen und Fehlersuche

**Ich habe einen Stoff angelegt, sehe ihn aber nicht.**

Drei mögliche Ursachen, in dieser Reihenfolge prüfen:

1. **CMR-Stoff?** Enthält der Stoff einen CMR-Satz (z. B. H350), wartet er auf
   Freigabe (Abschnitt 11).
2. **Kein Standort zugewiesen?** Ohne Standort sehen ihn nur Sie und die
   Administratoren.
3. **Falscher Bereich?** Er liegt in einem Bereich, dem Sie nicht zugewiesen
   sind.

**Der Ausdruck der Betriebsanweisung ist schwarzweiß.**

Hintergrundgrafiken im Druckdialog anhaken (Abschnitt 6.6).

**Die Betriebsanweisung passt nicht auf eine Seite.**

Bei typischem Inhalt passt sie. Sehr viele H- und P-Sätze können eine zweite
Seite ergeben. Reduzieren Sie die P-Sätze auf die für den Arbeitsplatz
relevanten, statt die Schrift zu verkleinern.

**Ein Stoff ist verschwunden, den ich gelöscht habe.**

Gelöschte Gefahrstoffe sind archiviert. Ein Administrator holt ihn in der
**Systemhistorie** über **Wiederherstellen** zurück (Abschnitte 4.5 und 14).
Als Benutzer oder Moderator wenden Sie sich an einen Administrator.

**Ein Kollege sieht einen Stoff nicht, ich schon.**

Bereichszuweisung prüfen (Abschnitt 12).

**Warum steht ein Stoff bei „Substitutionsprüfung" nicht in der Liste?**

Weil „noch nie geprüft" als Zahl geführt wird, nicht als Zeile
(Abschnitt 8.2). Die Zahl steht unter der Kachel.

**Warum warnt die Mengenschwellen-Seite, obwohl jeder einzelne Stoff klein ist?**

Weil nicht der Stoff zählt, sondern die Summe im Lagerabschnitt (Abschnitt 9.1).
Zwei Stoffe unter der Grenze können zusammen darüber liegen. Die Zeile nennt
die betroffenen Stoffe.

**Warum zählt mein Stoff bei den Mengenschwellen nicht mit?**

Weil seine Einheit „Stück" ist oder keine Menge erfasst wurde — beides lässt
sich keiner Masse zuordnen (Abschnitt 9.3). Die Zahl der betroffenen Stoffe
steht im Kopfbereich der Seite.

**Kann ich mein Passwort selbst zurücksetzen?**

Nein. Ändern ja (Abschnitt 2.3), zurücksetzen muss ein Administrator — oder der
Moderator, der Ihr Konto angelegt hat (Abschnitt 13).

**Ich komme nach mehreren Fehlversuchen nicht mehr hinein.**

Nach fünf Fehlversuchen ist die Anmeldung für diesen Benutzernamen und dieses
Gerät 15 Minuten gesperrt (Abschnitt 2.1). Warten Sie die Sperre ab oder lassen
Sie die Anwendung neu starten.

**Warum ist die Schrift im Menü kleiner als sonst?**

Die Leiste hat eine feste Höchstbreite; unter 1200 Pixel klappt sie zum
Menüknopf zusammen. Selbstverwaltung und seltenere Ziele liegen unter
**Verwalten** und **Konto**.

## 18. Glossar

| Begriff | Bedeutung |
|---|---|
| **BA** | Betriebsanweisung — die arbeitsplatzbezogene Anweisung nach §14 GefStoffV |
| **CAS-Nummer** | Eindeutige Kennnummer eines chemischen Stoffes |
| **CMR-Stoff** | Krebserzeugend, erbgutverändernd oder fortpflanzungsgefährdend (H340, H350, H360 …) |
| **EG-Nummer** | Stoffnummer des europäischen Verzeichnisses (EINECS/ELINCS) |
| **GB** | Gefährdungsbeurteilung nach §6 GefStoffV |
| **GefStoffV** | Gefahrstoffverordnung |
| **GHS / CLP** | Weltweit harmonisiertes Einstufungs- und Kennzeichnungssystem |
| **H-Satz** | Gefahrenhinweis („Hazard statement"), z. B. H225 |
| **Kleinmenge** | Menge je Lagerabschnitt, bis zu der ein Gefahrstoff noch außerhalb eines Lagers stehen darf (TRGS 510, Tabelle 1) |
| **Lagerabschnitt** | Räumlich abgegrenzter Lagerbereich; in dieser App der Unterbereich des Standorts (Schrank, Regal, Fach) |
| **LGK** | Lagerklasse nach TRGS 510 — bestimmt, was zusammen gelagert werden darf |
| **P-Satz** | Sicherheitshinweis („Precautionary statement"), z. B. P210 |
| **SDB** | Sicherheitsdatenblatt — kommt vom Lieferanten, muss aktuell sein |
| **Signalwort** | „Gefahr" (schwerer) oder „Achtung" |
| **Substitution** | Ersatz eines Gefahrstoffs durch ein ungefährlicheres Mittel (§7 GefStoffV) |
| **TRGS** | Technische Regeln für Gefahrstoffe (510: Lagerung; 600: Substitution) |
| **Unterweisung** | Die jährliche mündliche Einweisung auf Grundlage der Betriebsanweisung (§14 GefStoffV) |

---

## 19. Version und Änderungen

Diese Anwendung wird laufend weiterentwickelt. Die vollständige Änderungsliste
steht in `CHANGELOG.md`; die Datenschutz-Dokumentation in
`DATENSCHUTZ_UND_TOM.md`.

**Die wichtigsten Schritte bis Version 3.54:**

* **v3.54** — *Neu:* Lagerabschnitt-Auswahl auf der Mengenschwellen-Seite (wie bei der Zusammenlagerung)
* **v3.53** — *Neu:* Erklärungen zu den drei Stufen und Maßnahmenkarten zu den Mengenschwellen (allgemein und je Stoffgruppe)
* **v3.52** — *Aussehen:* Mengenschwellen und Zusammenlagerung als eigener TRGS-510-Bereich (Band, Kicker, Register, Statuszeile, Legende); Hinweis in der Standortansicht
* **v3.51** — *Neu:* Zusammenlagerung nach TRGS 510: vollständige Tabelle 12 mit Erläuterungen, Prüfung je Lagerabschnitt und Lagerklassen-Validierung
* **v3.50** — *Neu:* Knopf „Inventur" in der Standortansicht, mit Rückweg in die Übersicht nach dem Speichern
* **v3.49** — Gelöschte Gefahrstoffe lassen sich aus der Systemhistorie wiederherstellen; Sicherheitsprüfung der Skripte ohne offenen Befund
* **v3.48** — *Neu:* Knopf „Wiederherstellen" in der Systemhistorie (nur Administratoren)
* **v3.47** — *Neu:* Gedrucktes Gesamtverzeichnis mit Inhaltsverzeichnis und einer Seite je Standort
* **v3.46** — *Neu:* Stoffsuche über alle Standorte (Name, CAS, EG, H-Sätze), mit Standortspalte und berechtigungsgefiltert
* **v3.45** — *Neu:* Die Übersicht zeigt einen Standort statt des ganzen Verzeichnisses; Standortauswahl als Einstieg, alte Adressen und QR-Codes bleiben gültig
* **v3.27** — Mengenschwellen-Prüfung im Formular: Warnung nach dem Speichern und Live-Vorschau beim Ausfüllen
* **v3.26** — *Neu:* Mengenschwellen-Prüfung nach TRGS 510 je Lagerabschnitt (eigene Seite mit Zähler)
* **v3.25** — *Aussehen:* eigenständiger Entwurf „Amt & Akte" (neue Schriften, Papierweiß/Tinte, flache Formen)
* **v3.24** — Nicht freigegebene CMR-Stoffe sind für den Administrator sichtbar; das Freigabe-Abzeichen ist zugleich der Freigabeknopf
* **v3.23** — *Aussehen:* umschaltbarer Dunkelmodus, Zebra-Tabellen, sichtbarer Feinschliff (Ausdrucke bleiben hell)
* **v3.22** — Startseite entzerrt: eine Kennzahl, Filter- und Ansichtsleiste getrennt, eine Hauptaktion, Spaltenauswahl
* **v3.21** — Barrierefreiheit (Tastatur, Vorleseprogramme) und eine einheitliche Gestaltungssprache (Inline-Stile 445 → 12, eigene Farbwerte 49 → 0)
* **v3.20** — *Betrieb, nicht Bedienung:* Anwendungsserver auf Waitress umgestellt, interaktiver Debugger standardmäßig aus
* **v3.19** — Substitutionsprüfung als Frist (Feld „Zuletzt geprüft am")
* **v3.18** — Fristenseite als Arbeitsliste; Kennzahlen und Listen aus einer Regel
* **v3.17** — Audit-Einträge gelöschter Benutzer bleiben zuordenbar
* **v3.16** — Passwortänderung, lokaler Login und Wartungsaktionen protokolliert
* **v3.15** — Anlegen von Standorten protokolliert
* **v3.14** — Zielprüfung beim Anlegen und Bearbeiten vervollständigt
* **v3.13** — Kopieren verliert keine Daten mehr; Freigabe wird nicht mehr umgangen
* **v3.12** — Verschieben, Kopieren und Standort-Löschungen protokolliert
* **v3.11** — Benutzerverwaltung in der Systemhistorie
* **v3.10** — Rechteprüfung korrigiert; Administrator-Schutz an die Rolle gebunden
* **v3.9** — keine externen Ressourcen mehr; responsive auf allen Breiten

---

*Ende des Handbuchs.*
