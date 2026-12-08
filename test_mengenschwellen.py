"""Tests für die Mengenschwellen-Prüfung nach TRGS 510.

Die Regel steht in mengenschwellen.py (Tabelle SCHWELLEN, Zuordnung über
H-Sätze, ersatzweise Lagerklasse). Diese Datei sichert ab, dass

* die Kleinmengen je Gruppe richtig erkannt und summiert werden,
* die Bezugsebene der Lagerabschnitt ist (Unterbereich) und nicht der Stoff,
* Mengen ohne Massenbezug (Stück, fehlende Menge) die Summe nicht verfälschen,
* und die Seite /mengenschwellen zeigt, was zu tun ist.

Mit ausführen:
    ~/.venvs/gsv/bin/python -W ignore::ResourceWarning test_mengenschwellen.py
"""
import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

# Muss vor dem Import von main stehen: der Datenbank-Engine wird beim Import
# erzeugt. Siehe testkonfiguration.py.
import testkonfiguration  # noqa: F401,E402

import mengenschwellen
from main import app, db, User, Bereich, Unterbereich, Gefahrstoff


def stoff(name, menge, einheit, h_saetze='', lagerklasse=None,
          unterbereich_id=1, is_deleted=False):
    """Attrappe mit genau den Feldern, die mengenschwellen liest."""
    return SimpleNamespace(name=name, menge=menge, mengeneinheit=einheit,
                           h_saetze=h_saetze, lagerklasse=lagerklasse,
                           unterbereich_id=unterbereich_id, is_deleted=is_deleted)


class TestHilfsfunktionen(unittest.TestCase):
    """Reine Funktionen, ohne Datenbank."""

    def test_h_codes_zerlegt_freitext(self):
        self.assertEqual(mengenschwellen.h_codes('H225, H319'),
                         {'H225', 'H319'})
        self.assertEqual(mengenschwellen.h_codes('H300+H310'), {'H300', 'H310'})
        self.assertEqual(mengenschwellen.h_codes(None), set())
        self.assertEqual(mengenschwellen.h_codes(''), set())

    def test_menge_in_kg_rechnet_masseinheiten(self):
        self.assertEqual(mengenschwellen.menge_in_kg(2, 'kg'), (2.0, None))
        self.assertEqual(mengenschwellen.menge_in_kg(500, 'g'), (0.5, None))

    def test_menge_in_kg_behandelt_liter_ohne_dichte_wie_kg(self):
        # Bewusst ohne Dichte: 1 L = 1 kg (siehe Modulkopf). Der Test hält das
        # fest, damit ein späterer Dichte-Einbau nicht unbemerkt die Zahlen
        # ändert.
        self.assertEqual(mengenschwellen.menge_in_kg(3, 'L'), (3.0, None))
        self.assertEqual(mengenschwellen.menge_in_kg(250, 'ml'), (0.25, None))

    def test_menge_in_kg_ohne_massenbezug(self):
        kg, hinweis = mengenschwellen.menge_in_kg(5, 'Stk')
        self.assertIsNone(kg)
        self.assertIn('Stk', hinweis)

    def test_menge_in_kg_ohne_menge(self):
        self.assertIsNone(mengenschwellen.menge_in_kg(None, 'kg')[0])
        self.assertIsNone(mengenschwellen.menge_in_kg('', 'kg')[0])


