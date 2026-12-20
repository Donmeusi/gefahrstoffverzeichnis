"""Tests für die Zusammenlagerung nach TRGS 510, Tabelle 12.

Geprüft werden die vollständige Matrix (Vollständigkeit, Symmetrie und
bekannte Zellen), die Auswertung eines Lagerabschnitts, die neue Seite und
die Lagerklassen-Validierung beim Anlegen und Bearbeiten.

Mit ausführen:
    ~/.venvs/gsv/bin/python -m unittest test_zusammenlagerung -v
"""
import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

# Muss vor dem Import von main stehen (siehe testkonfiguration.py).
import testkonfiguration  # noqa: F401,E402

import trgs510  # noqa: E402
from main import app, db, User, Bereich, Unterbereich, Gefahrstoff  # noqa: E402


class TestMatrix(unittest.TestCase):

    def test_vollstaendig_symmetrisch_und_bekannte_werte(self):
        self.assertEqual(len(trgs510.LAGERKLASSEN), 24)
        erlaubt = {'+', '-'} | {str(i) for i in range(1, 9)}
        for a in trgs510.LAGERKLASSEN:
            for b in trgs510.LAGERKLASSEN:
                wert = trgs510.MATRIX_DICT[a][b]
                self.assertIn(wert, erlaubt, f'{a}/{b}: {wert!r}')
                self.assertEqual(wert, trgs510.MATRIX_DICT[b][a],
                                 f'Matrix nicht symmetrisch bei {a}/{b}')

    def test_bekannte_zellen_der_amtlichen_tabelle(self):
        # Stichproben aus Tabelle 12, u. a. die Fälle, die die frühere
        # vereinfachte Matrix falsch als Verbot gemeldet hat.
        faelle = {
            ('3', '5.1A'): '-',
            ('3', '5.1B'): '4',
            ('8A', '4.2'): '6',
            ('8B', '4.2'): '6',
            ('4.1B', '6.1A'): '8',
            ('2A', '2A'): '3',
            ('1', '1'): '1',
            ('5.1C', '5.1C'): '1',
            ('7', '7'): '1',
            ('10', '3'): '+',
            ('11', '5.1C'): '1',
            ('12', '4.2'): '+',
        }
        for (a, b), wert in faelle.items():
            self.assertEqual(trgs510.pruefe_zusammenlagerung(a, b)['wert'],
                             wert, f'{a}/{b}')

    def test_unvollstaendige_lagerklasse_ist_nicht_erlaubt(self):
        for wert in ('8', '4.1', '6.1', '2', '10-13', 'K.a.'):
            self.assertIsNone(trgs510.normalisiere_lgk(wert), wert)
            ergebnis = trgs510.pruefe_zusammenlagerung(wert, '3')
            self.assertEqual(ergebnis['status'], 'unbekannt', wert)
            self.assertFalse(trgs510.check_zusammenlagerung(wert, '3')[0],
                             f'{wert} darf nicht als erlaubt gelten')

    def test_lagerklasse_wird_normalisiert(self):
        self.assertEqual(trgs510.normalisiere_lgk(' 8a '), '8A')
        self.assertEqual(trgs510.normalisiere_lgk('4.1b'), '4.1B')
        self.assertEqual(trgs510.normalisiere_lgk('13'), '13')
        self.assertIsNone(trgs510.normalisiere_lgk(None))
        self.assertIsNone(trgs510.normalisiere_lgk('   '))

    def test_auflagen_tragen_ihren_erlaeuterungstext(self):
        ergebnis = trgs510.pruefe_zusammenlagerung('3', '5.1B')
        self.assertEqual(ergebnis['status'], 'auflagen')
        self.assertEqual(ergebnis['erlaeuterung'], '4')
        self.assertIn('Tabelle 13', ergebnis['text'])

    def test_lagerabschnitt_gruppiert_und_meldet_unklare(self):
        stoffe = [
            SimpleNamespace(name='Aceton', lagerklasse='3', is_deleted=False),
            SimpleNamespace(name='Nitrat', lagerklasse='5.1A', is_deleted=False),
            SimpleNamespace(name='Spray', lagerklasse='2B', is_deleted=False),
            SimpleNamespace(name='Unklar', lagerklasse='8', is_deleted=False),
            SimpleNamespace(name='Ohne', lagerklasse=None, is_deleted=False),
        ]
        ergebnis = trgs510.pruefe_lagerabschnitt(stoffe)

        # 3/5.1A und 2B/5.1A sind Separatlagerungen, 3/2B ist erlaubt.
        self.assertEqual(ergebnis['zaehler']['separat'], 2)
        self.assertEqual(ergebnis['zaehler']['zulaessig'], 1)
        self.assertEqual(ergebnis['ohne_lagerklasse'], ['Ohne'])
        self.assertEqual([u['name'] for u in ergebnis['unklare_lagerklasse']],
                         ['Unklar'])
        self.assertEqual(ergebnis['nicht_pruefbar'], 2)
        # Jede Kombination erscheint genau einmal.
        paare = [(e['klasse_a'], e['klasse_b']) for e in ergebnis['befunde']]
        self.assertEqual(len(paare), len(set(paare)))

    def test_zwei_stoffe_derselben_klasse_nutzen_die_diagonale(self):
        stoffe = [
            SimpleNamespace(name='Gas 1', lagerklasse='2A', is_deleted=False),
            SimpleNamespace(name='Gas 2', lagerklasse='2A', is_deleted=False),
        ]
        ergebnis = trgs510.pruefe_lagerabschnitt(stoffe)
        self.assertEqual(len(ergebnis['befunde']), 1)
        befund = ergebnis['befunde'][0]
        self.assertEqual(befund['status'], 'auflagen')
        self.assertEqual(befund['erlaeuterung'], '3')
        self.assertEqual(sorted(befund['stoffnamen']), ['Gas 1', 'Gas 2'])


