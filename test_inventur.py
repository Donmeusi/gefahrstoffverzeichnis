"""Tests für die Schnell-Inventur als Teil der Gefahrstoff-Übersicht.

Neu ist der Rückweg: Wer die Inventur aus der Standortansicht öffnet
(`?zurueck=standort`), kommt nach dem Speichern und über „Zurück" wieder
dorthin. Der bisherige Weg über die Standortverwaltung bleibt der Standard.
Beide Ziele werden serverseitig gebaut; ein Ziel aus dem Request darf keine
offene Weiterleitung ergeben.

Mit ausführen:
    ~/.venvs/gsv/bin/python -m unittest test_inventur -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

# Muss vor dem Import von main stehen (siehe testkonfiguration.py).
import testkonfiguration  # noqa: F401,E402

from main import app, db, User, Bereich, Unterbereich, Gefahrstoff  # noqa: E402


class TestInventurRueckweg(unittest.TestCase):

    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()

        with app.app_context():
            db.create_all()
            admin = User(username='admin', role='admin')
            admin.set_password('pass123')
            db.session.add(admin)
            db.session.commit()

            bereich = Bereich(name='Labor', owner_id=admin.id)
            db.session.add(bereich)
            db.session.commit()

            unterbereich = Unterbereich(name='Schrank', bereich_id=bereich.id)
            db.session.add(unterbereich)
            db.session.commit()

            stoff = Gefahrstoff(name='Ethanol', unterbereich_id=unterbereich.id,
                                user_id=admin.id, is_approved=True)
            db.session.add(stoff)
            db.session.commit()

            self.unterbereich_id = unterbereich.id
            self.stoff_id = stoff.id

        self.client.post('/login', data={'username': 'admin',
                                         'password': 'pass123'},
                         follow_redirects=True)

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def _get(self, query=''):
        return self.client.get(
            f'/location/{self.unterbereich_id}/inventur{query}'
        ).get_data(as_text=True)

    def _post(self, query=''):
        return self.client.post(
            f'/location/{self.unterbereich_id}/inventur{query}',
            data={f'checked_{self.stoff_id}': '1'})

    def test_get_aus_der_uebersicht_zeigt_zurueck_dorthin(self):
        html = self._get('?zurueck=standort')
        self.assertIn(
            f'<a href="/standort/{self.unterbereich_id}" class="btn btn-outline">',
            html)
        self.assertIn(
            f'action="/location/{self.unterbereich_id}/inventur?zurueck=standort"',
            html)

    def test_post_aus_der_uebersicht_leitet_in_den_standort(self):
        antwort = self._post('?zurueck=standort')
        self.assertEqual(antwort.status_code, 302)
        self.assertTrue(antwort.headers['Location'].endswith(
            f'/standort/{self.unterbereich_id}'))

    def test_ohne_angabe_bleibt_der_weg_ueber_die_verwaltung(self):
        html = self._get()
        self.assertIn('<a href="/locations" class="btn btn-outline">', html)
        self.assertIn(
            f'action="/location/{self.unterbereich_id}/inventur?zurueck=locations"',
            html)

        antwort = self._post()
        self.assertEqual(antwort.status_code, 302)
        self.assertTrue(antwort.headers['Location'].endswith('/locations'))

    def test_unbekanntes_ziel_faellt_auf_die_verwaltung_zurueck(self):
        """Kein Ziel aus dem Request: eine fremde Adresse wird ignoriert."""
        html = self._get('?zurueck=https://example.org')
        self.assertIn('<a href="/locations" class="btn btn-outline">', html)
        self.assertNotIn('example.org', html)


if __name__ == '__main__':
    unittest.main()