class TestPruefeUnterbereich(unittest.TestCase):
    """Die Prüfung eines Lagerabschnitts."""

    def test_kleinmenge_eingehalten_ergibt_keinen_befund(self):
        self.assertEqual(mengenschwellen.pruefe_unterbereich(
            [stoff('Ethanol', 5, 'L', 'H225', '3')]), [])

    def test_h226_ueber_kleinmenge(self):
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Xylol', 150, 'kg', 'H226', '3')])
        self.assertEqual(len(befunde), 1)
        self.assertEqual(befunde[0]['status'], 'ueberschritten')
        self.assertEqual(befunde[0]['kleinmenge_kg'], 100.0)
        self.assertEqual(befunde[0]['ueberschreitung_kg'], 50.0)

    def test_gleiche_gruppe_wird_summiert(self):
        # Zwei Stoffe unter der Kleinmenge, zusammen darüber - der Kern der
        # Prüfung: nicht der Einzelstoff zählt, sondern der Lagerabschnitt.
        befunde = mengenschwellen.pruefe_unterbereich([
            stoff('Xylol', 60, 'kg', 'H226', '3'),
            stoff('Toluol', 60, 'kg', 'H226', '3'),
        ])
        self.assertEqual(len(befunde), 1)
        self.assertEqual(befunde[0]['summe_kg'], 120.0)
        self.assertEqual(sorted(befunde[0]['stoffnamen']), ['Toluol', 'Xylol'])

    def test_zusatzschwelle_schlaegt_kleinmenge(self):
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Aceton', 250, 'kg', 'H225', '3')])
        self.assertEqual(befunde[0]['status'], 'zusatz')
        self.assertEqual(befunde[0]['zusatz_ab_kg'], 200.0)

    def test_h224_hat_eigene_zehn_kilo_grenze(self):
        # H224 ist allein auf 10 kg begrenzt, auch wenn die Summe H224+H225 die
        # 20-kg-Grenze nicht überschreitet.
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Ether', 12, 'L', 'H224', '3')])
        gruppen = {b['gruppe']: b for b in befunde}
        self.assertIn('entzfluessig_h224', gruppen)
        self.assertEqual(gruppen['entzfluessig_h224']['kleinmenge_kg'], 10.0)

    def test_h_satz_hat_vorrang_vor_lagerklasse(self):
        # Ein Stoff der LGK 3 mit H226 darf nicht zusätzlich an der 20-kg-Regel
        # für H224/H225 gemessen werden.
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Xylol', 150, 'kg', 'H226', '3')])
        self.assertEqual({b['gruppe'] for b in befunde}, {'entzfluessig_kat3'})

    def test_lagerklasse_als_ersatz_ohne_h_satz(self):
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Altöl', 1100, 'kg', '', '10')])
        self.assertEqual(befunde[0]['gruppe'], 'brennbar_fluessig_lgk10')
        self.assertEqual(befunde[0]['kleinmenge_kg'], 1000.0)

    def test_stueck_und_fehlende_menge_gehen_nicht_in_die_summe(self):
        befunde = mengenschwellen.pruefe_unterbereich([
            stoff('Druckgasflasche', 5, 'Stk', 'H280', '2A'),
            stoff('Pulver', None, 'kg', 'H228', '4.1B'),
        ])
        self.assertEqual(befunde, [])

    def test_stoff_ohne_massenbezug_wird_als_hinweis_gefuehrt(self):
        befunde = mengenschwellen.pruefe_unterbereich([
            stoff('Xylol', 150, 'kg', 'H226', '3'),
            stoff('Druckgasflasche', 5, 'Stk', 'H280', '2A'),
        ])
        self.assertIn('Druckgasflasche', befunde[0]['ohne_menge'])

    def test_gesamtgrenze_1500_kg(self):
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Wasser', 1600, 'L', '', '12')])
        gesamt = [b for b in befunde if b['status'] == 'gesamt']
        self.assertEqual(len(gesamt), 1)
        self.assertEqual(gesamt[0]['kleinmenge_kg'], 1500.0)
        self.assertEqual(gesamt[0]['massnahmen_gruppen'], ('gesamt',))

    def test_jede_regel_hat_eine_massnahmengruppe(self):
        # Keine Schwelle darf ohne Maßnahmenkarte in der Oberfläche landen.
        for regel in mengenschwellen.SCHWELLEN:
            self.assertIn(regel['gruppe'],
                          mengenschwellen.MASSNAHMEN_JE_REGEL)
            for gruppe in mengenschwellen.MASSNAHMEN_JE_REGEL[regel['gruppe']]:
                self.assertIn(gruppe, mengenschwellen.MASSNAHMEN)

    def test_massnahmengruppen_der_befunde(self):
        h226 = mengenschwellen.pruefe_unterbereich(
            [stoff('Xylol', 150, 'kg', 'H226', '3')])[0]
        self.assertEqual(h226['massnahmen_gruppen'], ('entzfluessig',))

        h271 = mengenschwellen.pruefe_unterbereich(
            [stoff('Nitrat', 3, 'kg', 'H271', '5.1A')])[0]
        self.assertEqual(h271['massnahmen_gruppen'], ('oxidierend',))

        # Akut toxisches Gas: Abschnitt 8 und Abschnitt 10 gelten beide.
        gas = mengenschwellen.pruefe_unterbereich(
            [stoff('Chlorgas', 2, 'kg', 'H330, H280', '2A')])[0]
        self.assertEqual(gas['massnahmen_gruppen'],
                         ('akut_toxisch', 'gase'))

    def test_geloeschte_stoffe_zaehlen_nicht(self):
        befunde = mengenschwellen.pruefe_unterbereich([
            stoff('Xylol', 150, 'kg', 'H226', '3'),
            stoff('Geloescht', 500, 'kg', 'H226', '3', is_deleted=True),
        ])
        self.assertEqual(befunde[0]['summe_kg'], 150.0)

    def test_stoffe_ohne_menge_zaehlt(self):
        stoffe = [
            stoff('Druckgasflasche', 5, 'Stk', 'H280', '2A'),
            stoff('Pulver', None, 'kg', 'H228', '4.1B'),
            stoff('Xylol', 10, 'kg', 'H226', '3'),
        ]
        self.assertEqual(mengenschwellen.stoffe_ohne_menge(stoffe), 2)

    # Die folgenden Fälle prüfen die Gruppen, die erst im Abgleich gegen den
    # amtlichen Text aufgenommen wurden (Tabelle 1 der TRGS 510).
    def test_cmr_kat1_fuenfzig_kilo(self):
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Benzol', 60, 'kg', 'H350', '6.1C')])
        self.assertEqual(befunde[0]['gruppe'], 'cmr_kat1')
        self.assertEqual(befunde[0]['kleinmenge_kg'], 50.0)

    def test_zielorgantoxisch_kat1(self):
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Xylol', 60, 'kg', 'H370', '6.1C')])
        self.assertEqual(befunde[0]['gruppe'], 'zielorgantoxisch_kat1')

    def test_selbstzersetzlich_einhundert_kilo(self):
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Peroxid', 150, 'kg', 'H242', '5.2')])
        self.assertEqual(befunde[0]['gruppe'], 'selbstzersetzlich')
        self.assertEqual(befunde[0]['kleinmenge_kg'], 100.0)

    def test_brandfoerdernd_kat1_ein_kilo(self):
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Nitrat', 3, 'kg', 'H271', '5.1A')])
        self.assertEqual(befunde[0]['gruppe'], 'brandfoerdernd_kat1')
        self.assertEqual(befunde[0]['kleinmenge_kg'], 1.0)

    def test_aerosole_zwanzig_kilo(self):
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Spray', 25, 'kg', 'H222', '2B')])
        self.assertEqual(befunde[0]['gruppe'], 'aerosole')
        self.assertEqual(befunde[0]['kleinmenge_kg'], 20.0)

    def test_toxisches_gas_hat_eigene_zeile(self):
        # Akut toxisches Gas (H330 mit H280): eigenes Limit von 0,5 kg - und
        # NICHT die 50-kg-Zeile für Flüssigkeiten/Feststoffe (ausschluss_h).
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Chlorgas', 1, 'kg', 'H330, H280', '2A')])
        gruppen = {b['gruppe'] for b in befunde}
        self.assertIn('akut_toxisch_gas', gruppen)
        self.assertNotIn('akut_toxisch', gruppen)
        gas = [b for b in befunde if b['gruppe'] == 'akut_toxisch_gas'][0]
        self.assertEqual(gas['kleinmenge_kg'], 0.5)

    def test_akut_toxische_fluessigkeit_bleibt_bei_fuenfzig_kilo(self):
        # Ohne H280/H281 greift die Gas-Zeile nicht.
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Toxisch', 60, 'kg', 'H330', '6.1A')])
        self.assertEqual({b['gruppe'] for b in befunde}, {'akut_toxisch'})

    def test_druckgas_ohne_weitere_einstufung(self):
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Stickstoff', 60, 'kg', 'H280', '2A')])
        self.assertEqual(befunde[0]['gruppe'], 'gase_unter_druck')

    def test_gas_ohne_h_satz_kein_rueckfall_ueber_die_lagerklasse(self):
        # LGK 2A umfasst brennbare und nicht brennbare Gase - ein Rückfall über
        # die Lagerklasse würde jedes Druckgas als entzündbar melden (im Browser
        # nachgestellt: ohne H-Sätze kamen zwei sich widersprechende Befunde).
        # Ohne H-Sätze bleibt ein Gas daher ungeprüft.
        befunde = mengenschwellen.pruefe_unterbereich(
            [stoff('Druckgas', 60, 'kg', '', '2A')])
        self.assertEqual(befunde, [])