class TestSeiteUndValidierung(unittest.TestCase):

    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()

        with app.app_context():
            db.create_all()
            admin = User(username='admin', role='admin')
            admin.set_password('pass123')
            leser = User(username='leser', role='lesen')
            leser.set_password('pass123')
            db.session.add_all([admin, leser])
            db.session.commit()

            eigen = Bereich(name='Eigen', owner_id=admin.id)
            fremd = Bereich(name='Fremd', owner_id=admin.id)
            db.session.add_all([eigen, fremd])
            db.session.commit()

            raum = Unterbereich(name='Raum A', bereich_id=eigen.id)
            schrank = Unterbereich(name='Schrank 1', bereich_id=eigen.id,
                                   parent_id=raum.id)
            fremdraum = Unterbereich(name='Fremdraum', bereich_id=fremd.id)
            db.session.add_all([raum, schrank, fremdraum])
            db.session.commit()

            db.session.add_all([
                Gefahrstoff(name='Aceton', lagerklasse='3',
                            unterbereich_id=raum.id, user_id=admin.id,
                            is_approved=True, menge=10, mengeneinheit='L'),
                # Ueber der Kleinmenge fuer H226 (100 kg) - erzeugt einen
                # Mengenschwellen-Befund fuer die Statusdarstellung.
                Gefahrstoff(name='Loesungsmittel', lagerklasse='3',
                            h_saetze='H226', unterbereich_id=raum.id,
                            user_id=admin.id, is_approved=True,
                            menge=150, mengeneinheit='kg'),
                # Ueber der Zusatzschwelle fuer H225 (200 kg) - erzeugt die
                # schwerere Stufe fuer die Statuszeile.
                Gefahrstoff(name='Reinigungsalkohol', lagerklasse='3',
                            h_saetze='H225', unterbereich_id=raum.id,
                            user_id=admin.id, is_approved=True,
                            menge=250, mengeneinheit='kg'),
                Gefahrstoff(name='Nitrat', lagerklasse='5.1A',
                            unterbereich_id=raum.id, user_id=admin.id,
                            is_approved=True),
                Gefahrstoff(name='Bleichmittel', lagerklasse='5.1B',
                            unterbereich_id=raum.id, user_id=admin.id,
                            is_approved=True),
                Gefahrstoff(name='Unklar', lagerklasse='8',
                            unterbereich_id=raum.id, user_id=admin.id,
                            is_approved=True),
                Gefahrstoff(name='Ohne Klasse', lagerklasse=None,
                            unterbereich_id=raum.id, user_id=admin.id,
                            is_approved=True),
                Gefahrstoff(name='Fremdstoff', lagerklasse='3',
                            unterbereich_id=fremdraum.id, user_id=admin.id,
                            is_approved=True),
            ])
            leser.assigned_bereiche.append(eigen)
            db.session.commit()

            self.raum_id = raum.id
            self.schrank_id = schrank.id
            self.fremd_id = fremdraum.id
            self.aceton_id = (Gefahrstoff.query
                              .filter_by(name='Aceton').one().id)

        self.client.post('/login', data={'username': 'admin',
                                         'password': 'pass123'},
                         follow_redirects=True)

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def _seite(self, pfad):
        return self.client.get(pfad).get_data(as_text=True)

    def test_seite_braucht_anmeldung(self):
        self.client.get('/logout')
        antwort = self.client.get('/zusammenlagerung')
        self.assertEqual(antwort.status_code, 302)
        self.assertIn('/login', antwort.headers['Location'])

    def test_mengenschwellen_seite_verlinkt_die_zusammenlagerung(self):
        html = self._seite('/mengenschwellen')
        self.assertIn('/zusammenlagerung', html)
        self.assertIn('Zusammenlagerung', html)

    def test_abschnittsidentitaet_und_schweregrade(self):
        html = self._seite('/mengenschwellen')
        self.assertIn('section-band', html)
        self.assertIn('TRGS 510 · Lagerung', html)
        self.assertIn('section-tabs', html)
        self.assertIn('page-icon-accent', html)
        self.assertIn('section-status--danger', html)
        self.assertIn('mengen-row is-zusatz', html)
        self.assertIn('mengen-row is-kleinmenge', html)
        self.assertIn('severity-legend', html)
        self.assertIn('method-note', html)

    def test_mengenschwellen_filter_nach_lagerabschnitt(self):
        html = self._seite(f'/mengenschwellen?unterbereich_id={self.raum_id}')
        self.assertIn('Alle Lagerabschnitte', html)
        self.assertIn('Gefiltert auf', html)
        self.assertIn('Aceton', html)
        self.assertIn('mengen-row', html)
        # Der Wechsel zur Zusammenlagerung nimmt den Abschnitt mit.
        self.assertIn(f'/zusammenlagerung?unterbereich_id={self.raum_id}', html)

        leer = self._seite(f'/mengenschwellen?unterbereich_id={self.schrank_id}')
        self.assertIn('Gefiltert auf', leer)
        self.assertNotIn('class="mengen-row', leer)
        self.assertNotIn('Reinigungsalkohol', leer)
        self.assertIn('Kein Handlungsbedarf', leer)

    def test_mengenschwellen_filter_prueft_berechtigung(self):
        self.client.get('/logout')
        self.client.post('/login', data={'username': 'leser',
                                         'password': 'pass123'},
                         follow_redirects=True)
        antwort = self.client.get(
            f'/mengenschwellen?unterbereich_id={self.fremd_id}')
        self.assertEqual(antwort.status_code, 302)
        self.assertTrue(antwort.headers['Location'].endswith(
            '/mengenschwellen'))

        eigen = self._seite(
            f'/mengenschwellen?unterbereich_id={self.raum_id}')
        self.assertIn('Gefiltert auf', eigen)

    def test_mengenschwellen_erklaeren_stufen_und_massnahmen(self):
        html = self._seite('/mengenschwellen')
        self.assertIn('Was bedeuten die Stufen?', html)
        self.assertIn('Maßnahmen bei Überschreitung', html)
        self.assertIn('Allgemeine Maßnahmen im Lager', html)
        self.assertIn('Entzündbare Flüssigkeiten', html)
        self.assertIn('massnahme-card--entzfluessig', html)
        self.assertIn('TRGS 510 Abschnitt 5', html)
        # Aus der Arbeitsliste führt ein Link zu den Maßnahmen.
        self.assertIn('href="#massnahmen"', html)

    def test_uebersicht_zeigt_den_trgs_hinweis(self):
        html = self._seite(f'/standort/{self.raum_id}')
        self.assertIn('TRGS 510 prüfen', html)
        self.assertIn('/mengenschwellen', html)
        self.assertIn(f'/zusammenlagerung?unterbereich_id={self.raum_id}', html)

    def test_uebersicht_ohne_befunde_zeigt_keinen_hinweis(self):
        html = self._seite(f'/standort/{self.schrank_id}')
        self.assertNotIn('TRGS 510 prüfen', html)

    def test_matrix_und_erlaeuterungen_werden_gerendert(self):
        html = self._seite('/zusammenlagerung')
        self.assertIn('id="lgkMatrix"', html)
        self.assertIn('Tabelle 12', html)
        self.assertIn('id="erlaeuterung-4"', html)
        # Derselbe Abschnittskopf wie auf den Mengenschwellen.
        self.assertIn('section-band', html)
        self.assertIn('section-tabs', html)
        self.assertIn('TRGS 510 · Lagerung', html)
        # Alle 24 Klassen stehen als Spalten in der Matrix.
        for klasse in trgs510.LAGERKLASSEN:
            self.assertIn(f'>{klasse}</th>', html)

    def test_lagerabschnitt_zeigt_separat_und_auflagen(self):
        html = self._seite(f'/zusammenlagerung?unterbereich_id={self.raum_id}')
        self.assertIn('Aceton', html)
        self.assertIn('Nitrat', html)
        self.assertIn('Separatlagerung', html)
        # 3/5.1B ist Erläuterung 4, nicht "verboten".
        self.assertIn('Auflagen Nr. 4', html)
        # Unvollständige und fehlende Lagerklassen werden ausgewiesen.
        self.assertIn('Unvollständige Lagerklasse', html)
        self.assertIn('Ohne Lagerklasse', html)

    def test_leser_sieht_nur_eigene_standorte(self):
        self.client.get('/logout')
        self.client.post('/login', data={'username': 'leser',
                                         'password': 'pass123'},
                         follow_redirects=True)
        html = self._seite('/zusammenlagerung')
        self.assertIn('Raum A', html)
        self.assertNotIn('Fremdraum', html)

        antwort = self.client.get(
            f'/zusammenlagerung?unterbereich_id={self.fremd_id}')
        self.assertEqual(antwort.status_code, 302)
        self.assertTrue(antwort.headers['Location'].endswith(
            '/zusammenlagerung'))

    def test_add_lehnt_unvollstaendige_lagerklasse_ab(self):
        antwort = self.client.post('/add', data={
            'name': 'Teststoff', 'unterbereich_id': self.raum_id,
            'lagerklasse': '8',
        }, follow_redirects=True)
        self.assertIn('Ungültige Lagerklasse', antwort.get_data(as_text=True))
        with app.app_context():
            self.assertEqual(
                Gefahrstoff.query.filter_by(name='Teststoff').count(), 0)

    def test_add_speichert_die_normalisierte_lagerklasse(self):
        self.client.post('/add', data={
            'name': 'Teststoff', 'unterbereich_id': self.raum_id,
            'lagerklasse': '8a',
        }, follow_redirects=True)
        with app.app_context():
            stoff = Gefahrstoff.query.filter_by(name='Teststoff').one()
            self.assertEqual(stoff.lagerklasse, '8A')

    def test_edit_lehnt_unvollstaendige_lagerklasse_ab(self):
        antwort = self.client.post(f'/edit/{self.aceton_id}', data={
            'name': 'Aceton', 'unterbereich_id': self.raum_id,
            'lagerklasse': '8',
        }, follow_redirects=True)
        self.assertIn('Ungültige Lagerklasse', antwort.get_data(as_text=True))
        with app.app_context():
            self.assertEqual(
                db.session.get(Gefahrstoff, self.aceton_id).lagerklasse, '3')


if __name__ == '__main__':
    unittest.main()