class TestAbgleichTabelle1(unittest.TestCase):
    """Sperrt den Abgleich gegen die amtliche Tabelle 1 fest.

    Nennt die Tabelle 1 einen H-Satz mit einer Mengenschwelle, muss er in der
    Regeltabelle vorkommen. Fällt ein Eintrag beim Umbau heraus, schlägt dieser
    Test an.
    """

    # Alle H-Sätze, für die Tabelle 1 der TRGS 510 eine Menge nennt.
    H_SAETZE_TABELLE_1 = (
        'H300', 'H310', 'H330', 'H301', 'H311', 'H331',   # akut toxisch
        'H340', 'H350', 'H350i', 'H360', 'H360F', 'H360D',
        'H360FD', 'H360Fd', 'H360Df',                     # CMR Kat. 1A/1B
        'H370', 'H372',                                   # zielorgantoxisch
        'H220', 'H221',                                   # entzündbare Gase
        'H270',                                           # oxidierende Gase
        'H280', 'H281',                                   # Gase unter Druck
        'H222', 'H223', 'H229',                           # Aerosole
        'H224', 'H225', 'H226',                           # entzündbare Flüssigkeiten
        'H228',                                           # entzündbare Feststoffe
        'H242',                                           # selbstzersetzlich
        'H250', 'H251', 'H252',                           # pyrophor / selbsterhitzend
        'H260', 'H261',                                   # wasserreaktiv
        'H271', 'H272',                                   # oxidierend
        'H206', 'H207', 'H208',                           # desensibilisierte Explosivstoffe
    )

    def test_alle_h_saetze_der_tabelle_sind_erfasst(self):
        erfasst = set()
        for regel in mengenschwellen.SCHWELLEN:
            erfasst |= set(regel['h_saetze'])
        fehlend = [h for h in self.H_SAETZE_TABELLE_1 if h not in erfasst]
        self.assertEqual(fehlend, [], f'Tabelle-1-Sätze ohne Regel: {fehlend}')

    def test_gesamtgrenze_ist_1500_kg(self):
        self.assertEqual(mengenschwellen.GESAMT_KLEINMENGEN_KG, 1500.0)

    def test_zusammenlagerungsschwelle_ist_200_kg(self):
        self.assertEqual(mengenschwellen.ZUSAMMENLAGERUNG_AB_KG, 200.0)

    def test_jede_regel_hat_eine_quelle(self):
        for regel in mengenschwellen.SCHWELLEN:
            self.assertTrue(regel['quelle'], regel['gruppe'])
            self.assertIn('TRGS 510', regel['quelle'])


class TestAlleBefunde(unittest.TestCase):
    """Aufteilung auf Lagerabschnitte und Sortierung."""

    def test_abschnitte_werden_getrennt(self):
        befunde = mengenschwellen.alle_befunde([
            stoff('Xylol', 150, 'kg', 'H226', '3', unterbereich_id=1),
            stoff('Aceton', 250, 'kg', 'H225', '3', unterbereich_id=2),
        ])
        self.assertEqual({b['unterbereich_id'] for b in befunde}, {1, 2})

    def test_stoffe_ohne_standort_werden_uebersprungen(self):
        befunde = mengenschwellen.alle_befunde([
            stoff('Xylol', 150, 'kg', 'H226', '3', unterbereich_id=None),
        ])
        self.assertEqual(befunde, [])

    def test_zusatzschwelle_steht_vorn(self):
        befunde = mengenschwellen.alle_befunde([
            stoff('Xylol', 150, 'kg', 'H226', '3', unterbereich_id=1),
            stoff('Aceton', 250, 'kg', 'H225', '3', unterbereich_id=1),
        ])
        self.assertEqual(befunde[0]['status'], 'zusatz')


class TestMengenschwellenSeite(unittest.TestCase):
    """Liste und Seiten — mit Datenbank."""

    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()
        with app.app_context():
            db.create_all()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def _umgebung(self, ueber_schwelle=True):
        """Admin mit einem Lagerabschnitt und einem entzündbaren Stoff."""
        with app.app_context():
            admin = User(username='chef_mengen', role='admin')
            admin.set_password('pass123')
            db.session.add(admin)
            db.session.commit()

            bereich = Bereich(name='Labor M', owner_id=admin.id)
            db.session.add(bereich)
            db.session.commit()

            unterbereich = Unterbereich(name='Schrank M1', bereich_id=bereich.id)
            db.session.add(unterbereich)
            db.session.commit()
            self.unterbereich_id = unterbereich.id

            db.session.add(Gefahrstoff(
                name='Testxylol',
                unterbereich_id=unterbereich.id,
                user_id=admin.id,
                menge=150.0 if ueber_schwelle else 5.0,
                mengeneinheit='kg',
                h_saetze='H226',
                lagerklasse='3',
                is_approved=True,
            ))
            db.session.commit()

        self.client.post('/login',
                         data={'username': 'chef_mengen', 'password': 'pass123'},
                         follow_redirects=True)

    def _seite(self, pfad='/mengenschwellen'):
        res = self.client.get(pfad)
        self.assertEqual(res.status_code, 200, pfad)
        return res.get_data(as_text=True)

    def test_seite_verlangt_anmeldung(self):
        res = self.client.get('/mengenschwellen')
        self.assertEqual(res.status_code, 302)

    def test_ueberschreitung_erscheint_in_der_liste(self):
        self._umgebung(ueber_schwelle=True)
        html = self._seite()
        # Auf Zeilenmerkmale prüfen, nicht auf den Kacheltext: "Kleinmenge
        # überschritten" steht auch als Beschriftung der Kennzahl oben.
        self.assertIn('Testxylol', html)
        self.assertIn('Entzündbare Flüssigkeiten Kat. 3', html)
        self.assertIn('Schrank M1', html)

    def test_eingehaltene_kleinmenge_ergibt_leerzustand(self):
        self._umgebung(ueber_schwelle=False)
        html = self._seite()
        self.assertIn('Keine überschrittenen Mengenschwellen', html)
        self.assertNotIn('Testxylol', html)

    def test_detailseite_zeigt_den_hinweis(self):
        self._umgebung(ueber_schwelle=True)
        with app.app_context():
            stoff_id = Gefahrstoff.query.filter_by(name='Testxylol').first().id
        html = self._seite(f'/view/{stoff_id}')
        self.assertIn('Mengenschwellen im Lagerabschnitt (TRGS 510)', html)
        self.assertIn('150.0', html)

    def test_uebersicht_zeigt_das_symbol(self):
        self._umgebung(ueber_schwelle=True)
        html = self._seite(f'/standort/{self.unterbereich_id}')
        self.assertIn('Mengenschwelle im Lagerabschnitt überschritten', html)

    def test_navigationszähler_vorhanden(self):
        self._umgebung(ueber_schwelle=True)
        html = self._seite(f'/standort/{self.unterbereich_id}')
        self.assertIn('Mengenschwellen', html)
        self.assertIn('nav-count', html)


class TestStufe3Formular(unittest.TestCase):
    """Live-Prüfung im Formular (Stufe 3): Vorschau-Endpunkt und Warnung nach
    dem Speichern."""

    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()
        with app.app_context():
            db.create_all()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def _umgebung(self):
        with app.app_context():
            admin = User(username='chef_stufe3', role='admin')
            admin.set_password('pass123')
            db.session.add(admin)
            db.session.commit()
            bereich = Bereich(name='Labor S3', owner_id=admin.id)
            db.session.add(bereich)
            db.session.commit()
            unter = Unterbereich(name='Schrank S3', bereich_id=bereich.id)
            db.session.add(unter)
            db.session.commit()
            self.unter_id = unter.id
        self.client.post('/login',
                         data={'username': 'chef_stufe3', 'password': 'pass123'},
                         follow_redirects=True)

    def test_vorschau_verlangt_anmeldung(self):
        res = self.client.get('/api/mengenschwellen_vorschau',
                              query_string={'unterbereich_id': 1, 'menge': 200})
        self.assertEqual(res.status_code, 302)

    def test_vorschau_ohne_standort_ist_leer(self):
        self._umgebung()
        res = self.client.get('/api/mengenschwellen_vorschau',
                              query_string={'menge': '200', 'h_saetze': 'H226'})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()['hinweise'], [])

    def test_vorschau_meldet_ueberschreitung(self):
        self._umgebung()
        res = self.client.get('/api/mengenschwellen_vorschau', query_string={
            'unterbereich_id': self.unter_id, 'name': 'Testxylol',
            'menge': '150', 'mengeneinheit': 'kg', 'h_saetze': 'H226',
            'lagerklasse': '3'})
        hinweise = res.get_json()['hinweise']
        self.assertEqual(len(hinweise), 1)
        self.assertIn('Kleinmenge', hinweise[0])

    def test_vorschau_beruecksichtigt_bestand(self):
        # 60 kg im Schrank + 60 kg im Formular = 120 kg > 100 kg Kleinmenge.
        self._umgebung()
        with app.app_context():
            db.session.add(Gefahrstoff(name='Bestand', unterbereich_id=self.unter_id,
                                       menge=60.0, mengeneinheit='kg',
                                       h_saetze='H226', lagerklasse='3'))
            db.session.commit()
        res = self.client.get('/api/mengenschwellen_vorschau', query_string={
            'unterbereich_id': self.unter_id, 'name': 'Neu',
            'menge': '60', 'mengeneinheit': 'kg', 'h_saetze': 'H226'})
        self.assertEqual(len(res.get_json()['hinweise']), 1)

    def test_vorschau_schliesst_den_bearbeiteten_stoff_aus(self):
        # Beim Bearbeiten darf die alte Menge des Stoffes nicht zusätzlich
        # zählen. Bestand: der bearbeitete Stoff 60 kg + ein zweiter 30 kg = 90 kg
        # (unter der Kleinmenge von 100 kg). Ohne Ausschluss kämen die alten
        # 60 kg ein zweites Mal hinzu (150 kg) - und das wäre eine Falschwarnung.
        self._umgebung()
        with app.app_context():
            a = Gefahrstoff(name='Bearbeitet', unterbereich_id=self.unter_id,
                            menge=60.0, mengeneinheit='kg',
                            h_saetze='H226', lagerklasse='3')
            db.session.add(a)
            db.session.add(Gefahrstoff(name='Zweiter', unterbereich_id=self.unter_id,
                                       menge=30.0, mengeneinheit='kg',
                                       h_saetze='H226', lagerklasse='3'))
            db.session.commit()
            stoff_id = a.id

        gemeinsam = {'unterbereich_id': self.unter_id, 'name': 'Bearbeitet',
                     'menge': '60', 'mengeneinheit': 'kg', 'h_saetze': 'H226'}

        # Mit Ausschluss des bearbeiteten Stoffes: 60 + 30 = 90 kg, kein Befund.
        res = self.client.get('/api/mengenschwellen_vorschau',
                              query_string=dict(gemeinsam, stoff_id=stoff_id))
        self.assertEqual(res.get_json()['hinweise'], [])

        # Gegenprobe ohne Ausschluss: 60 + 60 + 30 = 150 kg, Befund.
        res = self.client.get('/api/mengenschwellen_vorschau',
                              query_string=gemeinsam)
        self.assertEqual(len(res.get_json()['hinweise']), 1)

    def test_anlegen_warnt_nach_dem_speichern(self):
        self._umgebung()
        res = self.client.post('/add', data={
            'name': 'Testxylol', 'unterbereich_id': str(self.unter_id),
            'menge': '150', 'mengeneinheit': 'kg', 'h_saetze': 'H226',
            'lagerklasse': '3', 'substitutionspruefung': 'nein',
        }, follow_redirects=True)
        html = res.get_data(as_text=True)
        self.assertIn('Mengenschwelle (TRGS 510)', html)
        self.assertIn('Kleinmenge', html)

    def test_anlegen_warnt_nicht_unterhalb_der_schwelle(self):
        self._umgebung()
        res = self.client.post('/add', data={
            'name': 'Kleinstoff', 'unterbereich_id': str(self.unter_id),
            'menge': '10', 'mengeneinheit': 'kg', 'h_saetze': 'H226',
            'lagerklasse': '3', 'substitutionspruefung': 'nein',
        }, follow_redirects=True)
        self.assertNotIn('Mengenschwelle (TRGS 510)', res.get_data(as_text=True))

    def test_formular_enthaelt_die_vorschau_box(self):
        self._umgebung()
        html = self._seite_gefahrstoff_formular('/add')
        self.assertIn('mengenschwellen-vorschau', html)
        self.assertIn('mengenschwellen_vorschau.js', html)

    def test_bearbeiten_uebergibt_die_stoff_id(self):
        # Die Box im Bearbeiten-Formular muss die Stoff-ID mitgeben, sonst
        # zählte die alte Menge doppelt (siehe Test oben).
        self._umgebung()
        with app.app_context():
            s = Gefahrstoff(name='Bearbeiten', unterbereich_id=self.unter_id,
                            menge=10.0, mengeneinheit='kg',
                            h_saetze='H226', lagerklasse='3')
            db.session.add(s)
            db.session.commit()
            stoff_id = s.id
        html = self._seite_gefahrstoff_formular(f'/edit/{stoff_id}')
        self.assertIn('mengenschwellen-vorschau', html)
        self.assertIn(f'data-stoff-id="{stoff_id}"', html)

    def _seite_gefahrstoff_formular(self, pfad):
        res = self.client.get(pfad)
        self.assertEqual(res.status_code, 200, pfad)
        return res.get_data(as_text=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
