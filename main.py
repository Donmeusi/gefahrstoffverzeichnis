from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory, send_file, jsonify, g, abort, session
from flask.sessions import SecureCookieSessionInterface
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from werkzeug.middleware.proxy_fix import ProxyFix
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
import os
import json
import hashlib
import re
import subprocess
import platform
import secrets
import threading
import time
import calendar
from datetime import datetime, timedelta, date
from html import escape as html_escape
from flask_wtf.csrf import CSRFProtect, CSRFError
import pandas as pd
from io import BytesIO
import pdfplumber
import re
from html import escape
from html.parser import HTMLParser
import qrcode
import base64
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from ldap_auth import authenticate_ldap, is_ldap_enabled
import mengenschwellen
import trgs510
import wikidata
import echa_anhang_vi
import sdb_parser
import import_gefahrstoffe
from piktogramme import piktogramme_fuer, signalwort_fuer, codes_aus_text, unbekannte_codes
from types import SimpleNamespace

basedir = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
# Reverse Proxy Unterstützung (z.B. für Nginx/Apache Subdomains wie gefstoff.hs-anhalt.de)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
# Kein Rückfallwert: Ein Standardwert im Repo ist öffentlich bekannt, und
# flask_login legt die Benutzer-ID in das damit signierte Cookie — wer den
# Schlüssel kennt, kann jede beliebige Sitzung fälschen. Fehlt die Variable,
# soll die Anwendung beim Start abbrechen statt still unsicher zu laufen.
app.secret_key = os.environ["FLASK_SECRET_KEY"]

# --- Security & Session Configuration ---
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
# Ohne diese Angabe gilt der Flask-Standard von 31 Tagen. Eine angemeldete
# Sitzung auf einem gemeinsam genutzten Rechner soll nicht wochenlang gueltig
# bleiben.
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=12)
app.config['SESSION_PERMANENT'] = True
# Das Secure-Flag des Sitzungscookies haengt vom tatsaechlichen Zugriffsweg
# ab, nicht von der Konfiguration: Die Anwendung laeuft im LAN ueber HTTP und
# gleichzeitig hinter einem Reverse Proxy ueber HTTPS. Ein festes Flag macht
# einen der beiden Wege kaputt — ein Secure-Cookie nimmt der Browser ueber
# HTTP nicht an, und ohne Flagge wandert es unverschluesselt.
#
# ProxyFix hat den Scheme bereits aus X-Forwarded-Proto uebernommen, bevor
# die Anwendung den Request sieht. SESSION_COOKIE_SECURE kann die Erkennung
# bei Bedarf erzwingen (true/false), etwa hinter einem Proxy, der den Header
# nicht setzt.
class SchemeAwareSessionInterface(SecureCookieSessionInterface):
    def get_cookie_secure(self, app):
        override = os.environ.get('SESSION_COOKIE_SECURE')
        if override is not None:
            return override.strip().lower() not in ('false', '0', 'no', 'off')
        try:
            return request.is_secure
        except RuntimeError:          # Aufruf ausserhalb eines Requests
            return app.config.get('SESSION_COOKIE_SECURE', True)


app.session_interface = SchemeAwareSessionInterface()

app_data_dir = os.environ.get('APP_DATA_DIR', os.path.join(basedir, 'data'))
os.makedirs(app_data_dir, exist_ok=True)

db_data_path = os.path.join(app_data_dir, 'gefahrstoffe.db')
db_root_path = os.path.join(basedir, 'gefahrstoffe.db')

if os.path.exists(db_root_path) and (not os.path.exists(db_data_path) or os.path.getsize(db_data_path) == 0):
    import shutil
    shutil.copy2(db_root_path, db_data_path)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_data_path

try:
    from migrate_db import run_migrations
    run_migrations()
except Exception as e:
    print(f"Auto-migration warning: {e}")

UPLOAD_FOLDER = os.path.join(app_data_dir, 'uploads')

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

csrf = CSRFProtect(app)

@app.errorhandler(CSRFError)
def handle_csrf_error(e):
    flash('Deine Sitzung oder das Sicherheits-Token ist abgelaufen. Bitte melde dich erneut an.', 'error')
    return redirect(url_for('login'))

# Wird im Fußbereich angezeigt UND als Cache-Buster für style.css verwendet
# (base.html: ?v={{ APP_VERSION }}). Nach Änderungen an style.css muss diese
# Zahl hochgezählt werden, sonst liefern die Browser weiter die alte Fassung
# aus ihrem Cache und die Änderung wirkt beim Nutzer nicht.
APP_VERSION = "2.6.10"

# Obergrenze der Trefferliste in /suche. Eine breite Suche ("e") würde sonst
# wieder tausende Zeilen rendern - genau der Fall, den die Standortansicht
# abgeschafft hat. Die Zahl der Treffer wird trotzdem vollständig gemeldet.
SUCHERGEBNISSE_MAX = 200

@app.context_processor
def inject_globals():
    return {
        'APP_VERSION': APP_VERSION,
        'CURRENT_YEAR': datetime.utcnow().year,
        # Datenstand der amtlichen Einstufung - auf jeder Seite verfuegbar,
        # damit Add-/Edit-Formular und Systemseite denselben Hinweis zeigen.
        'echa_status': echa_anhang_vi.aktualitaet(),
    }

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'doc', 'docx'}

# Magic Bytes je Endung. Die Endung allein reicht nicht: Eine als .pdf
# getarnte ausfuehrbare Datei wurde bisher gespeichert und als PDF
# ausgeliefert (F-07). Die Signaturen decken die Endungen der Whitelist ab;
# OOXML (.docx) ist ein ZIP-Container, .doc ein OLE2-Container.
DATEI_SIGNATUREN = {
    'pdf': (b'%PDF-',),
    'png': (b'\x89PNG\r\n\x1a\n',),
    'jpg': (b'\xff\xd8\xff',),
    'jpeg': (b'\xff\xd8\xff',),
    'doc': (b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1',),
    'docx': (b'PK\x03\x04',),
}
SIGNATUR_MAX_LAENGE = max(
    len(signatur)
    for signaturen in DATEI_SIGNATUREN.values()
    for signatur in signaturen)

# Grenzen fuer das Auslesen von Sicherheitsdatenblaettern. pdfplumber parst
# beim Oeffnen die Xref-Struktur der gesamten Datei; ohne Grenze kann ein
# 16-MB-PDF mit vielen Objekten oder Seiten einen Waitress-Thread laenger
# blockieren als der Request vertraegt (F-07). signal.alarm ist unter
# Waitress (mehrere Threads) nicht nutzbar, deshalb ein Arbeits-Thread mit
# join-Zeitlimit.
PDF_MAX_SEITEN = 200
PDF_MAX_PARSE_SEKUNDEN = 30

# Ablage für den Excel-/CSV-Import. Zwischen Vorschau und Bestätigung liegt der
# geprüfte Stand als JSON-Datei unter einem Zufallstoken: Die Flask-Sitzung ist
# ein signiertes Cookie und fasst keine 5000 Zeilen. Nach einer Stunde wird
# aufgeräumt - wer die Vorschau so lange offen lässt, lädt neu hoch.
#
# Bewusst neben uploads/ und nicht darin: /uploads/<filename> liefert aus
# diesem Verzeichnis aus, und ein Zwischenstand hat dort nichts zu suchen.
IMPORT_ORDNER = os.path.join(app_data_dir, '_import')
IMPORT_TOKEN_MUSTER = re.compile(r'^[A-Za-z0-9_-]{16,64}$')
IMPORT_ZWISCHENSTAND_SEKUNDEN = 3600

# Felder, die beim Aktualisieren vorhandener Stoffe gefüllt werden - aber nur,
# wenn sie dort leer sind. Der Import überschreibt nichts (dieselbe Regel wie
# der SDB-Import); wer Werte ändern will, bearbeitet den Stoff.
IMPORT_AKTUALISIERBARE_FELDER = (
    'cas_nummer', 'eg_nummer', 'signalwort', 'piktogramme',
    'gefahrenkategorien', 'h_saetze', 'p_saetze', 'lagerort', 'lagerklasse',
    'menge', 'mengeneinheit', 'sdb_datum', 'substitutionspruefung',
    'ersatzstoff', 'begruendung', 'substitution_geprueft_am',
    'unterbereich_id',
)

# Mindestlaenge fuer lokal gesetzte Passwoerter. Gilt fuer Registrierung,
# Benutzeranlage und Passwortwechsel im Profil. Die Grenze liegt bewusst
# ueber vier Zeichen: kontoloesende Angriffe laufen sonst im Sekundentakt
# durch, zumal es keinen Brute-Force-Schutz am Login gibt.
MIN_PASSWORT_LAENGE = 12

# Ziel-Repository für das In-App-Update. Das Formular im Adminbereich kann
# diese Angabe nur bestätigen, nicht ersetzen: ein frei wählbares Remote macht
# aus dem Admin-Konto Codeausführung (git pull + pip install im Container).
# Abweichende Installationen setzen UPDATE_REPO_URL in der .env.
UPDATE_REPO_URL = os.environ.get(
    'UPDATE_REPO_URL',
    'https://github.com/Donmeusi/gefahrstoffverzeichnis'
).strip().rstrip('/')

# Branch-Namen landen als Argument in `git checkout`. Ohne Prüfung wird ein
# Wert wie "-f" als Option gelesen.
BRANCH_MUSTER = re.compile(r'^(?!-)(?!/)[A-Za-z0-9._/-]{1,80}$')

# `ext::` ist ein git-Transport, der ein Kommando ausführt.
GIT_HART = ['git', '-c', 'protocol.ext.allow=never']


def passwort_hinweis(password):
    """Gibt eine Fehlermeldung zurueck oder None, wenn das Passwort genuegt."""
    if not password or len(password) < MIN_PASSWORT_LAENGE:
        return (f'Das Passwort muss mindestens {MIN_PASSWORT_LAENGE} Zeichen '
                'lang sein.')
    return None


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def signatur_passt(daten, endung):
    """True, wenn der Dateikopf zu den Magic Bytes der Endung passt."""
    signaturen = DATEI_SIGNATUREN.get((endung or '').lower())
    if not signaturen or not daten:
        return False
    return any(daten.startswith(signatur) for signatur in signaturen)

def datei_signatur_gueltig(file_obj):
    """Prueft den Dateikopf einer hochgeladenen Datei gegen ihre Endung.

    Liest nur den Kopf und setzt den Stream zurueck, damit der anschliessende
    save() die vollstaendige Datei schreibt. Leere Dateien werden abgelehnt.
    """
    if not file_obj or not file_obj.filename or '.' not in file_obj.filename:
        return False
    endung = file_obj.filename.rsplit('.', 1)[1].lower()
    stream = getattr(file_obj, 'stream', None)
    if stream is None:
        return False
    try:
        position = stream.tell()
        kopf = stream.read(SIGNATUR_MAX_LAENGE)
        stream.seek(position)
    except (AttributeError, OSError, ValueError):
        return False
    return signatur_passt(kopf, endung)

def upload_datei_gueltig(file_obj):
    """Endung und Dateikopf muessen zusammenpassen."""
    return (file_obj is not None and file_obj.filename != ''
            and allowed_file(file_obj.filename)
            and datei_signatur_gueltig(file_obj))

def save_file_with_stoff_name(file_obj, stoff_name, suffix=""):
    """
    Speichert eine Datei und benennt sie nach dem Stoffnamen um.
    Beispiel: stoff_name="Aceton", suffix="SDB" -> Aceton_SDB.pdf
    """
    import re
    upload_dir = app.config.get('UPLOAD_FOLDER', os.path.join(basedir, 'data', 'uploads'))
    os.makedirs(upload_dir, exist_ok=True)
    
    ext = file_obj.filename.rsplit('.', 1)[1].lower() if '.' in file_obj.filename else 'pdf'
    
    # Bereinige den Stoffnamen für Dateinamen
    safe_name = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', stoff_name)
    if not safe_name.strip('_'):
        safe_name = "stoff"
        
    base_name = f"{safe_name}_{suffix}" if suffix else safe_name
    
    filename = secure_filename(f"{base_name}.{ext}")
    if not filename: 
        filename = f"dokument_{suffix}.{ext}" if suffix else f"dokument.{ext}"
        
    counter = 1
    original_filename = filename
    name_part, ext_part = os.path.splitext(original_filename)
    
    while os.path.exists(os.path.join(upload_dir, filename)):
        filename = f"{name_part}_{counter}{ext_part}"
        counter += 1
        
    file_obj.save(os.path.join(upload_dir, filename))
    return filename

db = SQLAlchemy(app)
migrate = Migrate(app, db)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = "Bitte logge dich ein, um diese Seite zu sehen."

# ─── Serverseitige Sitzungsliste ─────────────────────────────────────────────
# Flask legt die Sitzung nur in einem signierten Cookie ab. Ein Logout loescht
# damit nur das Cookie im Browser; ein zuvor kopiertes Cookie bliebe bis zum
# Ablauf gueltig. Deshalb fuehrt die Anwendung eine Liste der ausgestellten
# Sitzungstoken: Der Eintrag entsteht beim Login, wird bei jeder Anfrage in
# load_user geprueft und beim Logout entfernt.
#
# Grenze: Die Liste liegt im Prozessspeicher. Waitress laeuft als einzelner
# Prozess mit mehreren Threads, das genuegt hier - ein Neustart der Anwendung
# entfernt aber alle Eintraege. Danach sind alle Sitzungen abgemeldet und die
# Nutzer muessen sich neu anmelden (die Cookies allein sind dann wertlos).
_sitzungen = {}
_sitzungen_lock = threading.Lock()


def _sitzung_registrieren(user):
    """Stellt einen Sitzungstoken aus und traegt ihn in die Liste ein."""
    token = secrets.token_urlsafe(32)
    ablauf = (time.time()
              + app.config['PERMANENT_SESSION_LIFETIME'].total_seconds())
    jetzt = time.time()
    with _sitzungen_lock:
        # Abgelaufene Eintraege bei dieser Gelegenheit entfernen, damit die
        # Liste nicht unbegrenzt waechst.
        for alter_token, (_, alter_ablauf) in list(_sitzungen.items()):
            if alter_ablauf < jetzt:
                _sitzungen.pop(alter_token, None)
        _sitzungen[token] = (user.id, ablauf)
    session['_session_token'] = token


def _sitzung_gueltig(user):
    """True, wenn der Token dieser Sitzung ausgestellt und nicht abgelaufen ist."""
    token = session.get('_session_token')
    if not token:
        return False
    with _sitzungen_lock:
        eintrag = _sitzungen.get(token)
        if not eintrag:
            return False
        user_id, ablauf = eintrag
        if ablauf < time.time():
            _sitzungen.pop(token, None)
            return False
        return user_id == user.id


def _sitzung_abmelden():
    """Entfernt den Token dieser Sitzung aus der Liste."""
    token = session.get('_session_token')
    if token:
        with _sitzungen_lock:
            _sitzungen.pop(token, None)


@login_manager.user_loader
def load_user(user_id):
    user = User.query.get(int(user_id))
    if user is None:
        return None
    # Sitzungen aus der Zeit vor diesem Feld tragen 0 und bleiben gueltig;
    # nach einem Passwortwechsel passt der Wert nicht mehr und die Sitzung
    # gilt als abgemeldet.
    if session.get('_session_version', 0) != (user.session_version or 0):
        return None
    # Serverseitige Liste: Ohne den beim Login ausgestellten Token gilt die
    # Sitzung nicht mehr. Das betrifft ein kopiertes Cookie nach dem Logout
    # und alle Sitzungen nach einem Neustart der Anwendung.
    if not _sitzung_gueltig(user):
        return None
    return user

# ─── Assoziationstabelle User <-> Bereich ────────────────────────────────────
user_bereiche = db.Table('user_bereiche',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('bereich_id', db.Integer, db.ForeignKey('bereich.id'), primary_key=True)
)

# ─── Modelle ─────────────────────────────────────────────────────────────────

class User(UserMixin, db.Model):
    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    _is_admin     = db.Column('is_admin', db.Boolean, default=False, nullable=False)
    # Rollen: 'admin' | 'moderator' | 'benutzer' | 'lesen'
    role          = db.Column(db.String(20), default='benutzer', nullable=False)
    created_by    = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    # Herkunft der Anmeldung: 'lokal' (Passwort in dieser Datenbank) oder
    # 'ldap'. Ein Konto aus dem Verzeichnisdienst darf kein lokales Passwort
    # setzen - sonst laeuft eine Sperre oder Loeschung im AD ins Leere.
    auth_source   = db.Column(db.String(10), default='lokal', nullable=False,
                              server_default='lokal')
    # Wird bei jedem Passwortwechsel erhoeht. Die Sitzung traegt den Wert mit
    # und wird ungueltig, sobald er abweicht; damit beendet ein
    # Passwortwechsel auch Sitzungen auf anderen Geraeten.
    session_version = db.Column(db.Integer, default=0, nullable=False,
                                server_default='0')

    # Bereiche, die diesem Benutzer zugewiesen sind
    assigned_bereiche = db.relationship(
        'Bereich', secondary=user_bereiche,
        back_populates='assigned_users', lazy='dynamic'
    )

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_mod_or_admin(self):
        return self.role in ('admin', 'moderator')

    @property
    def is_leser(self):
        return self.role == 'lesen'

    @property
    def can_write(self):
        return self.role in ('admin', 'moderator', 'benutzer')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        # Neue Fassung -> alle laufenden Sitzungen dieses Kontos verfallen.
        self.session_version = (self.session_version or 0) + 1

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    action = db.Column(db.String(50))  # CREATE, UPDATE, DELETE
    entity_type = db.Column(db.String(50))  # Gefahrstoff, etc.
    entity_id = db.Column(db.Integer)
    details = db.Column(db.Text)
    
    # passive_deletes: Beim Löschen eines Benutzers darf SQLAlchemy die user_id
    # in dessen Einträgen nicht auf NULL setzen. Ohne das verliert die Historie
    # nicht nur den Namen - das ist gewollt, siehe DATENSCHUTZ_UND_TOM.md
    # ("pseudonymisiert erhalten") - sondern auch den Bezug zwischen den
    # Einträgen: sie stünden danach alle als "System / Unbekannt" da und ließen
    # sich nicht einmal mehr einander zuordnen. Die erhaltene ID wirkt als
    # Pseudonym; der Klartextname in den details-Texten wird bei der
    # Kontolöschung durch "gelöschter Nutzer <hash8>" ersetzt (F-32).
    user = db.relationship(
        'User',
        backref=db.backref('audit_logs', lazy=True, passive_deletes=True)
    )


class Bereich(db.Model):
    id       = db.Column(db.Integer, primary_key=True)
    name     = db.Column(db.String(100), nullable=False)
    # Wer hat diesen Bereich erstellt (Moderator oder Admin)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

    unterbereiche = db.relationship(
        'Unterbereich', backref='bereich', lazy=True, cascade="all, delete-orphan"
    )
    assigned_users = db.relationship(
        'User', secondary=user_bereiche,
        back_populates='assigned_bereiche', lazy='dynamic'
    )


class Unterbereich(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(100), nullable=False)
    bereich_id = db.Column(db.Integer, db.ForeignKey('bereich.id'), nullable=False)
    parent_id  = db.Column(db.Integer, db.ForeignKey('unterbereich.id'), nullable=True)
    
    gefahrstoffe = db.relationship('Gefahrstoff', backref='unterbereich', lazy=True)
    children = db.relationship(
        'Unterbereich', 
        backref=db.backref('parent', remote_side=[id]), 
        lazy=True, 
        cascade="all, delete-orphan"
    )

    def get_full_path(self):
        """Standortpfad als Klartext: "Bereich › Unterbereich › ...".

        Liefert bewusst kein HTML mehr (frueher "&rsaquo;"), sondern das
        Zeichen selbst. Damit brauchen die Vorlagen kein |safe mehr - das
        hatte HTML aus Bereichsnamen ungefiltert durchgelassen, und wo es
        fehlte, stand "&rsaquo;" woertlich auf der Seite.

        Vor dem Trenner steht ein geschuetztes Leerzeichen, damit er beim
        Umbruch nicht allein am Zeilenanfang landet.
        """
        parts = []
        current = self
        # Begrenzt wie standort_text(): ein Zyklus in den Daten darf nicht in
        # einer Endlosschleife enden.
        while current is not None and len(parts) < 20:
            parts.insert(0, current.name)
            current = current.parent
        trenner = ' › '      # geschuetztes Leerzeichen + "› " + Leerzeichen
        return self.bereich.name + trenner + trenner.join(parts)


class Gefahrstoff(db.Model):
    id                  = db.Column(db.Integer, primary_key=True)
    name                = db.Column(db.String(100), nullable=False)
    cas_nummer          = db.Column(db.String(20), nullable=True)
    eg_nummer           = db.Column(db.String(20), nullable=True)
    signalwort          = db.Column(db.String(10), nullable=True)
    piktogramme         = db.Column(db.String(100), nullable=True)
    gefahrenkategorien  = db.Column(db.String(500), nullable=True)
    h_saetze            = db.Column(db.String(200), nullable=True)
    p_saetze            = db.Column(db.String(300), nullable=True)
    lagerort            = db.Column(db.String(100), nullable=True)
    lagerklasse         = db.Column(db.String(10), nullable=True)
    menge               = db.Column(db.Float, nullable=True)
    mengeneinheit       = db.Column(db.String(10), nullable=True)
    datum_erfassung     = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    sdb_datum           = db.Column(db.Date, nullable=True)
    substitutionspruefung = db.Column(db.String(10), nullable=True)
    ersatzstoff         = db.Column(db.String(200), nullable=True)
    begruendung         = db.Column(db.String(500), nullable=True)
    # Wann die Substitutionsprüfung nach §7 GefStoffV zuletzt durchgeführt
    # wurde. Grundlage für die Frist in fristen_liste(). Ein gesetzliches
    # Wiederholungsintervall gibt es dafür nicht - siehe
    # SUBSTITUTION_FRIST_MONATE.
    substitution_geprueft_am = db.Column(db.Date, nullable=True)
    sicherheitsdatenblatt = db.Column(db.String(200), nullable=True)
    betriebsanweisung   = db.Column(db.String(200), nullable=True)
    gefaehrdungsbeurteilung = db.Column(db.String(200), nullable=True)
    # Individuell angepasste Betriebsanweisung: Texte als JSON ({feldname: html}),
    # die gewählten ISO-7010-Gebotszeichen als kommaseparierte Codes ("M004,M009")
    # und die Unterschrift als JSON ({"typ": "bild"|"name", "wert": ...}).
    ba_texte            = db.Column(db.Text, nullable=True)
    ba_gebotszeichen    = db.Column(db.String(100), nullable=True)
    ba_unterschrift     = db.Column(db.Text, nullable=True)
    is_deleted          = db.Column(db.Boolean, default=False)
    is_approved         = db.Column(db.Boolean, default=True)
    deleted_at          = db.Column(db.DateTime, nullable=True)
    last_inventur_datum = db.Column(db.DateTime, nullable=True)
    last_inventur_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    last_inventur_user  = db.relationship('User', foreign_keys=[last_inventur_user_id], lazy=True)
    unterbereich_id     = db.Column(db.Integer, db.ForeignKey('unterbereich.id'), nullable=True)
    user_id             = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

    def __repr__(self):
        return f'<Gefahrstoff {self.name}>'

    @property
    def trgs_warnings(self):
        """Zusammenlagerungsverbote dieses Stoffes (für die Detailseite).

        Für Listen gibt es trgs_warnungen_fuer(): Diese Eigenschaft lädt je
        Stoff den Lagerabschnitt und prüft paarweise - bei 1000 Stoffen ist
        das eine Abfrage und ein vollständiger Durchlauf je Zeile.
        """
        try:
            from trgs510 import check_zusammenlagerung
        except ImportError:
            return []

        warnings = []
        if not self.unterbereich_id or not self.lagerklasse:
            return warnings

        for other in self.unterbereich.gefahrstoffe:
            if other.id != self.id and other.lagerklasse and not getattr(other, 'is_deleted', False):
                allowed, msg = check_zusammenlagerung(self.lagerklasse, other.lagerklasse)
                if not allowed:
                    warnings.append(f"Konflikt mit {other.name} (LGK {other.lagerklasse}): {msg}")
        return warnings

# ─── Hilfsfunktionen ─────────────────────────────────────────────────────────

def trgs_warnungen_fuer(gefahrstoffe):
    """IDs aller Stoffe der Liste mit einem Zusammenlagerungsverbot.

    Dieselbe Regel wie Gefahrstoff.trgs_warnings, aber für die ganze Liste in
    einem Durchgang: Die Stoffe der betroffenen Lagerabschnitte kommen mit
    einer Abfrage, und geprüft wird je Abschnitt über die vorkommenden
    Lagerklassen statt über alle Paare von Stoffen. Bei 1000 Stoffen im selben
    Raum sind das rund 10 statt 1000 Abfragen und 24 statt einer Million
    Vergleiche.

    Die Paarregel bleibt exakt: Ein Stoff wird markiert, wenn im selben
    Lagerabschnitt ein anderer Stoff mit einer unverträglichen Lagerklasse
    steht. Stehen zwei Stoffe derselben unverträglichen Klasse zusammen, gilt
    das ebenfalls als Konflikt. "Auflagen" (Zahl 1-8 der Tabelle 12) ist keine
    Unverträglichkeit und erzeugt kein Verbotssymbol; diese Bedingungen zeigt
    die Seite /zusammenlagerung.
    """
    try:
        from trgs510 import check_zusammenlagerung
    except ImportError:
        return set()

    orte = {stoff.unterbereich_id for stoff in gefahrstoffe
            if stoff.unterbereich_id and stoff.lagerklasse}
    if not orte:
        return set()

    # Die Beziehung unterbereich.gefahrstoffe enthält auch Stoffe, die der
    # aktuelle Filter nicht zeigt; die Prüfung gilt dem Lagerabschnitt, nicht
    # der Ansicht. Deshalb wird hier bewusst nicht die übergebene Liste
    # verwendet.
    im_abschnitt = Gefahrstoff.query.filter(
        Gefahrstoff.is_deleted == False,
        Gefahrstoff.unterbereich_id.in_(orte)).all()

    je_ort = {}
    for stoff in im_abschnitt:
        if not stoff.lagerklasse:
            continue
        klasse = str(stoff.lagerklasse).strip().upper()
        je_ort.setdefault(stoff.unterbereich_id, {}).setdefault(
            klasse, []).append(stoff.id)

    warnungen = set()
    for klassen in je_ort.values():
        vorhanden = list(klassen)
        verboten = {(a, b): not check_zusammenlagerung(a, b)[0]
                    for a in vorhanden for b in vorhanden}
        for klasse, ids in klassen.items():
            trifft = any(
                verboten[(klasse, andere)]
                for andere in vorhanden
                if andere != klasse or len(klassen[andere]) > 1)
            if trifft:
                warnungen.update(ids)
    # Nur Stoffe der übergebenen Liste zurückgeben: Der Aufrufer markiert
    # Zeilen, die er anzeigt. Die Mitbewohner des Lagerabschnitts haben die
    # Prüfung beeinflusst, gehören aber nicht in das Ergebnis.
    return warnungen & {stoff.id for stoff in gefahrstoffe}

def log_audit_event(action, entity_type, entity_id, details="", user_id=None):
    """Schreibt einen Eintrag in die Systemhistorie.

    'user_id' überschreibt den handelnden Benutzer. Das ist für Ereignisse
    nötig, die vor dem Login passieren (Registrierung des ersten Admins): dort
    ist current_user anonym, und der Eintrag stünde sonst als
    "System / Unbekannt" in der Historie, obwohl der Zusammenhang bekannt ist.
    """
    try:
        if user_id is None:
            user_id = current_user.id if current_user.is_authenticated else None
        log_entry = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=json.dumps(details) if isinstance(details, dict) else details
        )
        db.session.add(log_entry)
        db.session.commit()
    except Exception as e:
        print(f"Failed to log audit event: {e}")


def _pseudonym(username):
    """Pseudonym eines Kontos fuer die Historie: "gelöschter Nutzer <hash8>"."""
    return ('gelöschter Nutzer '
            + hashlib.sha256(username.encode('utf-8')).hexdigest()[:8])


def _fruehere_benutzernamen(user_id, username):
    """Sammelt die frueheren Namen eines Kontos aus seinen Umbenennungen.

    Eine Umbenennung steht als 'Benutzername "alt" -> "neu"' in der Historie.
    Ohne diese Kette bliebe der alte Name nach der Loeschung stehen, obwohl
    nur noch der aktuelle bekannt ist. Die Eintraege sind ueber entity_id dem
    Konto zugeordnet, deshalb ist die Suche eindeutig.
    """
    namen = {username}
    eintraege = AuditLog.query.filter_by(
        entity_type='User', entity_id=user_id, action='USER_UPDATE').all()
    weitergesucht = True
    while weitergesucht:
        weitergesucht = False
        for eintrag in eintraege:
            for alt, neu in re.findall(
                    r'Benutzername "([^"]+)" -> "([^"]+)"',
                    eintrag.details or ''):
                if neu in namen and alt not in namen:
                    namen.add(alt)
                    weitergesucht = True
    return namen


def _pseudonymisiere_audit_eintraege(user_id, username):
    """Ersetzt den Klartextnamen eines geloeschten Kontos in der Historie.

    Die Eintraege bleiben als Nachweis erhalten, die Benutzer-ID ebenfalls
    (sie ordnet sie einander zu). Der Name steht aber in den details-Texten
    mehrerer USER_*-Ereignisse - auch im Loescheintrag selbst, den ein anderer
    Administrator schreibt (F-32). Er wird deshalb durch ein aus dem Namen
    abgeleitetes Pseudonym ersetzt. Ersetzt werden nur in Anfuehrungszeichen
    stehende Vorkommen, damit nicht versehentlich Teile anderer Texte
    getroffen werden.

    Fruehere Namen aus Umbenennungen (siehe _fruehere_benutzernamen) werden
    nur in den Eintraegen dieses Kontos ersetzt. Der aktuelle Name wird ueberall
    ersetzt: er ist zum Zeitpunkt der Loeschung eindeutig, waehrend ein alter,
    wieder freigegebener Name zu einem anderen Konto gehoeren kann.
    """
    if not username:
        return 0

    namen = _fruehere_benutzernamen(user_id, username)
    pseudonyme = {name: _pseudonym(name) for name in namen}
    geaendert = 0
    for eintrag in AuditLog.query.filter(AuditLog.details.isnot(None)).all():
        if not eintrag.details:
            continue
        if eintrag.entity_type == 'User' and eintrag.entity_id == user_id:
            zu_ersetzen = namen
        else:
            zu_ersetzen = {username}

        neu = eintrag.details
        for name in zu_ersetzen:
            neu = neu.replace(f'"{name}"', f'"{pseudonyme[name]}"')
        if neu != eintrag.details:
            eintrag.details = neu
            geaendert += 1

    if geaendert:
        db.session.commit()
    return geaendert


# ─── Betriebsanweisung: individuell angepasste Inhalte ───────────────────────
#
# Die editierbaren Bereiche auf ba_print.html werden als HTML gespeichert und im
# Template mit |safe ausgegeben. Deshalb läuft jeder Wert serverseitig durch eine
# Whitelist (Tags ja, Attribute nein), damit über contenteditable kein Markup wie
# <script>, style= oder onerror= in die Datenbank und von dort in den Browser
# eines Administrators gelangen kann.

BA_ALLOWED_TAGS = {
    'b', 'strong', 'i', 'em', 'u', 's', 'br', 'hr', 'p', 'div', 'span',
    'ul', 'ol', 'li', 'sub', 'sup', 'small', 'blockquote',
}
BA_MAX_FIELD_LEN = 20000

# Felder, die gespeichert werden. Arbeitsbereich, Stoffname und CAS stehen
# bewusst nicht dabei: die kommen live aus der Datenbank, ein gespeicherter
# Text würde eine spätere Umbenennung des Stoffs stillschweigend verdecken.
# Die Zwischenüberschriften ("Verschütten:", "Brand:" ...) bleiben Teil des
# Templates, damit nur echte Inhalte überschrieben werden.
BA_TEXT_FIELDS = (
    'ba_nummer',
    'ba_taetigkeit',
    'ba_h_saetze',
    'ba_schutzmassnahmen',
    'ba_verhalten_verschuetten',
    'ba_verhalten_brand',
    'ba_erste_hilfe_massnahme',
    'ba_erste_hilfe_kontakt',
    'ba_entsorgung',
)

# Unterschrift: entweder ein gezeichnetes PNG als Data-URL oder ein eingetippter
# Name. Beides landet im Ausdruck (als <img src> bzw. als Text), deshalb wird hier
# streng geprüft statt nur bereinigt.
BA_SIGNATUR_BILD_PRAEFIX = 'data:image/png;base64,'
BA_SIGNATUR_MAX_BILD = 300000      # Zeichen; ein Unterschrift-PNG liegt bei wenigen KB
BA_SIGNATUR_MAX_NAME = 80

# Auswählbare ISO-7010-Gebotszeichen als (Code, Bezeichnung). Die Codes müssen
# als static/symbols/<CODE>.svg vorhanden sein. Diese Liste ist die einzige
# Quelle für Auswahlliste, Bildtitel und die Prüfung der gespeicherten Werte.
#
# Die Bezeichnungen wurden gegen die tatsächliche Grafik der Dateien und die
# offizielle ISO-7010-Liste geprüft. Vier Einträge waren zuvor falsch
# beschriftet (M002, M003, M004, M024 trugen die Bedeutung anderer Zeichen).
# "Schutzhelm benutzen" und "Hautschutzcreme benutzen" waren die falschen
# Beschriftungen von M014 und M022; beide Zeichen sind seit 25.09.2026 mit
# belegter Herkunft vorhanden (siehe static/symbols/SOURCES.md) und tragen hier
# ihre offiziellen Bezeichnungen nach ASR A1.3 Anhang 1 / DGUV 211-041.
#
# M002 wurde am 25.09.2026 aus der Auswahl entfernt: es ist auf Wikimedia Commons
# die einzige Datei unter CC BY-SA 3.0 (alle übrigen sind gemeinfrei) und damit
# die einzige mit Namensnennungspflicht. Eine freiere Fassung dieses Motivs gibt
# es dort nicht, und M002 fehlt auch in ASR A1.3 Anhang 1. Einzelheiten in
# static/symbols/SOURCES.md.
#
# M024 ("Diesen Weg benutzen") wurde am selben Tag aus der Auswahl entfernt:
# das Zeichen ist fachlich für eine Gefahrstoff-Betriebsanweisung ohne Nutzen.
# Die Datei bleibt im Ordner (gemeinfrei, kein Lizenzgrund zu löschen), sie wird
# hier nur nicht mehr angeboten. Ein Wiederaufnehmen ist eine Zeile.
BA_GEBOTSZEICHEN = (
    ('M001', 'Allgemeines Gebotszeichen'),
    ('M003', 'Gehörschutz benutzen'),
    ('M004', 'Augenschutz benutzen'),
    ('M008', 'Fußschutz benutzen'),
    ('M009', 'Schutzhandschuhe benutzen'),
    ('M010', 'Schutzkleidung benutzen'),
    ('M011', 'Hände waschen'),
    ('M013', 'Gesichtsschutzschirm benutzen'),
    ('M014', 'Kopfschutz benutzen'),
    ('M017', 'Atemschutz benutzen'),
    ('M022', 'Hautschutzmittel benutzen'),
)
BA_GEBOTSZEICHEN_CODES = tuple(code for code, _ in BA_GEBOTSZEICHEN)
# Obergrenze für die Icon-Spalte auf A4. Empirisch ermittelt (Seite rendern, mit
# Chrome nach PDF drucken, Seiten zählen): mit sechs Zeichen passt die
# Betriebsanweisung auch bei 13 langen P-Sätzen noch auf eine Seite. Mehr wären
# unnötig, weil die Spalte nur 100 px breit ist.
BA_MAX_GEBOTSZEICHEN = 6


class _BASanitizer(HTMLParser):
    """Behält nur Tags aus BA_ALLOWED_TAGS und verwirft sämtliche Attribute."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._out = []
        self._open = []

    def handle_starttag(self, tag, attrs):
        if tag not in BA_ALLOWED_TAGS:
            return
        self._out.append(f"<{tag}>")
        if tag not in ('br', 'hr'):
            self._open.append(tag)

    def handle_startendtag(self, tag, attrs):
        if tag in BA_ALLOWED_TAGS:
            self._out.append(f"<{tag}>")

    def handle_endtag(self, tag):
        if tag not in BA_ALLOWED_TAGS or tag not in self._open:
            return
        # Zwischenliegende Tags mitschließen, damit das Ergebnis wohlgeformt bleibt.
        while self._open:
            offen = self._open.pop()
            self._out.append(f"</{offen}>")
            if offen == tag:
                break

    def handle_data(self, data):
        self._out.append(escape(data))

    def result(self):
        while self._open:
            self._out.append(f"</{self._open.pop()}>")
        return ''.join(self._out)


def sanitize_ba_html(raw):
    if not raw:
        return ''
    parser = _BASanitizer()
    try:
        parser.feed(raw[:BA_MAX_FIELD_LEN])
        parser.close()
    except Exception as e:
        print(f"BA-Text konnte nicht bereinigt werden: {e}")
        return ''
    return parser.result()


def load_ba_texte(stoff):
    """Liefert die gespeicherten BA-Texte, auf bekannte Felder begrenzt und bereinigt."""
    try:
        data = json.loads(stoff.ba_texte) if stoff.ba_texte else {}
    except (ValueError, TypeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    return {f: sanitize_ba_html(data.get(f)) for f in BA_TEXT_FIELDS if data.get(f)}


def load_ba_gebotszeichen(stoff):
    """Liefert die gespeicherten Gebotszeichen-Codes in Reihenfolge der Auswahlliste."""
    gespeichert = [c.strip() for c in (stoff.ba_gebotszeichen or '').split(',')]
    return [c for c in BA_GEBOTSZEICHEN_CODES if c in gespeichert][:BA_MAX_GEBOTSZEICHEN]


def sanitize_ba_unterschrift(raw):
    """Prüft die Unterschrift und liefert JSON zum Speichern - oder None.

    Erlaubt sind genau zwei Formen: ein PNG als Data-URL ("gezeichnet") oder ein
    reiner Name. Alles andere wird verworfen. Der Wert landet im Ausdruck als
    <img src> beziehungsweise als Text, hier darf also nichts Beliebiges durch.
    """
    if not raw:
        return None
    try:
        daten = json.loads(raw)
    except (ValueError, TypeError):
        return None
    if not isinstance(daten, dict):
        return None

    typ = daten.get('typ')
    wert = daten.get('wert')
    if not isinstance(wert, str):
        return None

    if typ == 'bild':
        if not wert.startswith(BA_SIGNATUR_BILD_PRAEFIX):
            return None
        nutzlast = re.sub(r'\s+', '', wert[len(BA_SIGNATUR_BILD_PRAEFIX):])
        if not nutzlast or len(nutzlast) > BA_SIGNATUR_MAX_BILD:
            return None
        if not re.fullmatch(r'[A-Za-z0-9+/=]+', nutzlast):
            return None
        # Nicht nur das Präfix prüfen: der Wert wird als <img src> in die
        # Betriebsanweisung eingebettet. Was sich nicht als PNG lesen lässt, wird
        # abgelehnt - sonst stünde später ein kaputtes Bild im Ausdruck.
        try:
            from PIL import Image
            rohdaten = base64.b64decode(nutzlast, validate=True)
            pruefbild = Image.open(BytesIO(rohdaten))
            if (pruefbild.format or '').upper() != 'PNG':
                return None
            pruefbild.verify()
        except Exception:
            return None
        return json.dumps({'typ': 'bild', 'wert': BA_SIGNATUR_BILD_PRAEFIX + nutzlast},
                          ensure_ascii=False)

    if typ == 'name':
        name = ' '.join(wert.split())[:BA_SIGNATUR_MAX_NAME]
        if not name:
            return None
        return json.dumps({'typ': 'name', 'wert': name}, ensure_ascii=False)

    return None


def load_ba_unterschrift(stoff):
    """Liefert {'typ': ..., 'wert': ...} der gespeicherten Unterschrift oder {}."""
    geprueft = sanitize_ba_unterschrift(stoff.ba_unterschrift)
    if not geprueft:
        return {}
    try:
        return json.loads(geprueft)
    except (ValueError, TypeError):
        return {}



def get_accessible_bereiche():
    """Gibt die Bereiche zurück, auf die der aktuelle Benutzer Zugriff hat."""
    if current_user.is_admin:
        return Bereich.query.order_by(Bereich.name).all()
    elif current_user.role == 'moderator':
        owned = Bereich.query.filter_by(owner_id=current_user.id).all()
        assigned = current_user.assigned_bereiche.all()
        all_b = list({b.id: b for b in owned + assigned}.values())
        all_b.sort(key=lambda x: x.name)
        return all_b
    else:
        return current_user.assigned_bereiche.order_by(Bereich.name).all()


def standort_gruppen_fuer_auswahl():
    """Alle Unterbereiche der sichtbaren Bereiche, nach Bereich gruppiert.

    Rückgabe: (gruppen, ids). 'gruppen' ist eine Liste aus
    {'bereich', 'standorte'} für die <optgroup>-Auswahl; 'ids' ist die Menge
    der erlaubten Unterbereich-IDs. Dieselbe Berechtigungsgrenze wie
    get_gefahrstoff_query() und darf_unterbereich().
    """
    bereiche = get_accessible_bereiche()
    gruppen = []
    ids = set()
    for bereich in bereiche:
        staende = (Unterbereich.query
                   .filter_by(bereich_id=bereich.id)
                   .order_by(Unterbereich.name).all())
        if staende:
            gruppen.append({'bereich': bereich, 'standorte': staende})
            ids.update(u.id for u in staende)
    return gruppen, ids


def is_cmr_stoff(h_saetze):
    if not h_saetze:
        return False
    cmr_codes = ['H350', 'H350i', 'H351', 'H340', 'H341', 'H360', 'H360F', 'H360D', 'H360FD', 'H360Fd', 'H360Df', 'H361', 'H361f', 'H361d', 'H361fd', 'H362']
    return any(code in h_saetze for code in cmr_codes)

def get_gefahrstoff_query():
    """Gibt eine gefilterte Query für Gefahrstoffe zurück.

    Nicht freigegebene Stoffe (CMR, is_approved False) sieht, wer sie
    freigeben kann - Administrator und Moderator. Für alle anderen bleiben sie
    bis zur Freigabe unsichtbar (so steht es auch in der Meldung beim Anlegen).
    Vorher filterte die Query is_approved für JEDEN weg, auch für den
    Administrator: der Link aus der Freigabeliste lief dadurch in "Keine
    Berechtigung, diesen Gefahrstoff anzusehen".
    """
    base_query = Gefahrstoff.query.filter(Gefahrstoff.is_deleted == False)

    if current_user.is_admin:
        return base_query

    if current_user.role == 'moderator':
        owned_ids   = [b.id for b in Bereich.query.filter_by(owner_id=current_user.id).all()]
        assigned_ids = [b.id for b in current_user.assigned_bereiche.all()]
        all_ids     = list(set(owned_ids + assigned_ids))
        sub_ids     = [u.id for u in Unterbereich.query.filter(Unterbereich.bereich_id.in_(all_ids)).all()]
        return base_query.filter(
            db.or_(
                Gefahrstoff.unterbereich_id.in_(sub_ids),
                db.and_(Gefahrstoff.unterbereich_id.is_(None), Gefahrstoff.user_id == current_user.id)
            )
        )

    # Regulärer Benutzer: nicht freigegebene Stoffe bleiben unsichtbar.
    base_query = base_query.filter(Gefahrstoff.is_approved == True)
    assigned_ids = [b.id for b in current_user.assigned_bereiche.all()]
    sub_ids      = [u.id for u in Unterbereich.query.filter(Unterbereich.bereich_id.in_(assigned_ids)).all()]
    return base_query.filter(
        db.or_(
            Gefahrstoff.unterbereich_id.in_(sub_ids),
            Gefahrstoff.user_id == current_user.id
        )
    )


def can_edit_gefahrstoff(stoff):
    """Prüft, ob der aktuelle Benutzer den Gefahrstoff bearbeiten darf."""
    if not current_user.can_write:
        return False

    if current_user.is_admin:
        return True

    # Ein noch nicht freigegebener Stoff ist fuer normale Benutzer auch auf
    # /view unsichtbar (get_gefahrstoff_query). Diese Pruefung fehlte hier:
    # ueber /edit/<id> liess sich ein wartender CMR-Stoff lesen, bearbeiten,
    # verschieben, kopieren und loeschen. Freigeben duerfen nur die Rollen,
    # die auch /approve bedienen - deshalb gilt die Schranke nicht fuer
    # Moderatoren.
    if current_user.role != 'moderator' and not stoff.is_approved:
        return False

    if stoff.unterbereich_id:
        if current_user.role == 'moderator' and stoff.unterbereich.bereich.owner_id == current_user.id:
            return True
        return stoff.unterbereich.bereich in current_user.assigned_bereiche.all()
        
    return stoff.user_id == current_user.id


def can_manage_bereich(bereich):
    """Prüft, ob der aktuelle Benutzer diesen Bereich verwalten darf.

    Verwalten heisst anlegen, umbenennen und loeschen. Ein Moderator, dem
    ein Bereich nur zugewiesen ist, darf dort Stoffe bearbeiten (siehe
    can_edit_gefahrstoff), aber nicht den Bereich selbst verwalten. Sonst
    konnte er einen fremden Bereich samt Unterbereichen loeschen; die
    Gefahrstoffe verlieren dabei ihren Standort. Dafuer ist der Besitzer
    (owner_id) oder ein Administrator zustaendig.
    """
    if not current_user.can_write:
        return False

    if current_user.is_admin:
        return True
    if current_user.role == 'moderator':
        return bereich.owner_id == current_user.id
    return False


def is_last_admin(user):
    """True, wenn 'user' Administrator ist und kein weiterer Administrator existiert.

    Die Benutzerverwaltung schützte den "Haupt-Admin" bisher nur über den
    Benutzernamen 'admin'. Das greift zu kurz: der erste Administrator entsteht
    über /register mit frei gewähltem Namen, und /register ist danach
    deaktiviert (`User.query.count() > 0`). Wird der letzte Administrator
    degradiert oder gelöscht, kommt ohne Eingriff in die Datenbank niemand mehr
    in die Verwaltung. Diese Prüfung hängt deshalb an der Rolle, nicht am Namen.
    """
    if user.role != 'admin':
        return False
    return User.query.filter(User.role == 'admin', User.id != user.id).count() == 0


def standort_text(unterbereich_id):
    """Standort als Klartext für die Systemhistorie: "Bereich / Unterbereich".

    Bewusst nicht Unterbereich.get_full_path(): das liefert HTML-Entities
    (&rsaquo;) und ist für die Anzeige im Template gedacht, nicht für ein Log.
    Verschachtelte Unterbereiche werden wie dort über die Elternkette benannt
    ("Labor A / Regal 1 / Schrank 2"), sonst wäre ein Eintrag nicht eindeutig.

    Die Funktion verträgt auch None und IDs, zu denen es keinen Unterbereich
    mehr gibt - beim Protokollieren ist das der Normalfall.
    """
    if not unterbereich_id:
        return 'ohne Standort'
    unterbereich = db.session.get(Unterbereich, unterbereich_id)
    if not unterbereich:
        return f'Unbekannter Standort (ID {unterbereich_id})'

    teile = [unterbereich.name]
    eltern = unterbereich.parent
    # Die Schleife ist begrenzt, damit ein Zyklus in den Daten nicht in einer
    # Endlosschleife endet. get_full_path() im Modell hat diesen Schutz nicht.
    while eltern is not None and len(teile) < 20:
        teile.insert(0, eltern.name)
        eltern = eltern.parent
    return f'{unterbereich.bereich.name} / {" / ".join(teile)}'


def ziel_standort_pruefen(raw_wert, bereiche):
    """Prüft einen Ziel-Standort aus einem Formular.

    Rückgabe: (ziel_id, fehlermeldung). 'ziel_id' ist None, wenn kein Standort
    gewählt wurde - das bedeutet "ohne Standort" und ist zulässig.
    'fehlermeldung' ist gesetzt, wenn das Ziel abgelehnt wird.

    Gebraucht von /add, /edit, /move und /copy. Geprüft wird dreierlei: der Wert
    muss eine Zahl sein, es muss einen Unterbereich dazu geben, und dessen
    Bereich muss für den Benutzer zugänglich sein. Der dritte Punkt war schon
    vorher überall vorhanden, die ersten beiden fehlten - eine ID ohne
    zugehörigen Unterbereich wurde übernommen (SQLite erzwingt die
    Fremdschlüssel nicht), ein nicht numerischer Wert still verworfen.
    """
    if not raw_wert or not str(raw_wert).strip():
        return None, None

    try:
        ziel_id = int(raw_wert)
    except (ValueError, TypeError):
        return None, 'Ungültiger Ziel-Standort.'

    ziel = db.session.get(Unterbereich, ziel_id)
    if not ziel:
        return None, 'Der gewählte Ziel-Standort existiert nicht.'
    if ziel.bereich.id not in [b.id for b in bereiche]:
        return None, 'Kein Zugriff auf diesen Ziel-Standort.'
    return ziel_id, None

# ─── Fristen ─────────────────────────────────────────────────────────────────
#
# Fälligkeiten werden aus vorhandenen Daten abgeleitet, nicht gespeichert:
#   SDB       -> sdb_datum + SDB_FRIST_JAHRE
#   Inventur  -> jüngstes last_inventur_datum eines Standorts + INVENTUR_FRIST_MONATE
# "Erledigt" ist damit jeweils eine vorhandene Aktion (SDB-Datum eintragen bzw.
# Schnell-Inventur durchführen) - es braucht keine eigene Tabelle und keine
# Migration.
#
# Die Schwellen standen vorher zweimal mit unterschiedlichen Zahlen im Code:
# index() rechnete für die Kachel "Veraltete SDBs" mit >= 3 Jahren,
# sicherheitsdatenblaetter.html rechnete dieselbe Regel mit drei Stufen im
# Template nach. Hier stehen sie einmal.

SDB_FRIST_JAHRE       = 3   # ab hier: SDB aktualisieren
SDB_DRINGEND_JAHRE    = 5   # ab hier: dringend
INVENTUR_FRIST_MONATE = 12

# Für die Substitutionsprüfung nach §7 GefStoffV gibt es KEIN gesetzliches
# Wiederholungsintervall. Die Vorschrift verlangt die Prüfung und ihre
# Dokumentation, TRGS 600 beschreibt das Vorgehen; wiederholt wird sie bei
# neuen Erkenntnissen, nicht nach festen Jahren. Dieser Wert ist deshalb eine
# interne Konvention des Betriebs und keine Vorschrift - hier in einer Zeile
# änderbar. Der Fall "nie geprüft" wird unabhängig davon immer ausgewiesen.
SUBSTITUTION_FRIST_MONATE = 24

# Reihenfolge in der Liste: kleiner = dringlicher. Der Schlüssel ist
# (Kategorie, Stufe), nicht die Stufe allein - "fehlt" bedeutet bei SDB etwas
# anderes als bei der Substitutionsprüfung, und ein fehlendes
# Sicherheitsdatenblatt wiegt schwerer als eine nicht dokumentierte Prüfung.
FRISTEN_RANG = {
    ('SDB', 'fehlt'):               0,
    ('SDB', 'dringend'):            1,
    ('SDB', 'ohne_datum'):          2,
    ('SDB', 'pruefen'):             3,
    ('Substitution', 'fehlt'):      4,
    ('Substitution', 'ohne_datum'): 5,
    ('Substitution', 'faellig'):    6,
    ('Inventur', 'inventur'):       7,
}


def _datum_aus_formular(wert):
    """Datum aus einem Formularfeld ('YYYY-MM-DD') oder None.

    Wirft ValueError bei einem nicht leeren, aber unlesbaren Wert. Ein Browser
    liefert bei type="date" nichts anderes - die Prüfung ist für selbst gebaute
    Requests. Ein stillschweigend verworfenes Datum wäre schlimmer als eine
    Meldung, deshalb entscheidet der Aufrufer, ob er den Fehler anzeigt.
    """
    if not wert:
        return None
    return datetime.strptime(wert, '%Y-%m-%d').date()


def _lagerklasse_aus_formular(wert):
    """Normalisiert die Lagerklasse; Rückgabe (klasse, fehlermeldung).

    Ein leeres Feld bleibt leer (die Lagerklasse ist optional). Eine
    unvollständige Angabe wie "8" wird abgelehnt: Sie ließe sich keiner Zeile
    der Zusammenlagerungstabelle eindeutig zuordnen. Früher galt ein
    unbekannter Wert in der Prüfung als "erlaubt" - ein stilles "alles in
    Ordnung".
    """
    roh = (wert or '').strip()
    if not roh:
        return None, None
    klasse = trgs510.normalisiere_lgk(roh)
    if klasse is None:
        return None, (f'Ungültige Lagerklasse „{roh}“. Bitte die vollständige '
                      'Klasse nach TRGS 510 angeben – z. B. „8A“ oder „8B“ '
                      'statt „8“. Erlaubt sind: 1, 2A, 2B, 3, 4.1A, 4.1B, '
                      '4.2, 4.3, 5.1A, 5.1B, 5.1C, 5.2, 6.1A–6.1D, 6.2, 7, '
                      '8A, 8B, 10, 11, 12, 13.')
    return klasse, None


def _plus_jahre(datum, jahre):
    """Datum um Jahre verschieben. Der 29.02. wird auf den 28. gelegt."""
    try:
        return datum.replace(year=datum.year + jahre)
    except ValueError:
        return datum.replace(year=datum.year + jahre, day=28)


def _plus_monate(datum, monate):
    """Datum um Monate verschieben, Tag auf den Monatsletzten begrenzt."""
    monat_index = datum.month - 1 + monate
    jahr = datum.year + monat_index // 12
    monat = monat_index % 12 + 1
    tag = min(datum.day, calendar.monthrange(jahr, monat)[1])
    return datum.replace(year=jahr, month=monat, day=tag)


def sdb_status(stoff, heute):
    """Friststatus des Sicherheitsdatenblatts eines Gefahrstoffs.

    Rückgabe: (stufe, faellig_seit) mit stufe aus
      'fehlt'      - kein Sicherheitsdatenblatt hinterlegt
      'ohne_datum' - Dokument vorhanden, aber kein Datum erfasst
      'dringend'   - älter als SDB_DRINGEND_JAHRE
      'pruefen'    - älter als SDB_FRIST_JAHRE
      'ok'         - aktuell
    'faellig_seit' ist der Beginn der Frist (None bei 'fehlt'/'ohne_datum') und
    dient der Anzeige "überfällig seit".

    Die beiden Fehlfälle sind neu: bisher fielen Stoffe ohne Dokument durch
    beide vorhandenen Prüfungen, weil die SDB-Seite auf
    sicherheitsdatenblatt.isnot(None) filtert.
    """
    if not stoff.sicherheitsdatenblatt:
        return 'fehlt', None
    if not stoff.sdb_datum:
        return 'ohne_datum', None

    frist = _plus_jahre(stoff.sdb_datum, SDB_FRIST_JAHRE)
    if heute < frist:
        return 'ok', None
    if heute >= _plus_jahre(stoff.sdb_datum, SDB_DRINGEND_JAHRE):
        return 'dringend', frist
    return 'pruefen', frist


def substitution_status(stoff, heute):
    """Friststatus der Substitutionsprüfung nach §7 GefStoffV.

    Rückgabe: (stufe, faellig_seit) mit stufe aus
      'fehlt'      - keine Prüfung dokumentiert
      'ohne_datum' - Prüfung vermerkt, aber kein Datum erfasst
      'faellig'    - letzte Prüfung älter als SUBSTITUTION_FRIST_MONATE
      'ok'         - innerhalb der Frist

    'fehlt' und 'ohne_datum' sind bewusst getrennt: ob eine Prüfung
    stattgefunden hat, sagt das Feld substitutionspruefung ('ja'/'nein'),
    wann sie war, sagt das Datum. Fehlt nur das Datum, ist die Prüfung
    dokumentiert und es fehlt eine Angabe - das ist etwas anderes als eine
    Prüfung, die nie stattgefunden hat.
    """
    if not stoff.substitutionspruefung:
        return 'fehlt', None
    if not stoff.substitution_geprueft_am:
        return 'ohne_datum', None

    frist = _plus_monate(stoff.substitution_geprueft_am, SUBSTITUTION_FRIST_MONATE)
    if heute < frist:
        return 'ok', None
    return 'faellig', frist


def fristen_liste(heute=None):
    """Alle offenen Fristen im Zugriffsbereich des angemeldeten Benutzers.

    Nutzt get_gefahrstoff_query(), damit die vorhandene Bereichs-Isolation gilt
    und kein zweites Rechtemodell entsteht. Dringlichste zuerst.
    'aktion_link' ist nur für schreibberechtigte Rollen gesetzt.
    """
    if heute is None:
        heute = datetime.utcnow().date()

    eintraege = []
    stoffe = get_gefahrstoff_query().order_by(Gefahrstoff.name).all()

    # standort_text() lädt den Unterbereich über die Sitzung. Die Sitzung hält
    # Objekte nur schwach fest: Ohne eigenen Zwischenspeicher wird derselbe
    # Unterbereich je Stoff erneut abgefragt (bei 1000 Stoffen 1000 Abfragen
    # für zehn Standorte). Der Cache gilt nur für diesen Aufruf.
    ort_texte = {}

    def ort_text(unterbereich_id):
        if unterbereich_id not in ort_texte:
            ort_texte[unterbereich_id] = standort_text(unterbereich_id)
        return ort_texte[unterbereich_id]

    for stoff in stoffe:
        stufe, faellig_seit = sdb_status(stoff, heute)
        if stufe == 'ok':
            continue
        eintraege.append({
            'kategorie': 'SDB',
            'stufe': stufe,
            'objekt': stoff.name,
            'objekt_link': url_for('view_stoff', id=stoff.id),
            'ort': ort_text(stoff.unterbereich_id),
            'faellig_seit': faellig_seit,
            'tage_ueberfaellig': (heute - faellig_seit).days if faellig_seit else None,
            'aktion_link': url_for('edit_stoff', id=stoff.id) if current_user.can_write else None,
            'aktion_text': 'SDB-Datum eintragen',
        })

    # Substitutionsprüfung (§7 GefStoffV). Getrennt von der SDB-Schleife, weil
    # beide unabhängige Fristen am selben Stoff sind - ein Stoff kann ein
    # aktuelles Sicherheitsdatenblatt haben und trotzdem nie geprüft sein.
    #
    # "fehlt" (noch nie geprüft) erscheint bewusst NICHT als Zeile: bei einem
    # gewachsenen Verzeichnis wäre das jeder Stoff auf einmal und die Liste
    # damit als Arbeitsliste unbrauchbar. Der Zustand wird im Kopfbereich als
    # Zahl ausgewiesen (substitution_ohne_pruefung), damit die Lücke sichtbar
    # bleibt. Die Zustände mit konkretem Handlungsbedarf - Prüfdatum fehlt,
    # Prüfung überfällig - bleiben Zeilen.
    for stoff in stoffe:
        stufe, faellig_seit = substitution_status(stoff, heute)
        if stufe in ('ok', 'fehlt'):
            continue
        eintraege.append({
            'kategorie': 'Substitution',
            'stufe': stufe,
            'objekt': stoff.name,
            'objekt_link': url_for('view_stoff', id=stoff.id),
            'ort': ort_text(stoff.unterbereich_id),
            'faellig_seit': faellig_seit,
            'tage_ueberfaellig': (heute - faellig_seit).days if faellig_seit else None,
            'aktion_link': url_for('edit_stoff', id=stoff.id) if current_user.can_write else None,
            'aktion_text': 'Prüfung dokumentieren',
        })

    # Inventur: das Datum hängt am Stoff, nicht am Standort. Ein Standort gilt
    # als fällig, wenn sein jüngstes Inventurdatum zu alt ist - oder wenn dort
    # noch nie inventarisiert wurde.
    je_standort = {}
    for stoff in stoffe:
        if stoff.unterbereich_id:
            je_standort.setdefault(stoff.unterbereich_id, []).append(stoff)

    for unterbereich_id in sorted(je_standort):
        stoffe_dort = je_standort[unterbereich_id]
        juengste = max((s.last_inventur_datum for s in stoffe_dort if s.last_inventur_datum),
                       default=None)
        faellig_seit = _plus_monate(juengste.date(), INVENTUR_FRIST_MONATE) if juengste else None
        if faellig_seit and heute < faellig_seit:
            continue
        eintraege.append({
            'kategorie': 'Inventur',
            'stufe': 'inventur',
            'objekt': ort_text(unterbereich_id),
            'objekt_link': url_for('standort', unterbereich_id=unterbereich_id),
            'ort': f'{len(stoffe_dort)} Gefahrstoff(e)',
            'faellig_seit': faellig_seit,
            'tage_ueberfaellig': (heute - faellig_seit).days if faellig_seit else None,
            'aktion_link': (url_for('location_inventur', id=unterbereich_id)
                            if current_user.can_write else None),
            'aktion_text': 'Inventur starten',
        })

    # Dringlichste zuerst. Einträge ohne Fälligkeitsdatum (kein SDB hinterlegt,
    # noch nie inventarisiert) stehen innerhalb ihrer Gruppe vorn - dort ist am
    # wenigsten bekannt, also am ehesten etwas zu tun.
    eintraege.sort(key=lambda e: (
        FRISTEN_RANG.get((e['kategorie'], e['stufe']), 9),
        0 if e['tage_ueberfaellig'] is None else 1,
        -(e['tage_ueberfaellig'] or 0),
        e['objekt'],
    ))
    return eintraege


def substitution_ohne_pruefung(heute=None):
    """Anzahl der Gefahrstoffe ohne dokumentierte Substitutionsprüfung.

    Diese Stoffe erscheinen nicht als Zeilen in der Fristenliste (siehe
    fristen_liste), die Zahl steht aber im Kopfbereich von /fristen. Ohne sie
    wäre die Lücke unsichtbar - §7 GefStoffV verlangt die Prüfung für jeden
    Gefahrstoff, nicht nur für die, deren Prüfung veraltet ist.
    """
    if heute is None:
        heute = datetime.utcnow().date()
    return sum(1 for stoff in get_gefahrstoff_query().all()
               if substitution_status(stoff, heute)[0] == 'fehlt')


def fristen_alle():
    """fristen_liste() einmal pro Request, zwischengespeichert in g.

    Der Zähler in der Navigation braucht bei jedem Seitenaufbau eine Zahl, die
    Liste selbst nur auf /fristen. Beides kommt aus derselben Berechnung - sonst
    stünden Zähler und Liste irgendwann auseinander, und genau das war der
    Ausgangsfehler (Kachel und SDB-Seite rechneten verschieden).
    """
    if not hasattr(g, '_fristen'):
        g._fristen = fristen_liste()
    return g._fristen


# ─── Mengenschwellen (TRGS 510) ──────────────────────────────────────────────
#
# Prüft je Lagerabschnitt, ob die gelagerten Mengen die Kleinmengen der
# TRGS 510 überschreiten. Die Regeln und Zahlen stehen in mengenschwellen.py;
# hier wird nur der Zugriffsbereich der App darauf abgebildet, damit dieselbe
# Bereichs-Isolation gilt wie in allen anderen Listen. Die Bezugsebene ist der
# Unterbereich des Standortbaums - dieselbe Ebene, auf der auch die
# Zusammenlagerung in trgs510.py prüft.

def mengenschwellen_liste():
    """Mengenschwellen-Überschreitungen im Zugriffsbereich als Arbeitsliste.

    Nutzt get_gefahrstoff_query() (kein zweites Rechtemodell) und ergänzt die
    Befunde aus mengenschwellen.alle_befunde() um Ort, Link und Handlungsziel.
    """
    stoffe = get_gefahrstoff_query().order_by(Gefahrstoff.name).all()
    eintraege = []
    # Je Lagerabschnitt kann es mehrere Befunde geben; ohne Cache würde der
    # Standort dafür jedes Mal neu geladen (siehe fristen_liste()).
    ort_texte = {}
    for befund in mengenschwellen.alle_befunde(stoffe):
        ub_id = befund['unterbereich_id']
        if ub_id not in ort_texte:
            ort_texte[ub_id] = standort_text(ub_id)
        eintraege.append({
            'unterbereich_id': ub_id,
            'objekt': ort_texte[ub_id],
            'objekt_link': url_for('standort', unterbereich_id=ub_id),
            'bezeichnung': befund['bezeichnung'],
            'status': befund['status'],
            'summe_kg': befund['summe_kg'],
            'kleinmenge_kg': befund['kleinmenge_kg'],
            'zusatz_ab_kg': befund['zusatz_ab_kg'],
            'ueberschreitung_kg': befund['ueberschreitung_kg'],
            'stoffnamen': befund['stoffnamen'],
            'ohne_menge': befund.get('ohne_menge', []),
            'hinweis': befund.get('hinweis'),
            'quelle': befund['quelle'],
            'massnahmen_gruppen': befund.get('massnahmen_gruppen', ()),
        })
    return eintraege


def mengenschwellen_alle():
    """mengenschwellen_liste() einmal pro Request, zwischengespeichert in g.

    Wie bei den Fristen: Zähler in der Navigation und Liste auf der Seite
    kommen aus derselben Berechnung, damit sie nicht auseinanderlaufen.
    """
    if not hasattr(g, '_mengenschwellen'):
        g._mengenschwellen = mengenschwellen_liste()
    return g._mengenschwellen


def mengenschwellen_fuer_unterbereich(unterbereich_id):
    """Mengenschwellen-Befunde eines Lagerabschnitts - für die Stoff-Detailseite.

    Bewusst ohne get_gefahrstoff_query(): der Aufrufer hat bereits geprüft, dass
    der Benutzer den Stoff sehen darf, und der Befund zeigt nur, was im selben
    Abschnitt liegt.
    """
    if not unterbereich_id:
        return []
    unterbereich = db.session.get(Unterbereich, unterbereich_id)
    if not unterbereich:
        return []
    stoffe = [s for s in unterbereich.gefahrstoffe if not getattr(s, 'is_deleted', False)]
    return mengenschwellen.pruefe_unterbereich(stoffe)


def mengenschwellen_befunde_fuer_stoff(stoff):
    """Befunde des Lagerabschnitts, an denen dieser Stoff beteiligt ist.

    Ein Befund, der nur andere Stoffe desselben Abschnitts betrifft, gehört
    nicht auf die Seite dieses Stoffes - sonst stünde bei jedem Stoff im Schrank
    dieselbe Warnung. Die Gesamtmenge des Abschnitts wird aber immer gezeigt,
    weil sie alle Stoffe betrifft.
    """
    befunde = mengenschwellen_fuer_unterbereich(getattr(stoff, 'unterbereich_id', None))
    return [b for b in befunde
            if stoff.name in b['stoffnamen'] or b['status'] == 'gesamt']


def mengenschwellen_befund_text(befund):
    """Ein Befund als Satz für Meldungen (Flash) und Vorschau."""
    if befund['status'] == 'zusatz':
        return (f"{befund['bezeichnung']}: {befund['summe_kg']:.1f} kg im "
                f"Lagerabschnitt - zusätzliche Schutzmaßnahmen ab "
                f"{befund['zusatz_ab_kg']:.0f} kg sind erreicht.")
    if befund['status'] == 'gesamt':
        return (f"Gesamtmenge im Lagerabschnitt: {befund['summe_kg']:.1f} kg - "
                f"über der Grenze von {befund['kleinmenge_kg']:.0f} kg für alle "
                f"Kleinmengen zusammen.")
    return (f"{befund['bezeichnung']}: {befund['summe_kg']:.1f} kg im "
            f"Lagerabschnitt - Kleinmenge {befund['kleinmenge_kg']:.1f} kg "
            f"überschritten, Lagerung nur noch im Lager zulässig.")


def mengenschwellen_warnung_nach_speichern(stoff):
    """Warnt nach dem Speichern, wenn der Lagerabschnitt eine Mengenschwelle
    nach TRGS 510 überschreitet - blockiert aber nichts.

    Der Hinweis kommt zusätzlich zur Prüfseite: Wer gerade eine Menge einträgt,
    soll die Folge sofort sehen und nicht erst beim nächsten Blick in die
    Übersicht. Ein Fehler in der Prüfung darf das Speichern nicht stören.
    """
    try:
        for befund in mengenschwellen_befunde_fuer_stoff(stoff):
            flash('Mengenschwelle (TRGS 510): ' + mengenschwellen_befund_text(befund),
                  'warning')
    except Exception as e:
        print(f"Mengenschwellen-Prüfung nach dem Speichern fehlgeschlagen: {e}")


@app.route('/api/mengenschwellen_vorschau')
@login_required
def api_mengenschwellen_vorschau():
    """Live-Vorschau der Mengenschwellen für das Gefahrstoff-Formular.

    Nimmt die noch nicht gespeicherten Formularwerte entgegen und prüft sie
    zusammen mit den bereits im Lagerabschnitt liegenden Stoffen (beim
    Bearbeiten ohne den bearbeiteten Stoff selbst). Blockiert nichts - liefert
    nur Hinweise für das Formular. Ein Fehler darf die Seite nicht stören,
    deshalb immer eine Antwort mit 'hinweise'.
    """
    leer = jsonify({'hinweise': []})
    if not current_user.can_write:
        return leer

    try:
        unterbereich_id = int(request.args.get('unterbereich_id') or 0)
    except (TypeError, ValueError):
        return leer
    unterbereich = db.session.get(Unterbereich, unterbereich_id) if unterbereich_id else None
    if not unterbereich:
        return leer

    # Zugriffsprüfung wie überall sonst: nur Bereiche, die der Benutzer sehen darf.
    if not current_user.is_admin:
        if unterbereich.bereich_id not in {b.id for b in get_accessible_bereiche()}:
            return leer

    # Beim Bearbeiten den Stoff selbst ausschließen - sonst zählte seine alte
    # Menge zusätzlich zu der gerade eingetragenen.
    try:
        ausschluss_id = int(request.args.get('stoff_id') or 0)
    except (TypeError, ValueError):
        ausschluss_id = 0

    bestand = [s for s in unterbereich.gefahrstoffe
               if not getattr(s, 'is_deleted', False) and s.id != ausschluss_id]

    entwurf = SimpleNamespace(
        name=request.args.get('name') or '(neuer Stoff)',
        menge=request.args.get('menge') or None,
        mengeneinheit=request.args.get('mengeneinheit'),
        h_saetze=request.args.get('h_saetze'),
        lagerklasse=request.args.get('lagerklasse'),
        unterbereich_id=unterbereich_id,
        is_deleted=False,
    )

    befunde = mengenschwellen.pruefe_unterbereich(bestand + [entwurf])
    hinweise = [mengenschwellen_befund_text(b) for b in befunde
                if entwurf.name in b['stoffnamen'] or b['status'] == 'gesamt']
    return jsonify({'hinweise': hinweise})


# ─── Auth ────────────────────────────────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Erster Benutzer wird als Admin registriert, danach ist die Registrierung deaktiviert."""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if User.query.count() > 0:
        flash('Die Registrierung ist deaktiviert. Bitte wende dich an den Administrator.', 'info')
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Bitte Benutzername und Passwort eingeben.', 'error')
            return redirect(url_for('register'))

        # Nicht nur hier: der erste Admin ist der einzige Weg in eine frische
        # Installation und darf kein Ein-Zeichen-Passwort bekommen.
        if passwort_hinweis(password):
            flash(passwort_hinweis(password), 'error')
            return redirect(url_for('register'))

        user = User(username=username, role='admin')
        user.set_password(password)
        db.session.add(user)
        # Zwei gleichzeitige POSTs auf einer frischen Installation kamen
        # beide durch die Zählprüfung oben. Der eindeutige Benutzername
        # entscheidet jetzt, wer gewinnt.
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash('Der Administrator wurde bereits angelegt.', 'info')
            return redirect(url_for('login'))
        
        # Argumente standen hier in falscher Reihenfolge und Zahl: der Aufruf
        # lautete log_audit_event(user.id, "USER_CREATE", "<Satz>") und schrieb
        # damit eine Zahl als Aktion und den Satz in die Integer-Spalte
        # entity_id. Die Zuordnung des ersten Admins ist über user_id belegt,
        # weil current_user zu diesem Zeitpunkt noch anonym ist.
        log_audit_event('USER_CREATE', 'User', user.id,
                        'Erster Admin-Benutzer bei Systemstart angelegt (Rolle: admin).',
                        user_id=user.id)
        flash('Erster Admin-Benutzer erfolgreich erstellt! Bitte einloggen.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')


# ─── Bremse gegen Passwortraten ────────────────────────────────────────────────
# Ohne Zaehler laesst sich ein lokales Passwort im Sekundentakt durchprobieren;
# bei aktivem Verzeichnisdienst erzeugt das zusaetzlich Kontosperren im AD.
# Der Zaehler liegt im Prozessspeicher und ist damit pro Instanz - das reicht
# fuer einen einzelnen Waitress-Prozess und ist bewusst ohne neue Tabelle.
MAX_FEHLVERSUCHE = 5
SPERRE_SEKUNDEN = 15 * 60

_fehlversuche = {}
_fehlversuche_lock = threading.Lock()


def _anmelde_schluessel(username):
    return f'{(username or "").strip().lower()}|{request.remote_addr or "-"}'


def anmelde_sperre_aktiv(username):
    """Verbleibende Sperrzeit in Sekunden oder 0."""
    key = _anmelde_schluessel(username)
    with _fehlversuche_lock:
        eintrag = _fehlversuche.get(key)
        if not eintrag:
            return 0
        anzahl, seit = eintrag
        vergangen = time.time() - seit
        if vergangen > SPERRE_SEKUNDEN:
            _fehlversuche.pop(key, None)
            return 0
        if anzahl < MAX_FEHLVERSUCHE:
            return 0
        return SPERRE_SEKUNDEN - int(vergangen)


def anmelde_fehlversuch(username):
    key = _anmelde_schluessel(username)
    with _fehlversuche_lock:
        anzahl, seit = _fehlversuche.get(key, (0, time.time()))
        if time.time() - seit > SPERRE_SEKUNDEN:
            anzahl, seit = 0, time.time()
        _fehlversuche[key] = (anzahl + 1, seit)


def anmelde_erfolg(username):
    with _fehlversuche_lock:
        _fehlversuche.pop(_anmelde_schluessel(username), None)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        rest = anmelde_sperre_aktiv(username)
        if rest:
            flash('Zu viele Fehlversuche. Bitte in '
                  f'{max(1, rest // 60)} Minuten erneut versuchen.', 'error')
            return redirect(url_for('login'))

        # 1. Verzeichnisdienst
        if is_ldap_enabled():
            success, ldap_res = authenticate_ldap(username, password)
            if success:
                user = User.query.filter_by(username=username).first()
                if not user:
                    default_role = ldap_res.get('default_role', 'lesen')
                    user = User(username=username, role=default_role,
                                auth_source='ldap')
                    user.set_password(os.urandom(16).hex())
                    db.session.add(user)
                    db.session.commit()
                    log_audit_event('USER_CREATE', 'User', user.id, f"Benutzer via LDAPs neu angelegt (Rolle: {default_role}).")
                elif user.auth_source != 'ldap':
                    # Konto existierte lokal und wird jetzt vom Verzeichnis
                    # bedient: ab hier gilt nur noch das Passwort von dort,
                    # damit eine Sperre im AD greift.
                    #
                    # Die lokale Rolle darf dabei nicht mitwandern. Sonst
                    # uebernimmt ein Verzeichnisbenutzer gleicher Kennung die
                    # Rechte des lokalen Kontos - bis hin zum Administrator
                    # (F-05). Das Konto erhaelt deshalb die konfigurierte
                    # LDAP-Default-Rolle; eine hoehere Rolle muss ein
                    # Administrator danach ausdruecklich vergeben.
                    default_role = ldap_res.get('default_role', 'lesen')
                    alte_rolle = user.role
                    user.auth_source = 'ldap'
                    user.role = default_role
                    db.session.commit()
                    log_audit_event(
                        'USER_ROLE', 'User', user.id,
                        f'Konto "{user.username}" vom Verzeichnisdienst '
                        f'uebernommen; Rolle von "{alte_rolle}" auf '
                        f'"{default_role}" zurueckgesetzt (LDAP).')

                anmelde_erfolg(username)
                login_user(user)
                session.permanent = True
                session['_session_version'] = user.session_version or 0
                _sitzung_registrieren(user)
                log_audit_event('LOGIN', 'User', user.id, "Erfolgreicher LDAPs Login.")
                return redirect(url_for('index'))

        # 2. Lokale Anmeldung. Bewusst nur fuer Konten mit auth_source
        # 'lokal': ein Verzeichniskonto darf sich nicht mit einem lokal
        # gesetzten Passwort an einer Kontosperre vorbeimelden, auch nicht
        # bei einem Ausfall des Verzeichnisdienstes.
        user = User.query.filter_by(username=username,
                                    auth_source='lokal').first()
        if user is None or not user.check_password(password):
            anmelde_fehlversuch(username)
            flash('Ungültiger Benutzername oder Passwort', 'error')
            return redirect(url_for('login'))

        anmelde_erfolg(username)
        login_user(user)
        session.permanent = True
        session['_session_version'] = user.session_version or 0
        _sitzung_registrieren(user)
        # Der LDAP-Login wurde schon immer protokolliert, der lokale nicht.
        log_audit_event('LOGIN', 'User', user.id,
                        'Lokaler Login (Passwort aus der Datenbank).')
        return redirect(url_for('index'))
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    # Erst den serverseitigen Eintrag entfernen, dann das Cookie. Sonst
    # bliebe ein kopiertes Cookie bis zu 12 Stunden verwendbar.
    _sitzung_abmelden()
    logout_user()
    return redirect(url_for('login'))

# ─── Startseite ──────────────────────────────────────────────────────────────

def get_filtered_gefahrstoff_query_for_request():
    bereich_id = request.args.get('bereich_id', type=int)
    unterbereich_id = request.args.get('unterbereich_id', type=int)
    query = get_gefahrstoff_query()
    aktiver_bereich = None
    aktiver_unterbereich = None
    error_message = None

    if bereich_id:
        aktiver_bereich = Bereich.query.get(bereich_id)
        if aktiver_bereich and not can_manage_bereich(aktiver_bereich) \
                and aktiver_bereich not in current_user.assigned_bereiche.all() \
                and not current_user.is_admin:
            error_message = 'Kein Zugriff auf diesen Bereich.'
            return query.filter(False), None, None, error_message
        if aktiver_bereich:
            query = query.join(Unterbereich).filter(Unterbereich.bereich_id == bereich_id)

    elif unterbereich_id:
        aktiver_unterbereich = Unterbereich.query.get(unterbereich_id)
        if aktiver_unterbereich:
            aktiver_bereich = aktiver_unterbereich.bereich
            if not can_manage_bereich(aktiver_bereich) \
                    and aktiver_bereich not in current_user.assigned_bereiche.all() \
                    and not current_user.is_admin:
                error_message = 'Kein Zugriff auf diesen Standort.'
                return query.filter(False), None, None, error_message
            
            def get_all_child_ids(ub):
                ids = [ub.id]
                for child in ub.children:
                    ids.extend(get_all_child_ids(child))
                return ids
            
            child_ids = get_all_child_ids(aktiver_unterbereich)
            query = query.filter(Gefahrstoff.unterbereich_id.in_(child_ids))

    return query, aktiver_bereich, aktiver_unterbereich, error_message


def unterbereich_ids_mit_kindern(unterbereich):
    """Der Standort selbst und alle Unter-Standorte darunter."""
    ids = [unterbereich.id]
    for child in unterbereich.children:
        ids.extend(unterbereich_ids_mit_kindern(child))
    return ids


def darf_unterbereich(unterbereich):
    """Darf der aktuelle Benutzer diesen Standort sehen?

    Dieselbe Grenze wie in get_gefahrstoff_query(): Administrator alles,
    Moderator die eigenen und zugewiesenen Bereiche, sonst die zugewiesenen.
    """
    if current_user.is_admin:
        return True
    bereich = unterbereich.bereich
    if bereich is None:
        return False
    return (can_manage_bereich(bereich)
            or bereich in current_user.assigned_bereiche.all())


@app.route('/')
@login_required
def index():
    """Einstieg: führt in den Standort, sonst auf die Auswahlseite.

    Alte Adressen mit ?unterbereich_id= oder ?bereich_id= bleiben gültig -
    Lesezeichen sollen nicht brechen. Grundlage:
    docs/specs/SPEC-uebersicht-standort.md.
    """
    alt_unterbereich = request.args.get('unterbereich_id', type=int)
    if alt_unterbereich:
        return redirect(url_for('standort', unterbereich_id=alt_unterbereich))

    alt_bereich = request.args.get('bereich_id', type=int)
    if alt_bereich:
        return redirect(url_for('standorte', bereich_id=alt_bereich))

    # Zuletzt gewählter Standort, solange die Berechtigung noch steht.
    gemerkt = session.get('letzter_standort')
    if gemerkt:
        unterbereich = Unterbereich.query.get(gemerkt)
        if unterbereich and darf_unterbereich(unterbereich):
            return redirect(url_for('standort', unterbereich_id=unterbereich.id))
        session.pop('letzter_standort', None)

    # Genau ein Bereich mit genau einem Standort: kein Zwischenschritt.
    bereiche = get_accessible_bereiche()
    if len(bereiche) == 1:
        oben = (Unterbereich.query
                .filter_by(bereich_id=bereiche[0].id, parent_id=None)
                .order_by(Unterbereich.name).all())
        if len(oben) == 1:
            return redirect(url_for('standort', unterbereich_id=oben[0].id))

    return redirect(url_for('standorte'))


@app.route('/standorte')
@login_required
def standorte():
    """Auswahlseite: alle sichtbaren Standorte, nach Bereich gruppiert.

    Flache Liste statt Baum - je Eintrag die Stoffzahl und die Marke für eine
    Mengenschwellen-Überschreitung nach TRGS 510. Damit trägt diese Seite den
    Überblick, den die Standortansicht nicht mehr leisten muss.
    """
    bereiche = get_accessible_bereiche()

    gefilterter_bereich = None
    bereich_id = request.args.get('bereich_id', type=int)
    if bereich_id:
        gefilterter_bereich = next((b for b in bereiche if b.id == bereich_id), None)
        if gefilterter_bereich is None:
            flash('Kein Zugriff auf diesen Bereich.', 'error')
            return redirect(url_for('standorte'))
        bereiche = [gefilterter_bereich]

    # Eine Abfrage für alles Sichtbare: Zahlen je Standort und Mengenschwellen
    # entstehen daraus, statt je Standort erneut zu laden.
    sichtbar = get_gefahrstoff_query().all()
    zahlen = {}
    for stoff in sichtbar:
        if stoff.unterbereich_id:
            zahlen[stoff.unterbereich_id] = zahlen.get(stoff.unterbereich_id, 0) + 1
    auffaellig = {befund['unterbereich_id']
                  for befund in mengenschwellen.alle_befunde(sichtbar)}

    gruppen = []
    for bereich in bereiche:
        staende = []
        for unterbereich in (Unterbereich.query
                             .filter_by(bereich_id=bereich.id, parent_id=None)
                             .order_by(Unterbereich.name).all()):
            ids = unterbereich_ids_mit_kindern(unterbereich)
            staende.append({
                'standort': unterbereich,
                'anzahl': sum(zahlen.get(i, 0) for i in ids),
                'warnung': any(i in auffaellig for i in ids),
            })
        gruppen.append({
            'bereich': bereich,
            'standorte': staende,
            'anzahl': sum(s['anzahl'] for s in staende),
        })

    return render_template('standorte.html',
                           gruppen=gruppen,
                           gefilterter_bereich=gefilterter_bereich)


@app.route('/standort/<int:unterbereich_id>')
@login_required
def standort(unterbereich_id):
    """Übersicht eines Standorts samt seiner Unter-Standorte.

    Ersetzt die frühere Gesamtliste: gerendert wird immer genau ein Standort.
    """
    unterbereich = Unterbereich.query.get_or_404(unterbereich_id)
    if not darf_unterbereich(unterbereich):
        flash('Kein Zugriff auf diesen Standort.', 'error')
        return redirect(url_for('standorte'))

    ids = unterbereich_ids_mit_kindern(unterbereich)
    gefahrstoffe = (get_gefahrstoff_query()
                    .filter(Gefahrstoff.unterbereich_id.in_(ids))
                    .order_by(Gefahrstoff.name).all())

    # KPIs berechnen - jetzt für den Standort, nicht für das Verzeichnis.
    today = datetime.utcnow().date()
    sdb_stufen = {stoff.id: sdb_status(stoff, today)[0] for stoff in gefahrstoffe}

    # Anzahl der Standorte (distinct unterbereich_id) im Teilbaum
    stats_locations = len(set(stoff.unterbereich_id for stoff in gefahrstoffe if stoff.unterbereich_id))

    # Lagerabschnitte mit einer Mengenschwellen-Überschreitung (TRGS 510). Einmal
    # für die ganze Liste bestimmt und als Menge der IDs übergeben - je Zeile
    # nachzurechnen wäre derselbe Aufwand, nur N-mal (wie bei trgs_warnings).
    # Die Befunde selbst braucht der Hinweis über der Tabelle für seine Zahl.
    mengen_befunde = mengenschwellen.alle_befunde(gefahrstoffe)
    mengen_auffaellig = {b['unterbereich_id'] for b in mengen_befunde}

    # Zusammenlagerung ebenfalls einmal für die ganze Liste statt je Zeile.
    trgs_warnungen = trgs_warnungen_fuer(gefahrstoffe)
    # Für den Hinweis: Führt genau ein Lagerabschnitt zu den Konflikten, kann
    # der Link direkt dorthin zeigen. Bei mehreren bleibt die Auswahl offen.
    trgs_abschnitte = {stoff.unterbereich_id for stoff in gefahrstoffe
                       if stoff.id in trgs_warnungen and stoff.unterbereich_id}
    trgs_abschnitt = (next(iter(trgs_abschnitte))
                      if len(trgs_abschnitte) == 1 else None)

    # Für den nächsten Aufruf von / merken (Spec, Q7). Sitzung, kein Cookie.
    session['letzter_standort'] = unterbereich.id

    return render_template('index.html',
                           gefahrstoffe=gefahrstoffe,
                           bereiche=get_accessible_bereiche(),
                           aktiver_bereich=unterbereich.bereich,
                           aktiver_unterbereich=unterbereich,
                           today=today,
                           sdb_stufen=sdb_stufen,
                           stats_locations=stats_locations,
                           mengen_auffaellig=mengen_auffaellig,
                           mengen_befunde_anzahl=len(mengen_befunde),
                           trgs_warnungen=trgs_warnungen,
                           trgs_abschnitt=trgs_abschnitt,
                           # Die Kacheln brauchen denselben Ausschnitt wie die
                           # Tabelle - die Adresse trägt ihn jetzt ausdrücklich.
                           kacheln_url=url_for('index_kacheln',
                                               unterbereich_id=unterbereich.id))


@app.route('/suche')
@login_required
def suche():
    """Stoffsuche über alle Standorte, die der Benutzer sehen darf.

    Serverseitig, weil die Standortansicht nur einen Ausschnitt im DOM hat:
    eine Suche über die geladenen Zeilen fände Stoffe in anderen Standorten
    nicht. Die Grenze ist dieselbe wie überall - get_gefahrstoff_query().
    Grundlage: docs/specs/SPEC-uebersicht-standort.md (Q5).
    """
    q = (request.args.get('q') or '').strip()

    treffer = []
    gesamt = 0
    if q:
        nadel = q.casefold()
        # Erst nur die vier Textspalten lesen: bei 3.000 Stoffen kostet das
        # Bruchteile einer Objektladung, und die Suche bleibt ohne ORM-Aufwand.
        zeilen = (get_gefahrstoff_query()
                  .with_entities(Gefahrstoff.id, Gefahrstoff.name,
                                 Gefahrstoff.cas_nummer, Gefahrstoff.eg_nummer,
                                 Gefahrstoff.h_saetze)
                  .all())
        # Python statt SQL-LIKE: SQLite vergleicht nur ASCII ohne Rücksicht auf
        # Groß-/Kleinschreibung - "äthanol" fände "Äthanol" sonst nicht.
        ids = [zeile.id for zeile in zeilen
               if any(nadel in (wert or '').casefold()
                      for wert in (zeile.name, zeile.cas_nummer,
                                   zeile.eg_nummer, zeile.h_saetze))]
        gesamt = len(ids)
        if ids:
            treffer = (Gefahrstoff.query
                       .filter(Gefahrstoff.id.in_(ids))
                       .order_by(Gefahrstoff.name)
                       .limit(SUCHERGEBNISSE_MAX)
                       .all())

    orte = {stoff.unterbereich_id: standort_text(stoff.unterbereich_id)
            for stoff in treffer}

    return render_template('suche.html',
                           q=q,
                           treffer=treffer,
                           orte=orte,
                           gesamt=gesamt,
                           grenze=SUCHERGEBNISSE_MAX)


@app.route('/verzeichnis/druck')
@login_required
def verzeichnis_druck():
    """Das Gefahrstoffverzeichnis als Ganzes, berechtigungsgefiltert.

    Die Bildschirmliste zeigt nur einen Standort (Q3/Q4 der Spec) - Papier ist
    der Ort, an dem eine lange Liste richtig ist: linear, ohne Filtern. Gedruckt
    wird, was der Benutzer sehen darf; für den Administrator ist das das
    vollständige Verzeichnis. Je Standort ein Seitenumbruch, davor ein
    Inhaltsverzeichnis (Q6/Q12).
    """
    sichtbar = (get_gefahrstoff_query()
                .order_by(Gefahrstoff.name)
                .all())

    je_standort = {}
    for stoff in sichtbar:
        if stoff.unterbereich_id:
            je_standort.setdefault(stoff.unterbereich_id, []).append(stoff)

    gruppen = []
    gesamt = 0
    for bereich in get_accessible_bereiche():
        for unterbereich in (Unterbereich.query
                             .filter_by(bereich_id=bereich.id, parent_id=None)
                             .order_by(Unterbereich.name).all()):
            ids = unterbereich_ids_mit_kindern(unterbereich)
            stoffe = []
            for ub_id in ids:
                stoffe.extend(je_standort.get(ub_id, []))
            # Innerhalb des Standorts nach Namen, Unter-Standorte gemischt:
            # ein Verzeichnis wird ueber den Namen gesucht, nicht ueber den
            # Schrank. Der Unter-Standort steht je Zeile dabei.
            stoffe.sort(key=lambda s: (s.name or '').casefold())
            gesamt += len(stoffe)
            gruppen.append({
                'standort': unterbereich,
                'bereich': bereich,
                'pfad': unterbereich.get_full_path(),
                'stoffe': stoffe,
            })

    return render_template('verzeichnis_print.html',
                           gruppen=gruppen,
                           gesamt=gesamt,
                           standortzahl=len(gruppen),
                           heute=datetime.utcnow().date())


@app.route('/index/kacheln')
@login_required
def index_kacheln():
    """Kachelansicht der Übersicht als HTML-Fragment.

    Die Übersicht liefert die Kacheln nicht mehr mit aus: Bei 3000 Stoffen
    waren Tabelle und Kacheln zusammen 15 MB, die Hälfte davon Kacheln. Der
    Umschalter lädt dieses Fragment beim ersten Wechsel nach.

    Dieselben Filter wie index() (Bereich/Unterbereich aus der Abfrage), damit
    die Kacheln zur Tabelle passen. Ein Zugriffsfehler wird nicht als
    Blitzmeldung gemeldet - das Fragment hat keinen Seitenrahmen; die
    Übersicht zeigt die Meldung selbst.
    """
    query, _, _, error_message = get_filtered_gefahrstoff_query_for_request()
    if error_message:
        abort(403)

    gefahrstoffe = query.order_by(Gefahrstoff.name).all()
    heute = datetime.utcnow().date()
    return render_template(
        '_kacheln.html',
        gefahrstoffe=gefahrstoffe,
        sdb_stufen={stoff.id: sdb_status(stoff, heute)[0]
                    for stoff in gefahrstoffe},
        trgs_warnungen=trgs_warnungen_fuer(gefahrstoffe))


@app.route('/betriebsanweisungen')
@login_required
def betriebsanweisungen_list():
    query = get_gefahrstoff_query()
    # Nur Stoffe mit Betriebsanweisung, alphabetisch sortiert
    stoffe = query.filter(Gefahrstoff.betriebsanweisung.isnot(None)).order_by(Gefahrstoff.name).all()
    return render_template('betriebsanweisungen.html', gefahrstoffe=stoffe)

@app.route('/sicherheitsdatenblaetter')
@login_required
def sicherheitsdatenblaetter_list():
    query = get_gefahrstoff_query()
    # Nur Stoffe mit Sicherheitsdatenblatt, alphabetisch sortiert
    stoffe = query.filter(Gefahrstoff.sicherheitsdatenblatt.isnot(None)).order_by(Gefahrstoff.name).all()
    # Die Stufen kommen aus sdb_status() - vorher rechnete das Template dieselbe
    # Regel mit eigenen Zahlen nach. Angezeigt wird weiterhin nur der Status;
    # die Entscheidung, was "veraltet" heißt, fällt an einer Stelle.
    heute = datetime.utcnow().date()
    sdb_stufen = {stoff.id: sdb_status(stoff, heute)[0] for stoff in stoffe}
    return render_template('sicherheitsdatenblaetter.html', gefahrstoffe=stoffe,
                           sdb_stufen=sdb_stufen)


@app.route('/fristen')
@login_required
def fristen():
    """Offene Fristen als Arbeitsliste.

    Die Regel steht in fristen_liste(), die Zahl auf der Startseite und der
    Zähler in der Navigation kommen aus derselben Funktion (fristen_alle()).
    """
    eintraege = fristen_alle()
    heute = datetime.utcnow().date()

    # Aufschlüsselung für den Kopfbereich. Nach Kategorie gefiltert, weil
    # dieselbe Stufe in mehreren Kategorien vorkommt ("fehlt" heißt bei SDB
    # "kein Dokument", bei der Substitutionsprüfung "nie geprüft").
    uebersicht = {
        'sdb_faellig':  sum(1 for e in eintraege
                            if e['kategorie'] == 'SDB'
                            and e['stufe'] in ('dringend', 'pruefen')),
        'sdb_fehlend':  sum(1 for e in eintraege
                            if e['kategorie'] == 'SDB'
                            and e['stufe'] in ('fehlt', 'ohne_datum')),
        'substitution': sum(1 for e in eintraege if e['kategorie'] == 'Substitution'),
        'subst_ungeprueft': substitution_ohne_pruefung(heute),
        'inventur':     sum(1 for e in eintraege if e['kategorie'] == 'Inventur'),
    }
    return render_template('fristen.html', eintraege=eintraege, uebersicht=uebersicht,
                           heute=heute)


@app.route('/mengenschwellen')
@login_required
def mengenschwellen_seite():
    """Mengenschwellen nach TRGS 510 als Arbeitsliste.

    Die Regel steht in mengenschwellen.py, die Liste in mengenschwellen_liste(),
    der Zähler in der Navigation kommt aus derselben Funktion - so passen Zähler
    und Liste zusammen (wie bei den Fristen).

    Der Name des Endpunkts weicht bewusst vom Modulnamen ab: 'mengenschwellen'
    ist bereits das importierte Modul, eine gleichnamige View würde es
    überschatten.
    """
    standort_gruppen, erlaubte_ids = standort_gruppen_fuer_auswahl()
    gewaehlt = request.args.get('unterbereich_id', type=int)
    if gewaehlt is not None and gewaehlt not in erlaubte_ids:
        flash('Kein Zugriff auf diesen Standort.', 'error')
        return redirect(url_for('mengenschwellen_seite'))

    # Die Liste kommt aus demselben Cache wie der Navigationszähler. Für die
    # Auswahl wird sie lokal gefiltert - der Zähler bleibt bewusst global.
    eintraege = mengenschwellen_alle()
    if gewaehlt is not None:
        eintraege = [e for e in eintraege
                     if e.get('unterbereich_id') == gewaehlt]
    unterbereich = (db.session.get(Unterbereich, gewaehlt)
                    if gewaehlt is not None else None)

    stoffe = get_gefahrstoff_query()
    if gewaehlt is not None:
        stoffe = stoffe.filter(Gefahrstoff.unterbereich_id == gewaehlt)

    uebersicht = {
        'zusatz':        sum(1 for e in eintraege if e['status'] == 'zusatz'),
        'ueberschritten': sum(1 for e in eintraege if e['status'] == 'ueberschritten'),
        'gesamt':        sum(1 for e in eintraege if e['status'] == 'gesamt'),
        'abschnitte':    len(set(e['objekt'] for e in eintraege)),
        'ohne_menge':    mengenschwellen.stoffe_ohne_menge(stoffe.all()),
    }

    # Maßnahmen nur zu den Gruppen, die in den Befunden tatsächlich vorkommen.
    # "allgemein" (Abschnitt 5) gilt bei jeder Überschreitung; die übrigen
    # Karten kommen aus der Zuordnung in mengenschwellen.py.
    massnahmen = []
    if eintraege:
        vorhanden = []
        for eintrag in eintraege:
            for gruppe in eintrag.get('massnahmen_gruppen', ()):
                if gruppe not in vorhanden:
                    vorhanden.append(gruppe)
        reihenfolge = ('allgemein', 'entzfluessig', 'oxidierend',
                       'akut_toxisch', 'gase', 'aerosole', 'cmr',
                       'spezial', 'brandschutz', 'gesamt')
        for gruppe in reihenfolge:
            if gruppe == 'allgemein' or gruppe in vorhanden:
                massnahmen.append({'gruppe': gruppe,
                                   **mengenschwellen.MASSNAHMEN[gruppe]})

    return render_template('mengenschwellen.html', eintraege=eintraege,
                           uebersicht=uebersicht,
                           gesamtgrenze=mengenschwellen.GESAMT_KLEINMENGEN_KG,
                           massnahmen=massnahmen,
                           standort_gruppen=standort_gruppen,
                           gewaehlt=gewaehlt,
                           unterbereich=unterbereich)


@app.route('/zusammenlagerung')
@login_required
def zusammenlagerung_seite():
    """Zusammenlagerung nach TRGS 510: Prüfung je Lagerabschnitt und Tabelle 12.

    Dieselbe Ebene wie die Mengenschwellen: der Unterbereich des Standortbaums.
    Geprüft werden die Lagerklassenpaare der Stoffe, die der Benutzer sehen
    darf. Die Matrix ist statisch und für alle Rollen lesbar; sie ändert keine
    Daten.
    """
    # Auswahlbaum: alle Unterbereiche der sichtbaren Bereiche. Die
    # Bereichszugehörigkeit ist die Berechtigungsgrenze - dieselbe wie in
    # get_gefahrstoff_query() und darf_unterbereich().
    standort_gruppen, erlaubte_ids = standort_gruppen_fuer_auswahl()

    gewaehlt = request.args.get('unterbereich_id', type=int)
    if gewaehlt is not None and gewaehlt not in erlaubte_ids:
        flash('Kein Zugriff auf diesen Standort.', 'error')
        return redirect(url_for('zusammenlagerung_seite'))

    # Ohne Angabe: die letzte Wahl der Sitzung (wie auf /), sonst bei genau
    # einem Standort dieser. Bei mehreren bleibt die Auswahl offen - die
    # Matrix ist auch ohne Standort nutzbar.
    if gewaehlt is None:
        gemerkt = session.get('letzter_standort')
        if gemerkt in erlaubte_ids:
            gewaehlt = gemerkt
        elif len(erlaubte_ids) == 1:
            gewaehlt = next(iter(erlaubte_ids))

    unterbereich = None
    stoffe = []
    befunde = []
    relevant = []
    zaehler = {'separat': 0, 'auflagen': 0, 'zulaessig': 0}
    ohne_lagerklasse = []
    unklare_lagerklasse = []
    nicht_pruefbar = 0
    gesamt_kg = 0.0
    ohne_menge = 0

    if gewaehlt is not None:
        unterbereich = db.session.get(Unterbereich, gewaehlt)
        stoffe = (get_gefahrstoff_query()
                  .filter(Gefahrstoff.unterbereich_id == gewaehlt)
                  .order_by(Gefahrstoff.name).all())
        pruefung = trgs510.pruefe_lagerabschnitt(stoffe)
        befunde = pruefung['befunde']
        relevant = pruefung['relevant']
        zaehler = pruefung['zaehler']
        ohne_lagerklasse = pruefung['ohne_lagerklasse']
        unklare_lagerklasse = pruefung['unklare_lagerklasse']
        nicht_pruefbar = pruefung['nicht_pruefbar']
        for stoff in stoffe:
            kg, _ = mengenschwellen.menge_in_kg(stoff.menge,
                                                stoff.mengeneinheit)
            if kg is None:
                ohne_menge += 1
            else:
                gesamt_kg += kg

    return render_template(
        'zusammenlagerung.html',
        standort_gruppen=standort_gruppen,
        gewaehlt=gewaehlt,
        unterbereich=unterbereich,
        stoffe=stoffe,
        befunde=befunde,
        relevant=relevant,
        zaehler=zaehler,
        ohne_lagerklasse=ohne_lagerklasse,
        unklare_lagerklasse=unklare_lagerklasse,
        nicht_pruefbar=nicht_pruefbar,
        gesamt_kg=gesamt_kg,
        ohne_menge=ohne_menge,
        lagerklassen=trgs510.LAGERKLASSEN,
        matrix=trgs510.MATRIX_DICT,
        erlaeuterungen=trgs510.ERLAEUTERUNGEN,
        erlaeuterung_titel=trgs510.ERLAEUTERUNG_TITEL,
        quelle=trgs510.QUELLE,
    )

# ─── Standorte ───────────────────────────────────────────────────────────────

@app.route('/locations', methods=['GET', 'POST'])
@login_required
def locations():
    if current_user.role in ('benutzer', 'lesen'):
        flash('Keine Berechtigung für die Standortverwaltung.', 'error')
        return redirect(url_for('index'))

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'add_bereich':
            name = request.form.get('bereich_name')
            if name:
                neuer_bereich = Bereich(name=name, owner_id=current_user.id)
                db.session.add(neuer_bereich)
                db.session.commit()
                # Bis hierher war nur das Löschen eines Standorts protokolliert,
                # das Anlegen nicht. Beides gehört in die Historie.
                log_audit_event('CREATE', 'Bereich', neuer_bereich.id,
                                f'Bereich "{neuer_bereich.name}" angelegt.')
                flash(f'Bereich "{name}" erfolgreich hinzugefügt.', 'success')

        elif action == 'add_unterbereich':
            name       = request.form.get('unterbereich_name')
            parent_sel = request.form.get('parent_selection')
            
            if name and parent_sel:
                if parent_sel.startswith('B_'):
                    bereich_id = int(parent_sel[2:])
                    parent_id = None
                elif parent_sel.startswith('U_'):
                    parent_id = int(parent_sel[2:])
                    parent_ub = Unterbereich.query.get(parent_id)
                    bereich_id = parent_ub.bereich_id if parent_ub else None
                else:
                    bereich_id = None
                    
                if bereich_id:
                    bereich = Bereich.query.get(bereich_id)
                    if bereich and can_manage_bereich(bereich):
                        neuer = Unterbereich(name=name, bereich_id=bereich_id, parent_id=parent_id)
                        db.session.add(neuer)
                        db.session.commit()
                        # Der volle Pfad, weil ein Unterbereich unter einem
                        # anderen Unterbereich hängen kann und der blosse Name
                        # dann nicht eindeutig wäre.
                        log_audit_event('CREATE', 'Unterbereich', neuer.id,
                                        f'Unterbereich angelegt: {standort_text(neuer.id)}.')
                        flash(f'Unterbereich "{name}" erfolgreich hinzugefügt.', 'success')
                    else:
                        flash('Keine Berechtigung für diesen Bereich.', 'error')
                else:
                    flash('Keine Berechtigung für diesen Bereich.', 'error')

        return redirect(url_for('locations'))

    bereiche = get_accessible_bereiche()
    return render_template('locations.html', bereiche=bereiche)

@app.route('/location/<int:id>/qr')
@login_required
def location_qr(id):
    unterbereich = Unterbereich.query.get_or_404(id)
    
    # Check permissions
    if not can_manage_bereich(unterbereich.bereich) \
            and unterbereich.bereich not in current_user.assigned_bereiche.all() \
            and not current_user.is_admin:
        flash('Kein Zugriff auf diesen Standort.', 'error')
        return redirect(url_for('locations'))

    # Generate URL filtering by this unterbereich
    url = url_for('standort', unterbereich_id=unterbereich.id, _external=True)
    
    # Create QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    
    # Create image in memory
    img = qr.make_image(fill_color="black", back_color="white")
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    img_b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
    
    return render_template('print_qr.html', unterbereich=unterbereich, qr_code_b64=img_b64)


@app.route('/location/<int:id>/print')
@login_required
def location_print(id):
    unterbereich = Unterbereich.query.get_or_404(id)
    
    # Check permissions
    if not current_user.is_admin \
            and not can_manage_bereich(unterbereich.bereich) \
            and unterbereich.bereich not in current_user.assigned_bereiche.all():
        flash('Kein Zugriff auf diesen Standort.', 'error')
        return redirect(url_for('index'))

    # Get all active (non-deleted, approved) substances in this unterbereich
    stoff_list = Gefahrstoff.query.filter_by(
        unterbereich_id=unterbereich.id,
        is_deleted=False,
        is_approved=True
    ).order_by(Gefahrstoff.name.asc()).all()

    # Generate QR code for quick scan link
    url = url_for('standort', unterbereich_id=unterbereich.id, _external=True)
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    img_b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")

    return render_template('location_print.html', 
                           unterbereich=unterbereich, 
                           stoffe=stoff_list, 
                           qr_code_b64=img_b64, 
                           today_date=datetime.utcnow().strftime('%d.%m.%Y'))


@app.route('/location/<int:id>/inventur', methods=['GET', 'POST'])
@login_required
def location_inventur(id):
    if not current_user.can_write:
        flash('Keine Schreibberechtigung für die Inventurdurchführung (Leser-Rolle).', 'error')
        return redirect(url_for('index'))

    unterbereich = Unterbereich.query.get_or_404(id)

    # Permission check
    if not current_user.is_admin \
            and not can_manage_bereich(unterbereich.bereich) \
            and unterbereich.bereich not in current_user.assigned_bereiche.all():
        flash('Kein Zugriff auf diesen Standort.', 'error')
        return redirect(url_for('index'))

    # Wohin nach dem Speichern und mit dem "Zurueck"-Knopf? Standard bleibt die
    # Standortverwaltung (Weg ueber die Stoffzahl). Die Standortansicht schickt
    # "zurueck=standort" mit und landet wieder in der Uebersicht. Beide Ziele
    # werden hier aus dem geprueften Unterbereich gebaut - eine Adresse aus dem
    # Request waere ein offener Weiterleitungspunkt.
    zurueck = request.args.get('zurueck', 'locations')
    if zurueck not in ('locations', 'standort'):
        zurueck = 'locations'
    zurueck_url = (url_for('standort', unterbereich_id=unterbereich.id)
                   if zurueck == 'standort' else url_for('locations'))

    # Ueber get_gefahrstoff_query(), damit nicht freigegebene Stoffe (CMR)
    # auch in der Inventur unsichtbar bleiben. Die Bereichszugehoerigkeit ist
    # oben bereits geprueft; die Query ergaenzt den Freigabefilter.
    stoff_list = get_gefahrstoff_query().filter(
        Gefahrstoff.unterbereich_id == unterbereich.id
    ).order_by(Gefahrstoff.name.asc()).all()

    if request.method == 'POST':
        count_checked = 0
        now = datetime.utcnow()
        for stoff in stoff_list:
            is_checked = request.form.get(f'checked_{stoff.id}') == '1'
            new_menge_str = request.form.get(f'menge_{stoff.id}')
            
            if is_checked:
                count_checked += 1
                stoff.last_inventur_datum = now
                stoff.last_inventur_user_id = current_user.id
                
                if new_menge_str is not None and new_menge_str.strip() != '':
                    try:
                        new_menge = float(new_menge_str.replace(',', '.'))
                        if stoff.menge != new_menge:
                            stoff.menge = new_menge
                    except ValueError:
                        pass
        
        db.session.commit()
        
        log_audit_event('INVENTUR', 'Unterbereich', unterbereich.id, 
                        f'Schnell-Inventur für "{unterbereich.get_full_path()}" abgeschlossen ({count_checked} von {len(stoff_list)} Stoffen geprüft)')
        
        flash(f'Inventur für "{unterbereich.name}" erfolgreich gespeichert ({count_checked} von {len(stoff_list)} Stoffen geprüft).', 'success')
        return redirect(zurueck_url)

    return render_template('inventur.html', unterbereich=unterbereich,
                           stoffe=stoff_list, zurueck=zurueck,
                           zurueck_url=zurueck_url)


@app.route('/location/delete_bereich/<int:id>', methods=['POST'])
@login_required
def delete_bereich(id):
    bereich = Bereich.query.get_or_404(id)
    if not can_manage_bereich(bereich):
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('locations'))

    # Vor dem Löschen festhalten: die Unterbereiche verschwinden per Kaskade,
    # und ihre Gefahrstoffe verlieren dabei den Standort, ohne gelöscht zu
    # werden (nachgemessen). Das gehört in die Systemhistorie, sonst sieht man
    # später nur einen Bereich verschwinden und weiß nicht, was daran hing.
    bereich_name      = bereich.name
    bereich_id        = bereich.id
    anzahl_unterbereiche = len(bereich.unterbereiche)
    anzahl_stoffe     = sum(len(u.gefahrstoffe) for u in bereich.unterbereiche)

    try:
        db.session.delete(bereich)
        db.session.commit()
        log_audit_event('DELETE', 'Bereich', bereich_id,
                        f'Bereich "{bereich_name}" gelöscht '
                        f'({anzahl_unterbereiche} Unterbereich(e) mitgelöscht, '
                        f'{anzahl_stoffe} Gefahrstoff(e) dadurch ohne Standort).')
        flash(f'Bereich "{bereich_name}" gelöscht.', 'info')
    except Exception as e:
        db.session.rollback()
        app.logger.exception('Fehler beim Löschen')
        flash(f'Fehler beim Löschen. Details stehen im Server-Log.', 'error')
    return redirect(url_for('locations'))


@app.route('/location/delete_unterbereich/<int:id>', methods=['POST'])
@login_required
def delete_unterbereich(id):
    unterbereich = Unterbereich.query.get_or_404(id)
    if not can_manage_bereich(unterbereich.bereich):
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('locations'))

    # Die Gefahrstoffe bleiben erhalten und verlieren nur den Standort. Anzahl
    # und Name vorher sichern - nach dem Commit ist das Objekt weg.
    unterbereich_id   = unterbereich.id
    anzeige_name      = unterbereich.name
    unterbereich_name = f'{unterbereich.bereich.name} / {unterbereich.name}'
    anzahl_stoffe     = len(unterbereich.gefahrstoffe)

    try:
        for stoff in unterbereich.gefahrstoffe:
            stoff.unterbereich_id = None
        db.session.delete(unterbereich)
        db.session.commit()
        log_audit_event('DELETE', 'Unterbereich', unterbereich_id,
                        f'Unterbereich "{unterbereich_name}" gelöscht '
                        f'({anzahl_stoffe} Gefahrstoff(e) dadurch ohne Standort).')
        flash(f'Unterbereich "{anzeige_name}" gelöscht.', 'info')
    except Exception as e:
        db.session.rollback()
        app.logger.exception('Fehler beim Löschen')
        flash(f'Fehler beim Löschen. Details stehen im Server-Log.', 'error')
    return redirect(url_for('locations'))

# ─── Gefahrstoffe ────────────────────────────────────────────────────────────

@app.route('/view/<int:id>')
@login_required
def view_stoff(id):
    stoff = Gefahrstoff.query.get_or_404(id)
    accessible = get_gefahrstoff_query().filter(Gefahrstoff.id == id).first()
    if not accessible:
        flash('Keine Berechtigung, diesen Gefahrstoff anzusehen.', 'error')
        return redirect(url_for('index'))
    # Die Stufe des Sicherheitsdatenblatts kommt aus sdb_status(), damit die
    # Detailseite dieselbe Entscheidung zeigt wie Liste und Fristenliste.
    heute = datetime.utcnow().date()
    # Mengenschwellen des Lagerabschnitts, aber nur die Befunde, an denen
    # dieser Stoff beteiligt ist (oder die Gesamtmenge des Abschnitts).
    eigene_befunde = mengenschwellen_befunde_fuer_stoff(stoff)
    return render_template('view.html', stoff=stoff, today=heute,
                           sdb_stufe=sdb_status(stoff, heute)[0],
                           mengenschwellen=eigene_befunde)


@app.route('/gefahrstoff/<int:id>/betriebsanweisung')
@login_required
def betriebsanweisung_print(id):
    stoff = Gefahrstoff.query.get_or_404(id)
    accessible = get_gefahrstoff_query().filter(Gefahrstoff.id == id).first()
    if not accessible:
        flash('Keine Berechtigung, diesen Gefahrstoff anzusehen.', 'error')
        return redirect(url_for('index'))
    
    # Arbeitsbereich formatieren
    arbeitsbereich = "Unbekannter Bereich"
    if stoff.unterbereich:
        arbeitsbereich = f"{stoff.unterbereich.bereich.name} / {stoff.unterbereich.name}"
    elif stoff.lagerort:
        arbeitsbereich = stoff.lagerort

    # Sätze in Listen aufteilen inkl. Text aus JSON
    import json
    import os
    try:
        json_path = os.path.join(app.root_path, 'static', 'hp_data.json')
        with open(json_path, 'r', encoding='utf-8') as f:
            hp_data = json.load(f)
        h_dict = {item['code']: item['text'] for item in hp_data.get('h_saetze', [])}
        p_dict = {item['code']: item['text'] for item in hp_data.get('p_saetze', [])}
    except Exception:
        h_dict = {}
        p_dict = {}

    h_saetze_list = []
    for h in (stoff.h_saetze or "").split(","):
        h_code = h.strip()
        if h_code:
            text = h_dict.get(h_code, "")
            h_saetze_list.append(f"{h_code}: {text}" if text else h_code)
            
    p_saetze_list = []
    for p in (stoff.p_saetze or "").split(","):
        p_code = p.strip()
        if p_code:
            text = p_dict.get(p_code, "")
            p_saetze_list.append(f"{p_code}: {text}" if text else p_code)

    return render_template('ba_print.html',
                           stoff=stoff,
                           arbeitsbereich=arbeitsbereich,
                           h_saetze_list=h_saetze_list,
                           p_saetze_list=p_saetze_list,
                           ba_texte=load_ba_texte(stoff),
                           gebotszeichen=load_ba_gebotszeichen(stoff),
                           gebotszeichen_auswahl=BA_GEBOTSZEICHEN,
                           ba_max_gebotszeichen=BA_MAX_GEBOTSZEICHEN,
                           unterschrift=load_ba_unterschrift(stoff),
                           today=datetime.utcnow().date())


@app.route('/gefahrstoff/<int:id>/betriebsanweisung/speichern', methods=['POST'])
@login_required
def betriebsanweisung_speichern(id):
    """Speichert die individuell angepassten Texte und Gebotszeichen der Betriebsanweisung."""
    stoff = Gefahrstoff.query.get_or_404(id)
    if not get_gefahrstoff_query().filter(Gefahrstoff.id == id).first():
        flash('Keine Berechtigung für diesen Gefahrstoff.', 'error')
        return redirect(url_for('index'))

    if not current_user.can_write:
        flash('Keine Schreibberechtigung (Leser-Rolle).', 'error')
        return redirect(url_for('betriebsanweisung_print', id=id))

    try:
        if request.form.get('action') == 'reset':
            stoff.ba_texte = None
            stoff.ba_gebotszeichen = None
            stoff.ba_unterschrift = None
            db.session.commit()
            log_audit_event('UPDATE', 'Gefahrstoff', id,
                            'Betriebsanweisung auf Standardwerte zurückgesetzt.')
            flash('Betriebsanweisung auf die Standardwerte zurückgesetzt.', 'success')
            return redirect(url_for('betriebsanweisung_print', id=id))

        # Mit dem gespeicherten Stand zusammenführen statt ihn zu ersetzen: ohne
        # JavaScript werden die contenteditable-Bereiche nicht übertragen, ein
        # Teil-Submit darf bereits gespeicherte Felder nicht verwerfen.
        texte = {}
        try:
            texte = json.loads(stoff.ba_texte) if stoff.ba_texte else {}
        except (ValueError, TypeError):
            texte = {}
        if not isinstance(texte, dict):
            texte = {}

        for field in BA_TEXT_FIELDS:
            if field not in request.form:
                continue
            value = sanitize_ba_html(request.form.get(field, ''))
            if value:
                texte[field] = value
            else:
                texte.pop(field, None)          # bewusst geleertes Feld

        texte = {f: v for f, v in texte.items() if f in BA_TEXT_FIELDS}

        codes = []
        for code in request.form.get('ba_gebotszeichen', '').split(','):
            code = code.strip()
            if code in BA_GEBOTSZEICHEN_CODES and code not in codes:
                codes.append(code)
        codes = codes[:BA_MAX_GEBOTSZEICHEN]

        if any(f in request.form for f in BA_TEXT_FIELDS):
            stoff.ba_texte = json.dumps(texte, ensure_ascii=False) if texte else None
        if 'ba_gebotszeichen' in request.form:
            stoff.ba_gebotszeichen = ','.join(codes) if codes else None
        if 'ba_unterschrift' in request.form:
            stoff.ba_unterschrift = sanitize_ba_unterschrift(
                request.form.get('ba_unterschrift', ''))

        db.session.commit()
        # Der Inhalt der Unterschrift (Name oder Bild) gehört nicht ins Audit-Log,
        # nur die Tatsache, dass eine gesetzt oder entfernt wurde.
        unterschrift_hinweis = ''
        if 'ba_unterschrift' in request.form:
            unterschrift_hinweis = (', Unterschrift gesetzt' if stoff.ba_unterschrift
                                    else ', Unterschrift entfernt')
        log_audit_event('UPDATE', 'Gefahrstoff', id,
                        f'Betriebsanweisung gespeichert '
                        f'({len(texte)} Textfelder, {len(codes)} Gebotszeichen'
                        f'{unterschrift_hinweis}).')
        flash('Betriebsanweisung gespeichert.', 'success')
    except Exception as e:
        db.session.rollback()
        print(f"Fehler beim Speichern der Betriebsanweisung: {e}")
        flash('Betriebsanweisung konnte nicht gespeichert werden.', 'error')

    return redirect(url_for('betriebsanweisung_print', id=id))


@app.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if not current_user.can_write:
        flash('Keine Schreibberechtigung (Leser-Rolle).', 'error')
        return redirect(url_for('index'))

    bereiche = get_accessible_bereiche()

    if request.method == 'POST':
        try:
            name         = request.form.get('name')
            cas_nummer   = request.form.get('cas_nummer')
            eg_nummer    = request.form.get('eg_nummer')
            signalwort   = request.form.get('signalwort')

            # Ziel-Standort prüfen. Die frühere Fassung war unvollständig: eine
            # ID ohne zugehörigen Unterbereich wurde übernommen (SQLite erzwingt
            # die Fremdschlüssel nicht, sie blieb als toter Verweis stehen), und
            # ein nicht numerischer Wert wurde stillschweigend verworfen, sodass
            # der Stoff ohne Standort entstand. Jetzt melden beide Fälle einen
            # Fehler - wie /move und /copy.
            unterbereich_id, fehler = ziel_standort_pruefen(
                request.form.get('unterbereich_id'), bereiche)
            if fehler:
                flash(fehler, 'error')
                return redirect(url_for('add'))

            piktogramme_list = request.form.getlist('piktogramme')
            piktogramme = ",".join(piktogramme_list) if piktogramme_list else None
            gefahrenkategorien = request.form.get('gefahrenkategorien')
            h_saetze    = request.form.get('h_saetze')
            p_saetze    = request.form.get('p_saetze')
            lagerort    = request.form.get('lagerort')
            lagerklasse, lagerklasse_fehler = _lagerklasse_aus_formular(
                request.form.get('lagerklasse'))
            if lagerklasse_fehler:
                flash(lagerklasse_fehler, 'error')
                return redirect(url_for('add'))
            menge_str   = request.form.get('menge')
            mengeneinheit = request.form.get('mengeneinheit')
            
            # Neue Felder Section 5
            sdb_datum_str = request.form.get('sdb_datum')
            sdb_datum = None
            if sdb_datum_str:
                try:
                    sdb_datum = datetime.strptime(sdb_datum_str, '%Y-%m-%d').date()
                except ValueError:
                    pass
                    
            substitutionspruefung = request.form.get('substitutionspruefung')
            ersatzstoff = request.form.get('ersatzstoff') if substitutionspruefung == 'ja' else None
            begruendung = request.form.get('begruendung') if substitutionspruefung == 'nein' else None

            try:
                substitution_geprueft_am = _datum_aus_formular(
                    request.form.get('substitution_geprueft_am'))
            except ValueError:
                flash('Ungültiges Datum bei "Substitutionsprüfung zuletzt geprüft am".',
                      'error')
                return redirect(url_for('add'))

            menge = None
            if menge_str:
                try:
                    menge = float(menge_str.replace(',', '.'))
                except ValueError:
                    flash('Ungültiges Zahlenformat bei der Menge.', 'error')
                    return redirect(url_for('add'))

            sdb_filename = ba_filename = gb_filename = None
            if 'sicherheitsdatenblatt' in request.files:
                file = request.files['sicherheitsdatenblatt']
                if file and file.filename != '' and upload_datei_gueltig(file):
                    sdb_filename = save_file_with_stoff_name(file, name or "Gefahrstoff", "SDB")
                elif file and file.filename != '':
                    flash('Ungültiger Dateityp oder Dateiinhalt passt nicht zur Endung (Sicherheitsdatenblatt).', 'error')
                    return redirect(url_for('add'))

            if 'betriebsanweisung' in request.files:
                file = request.files['betriebsanweisung']
                if file and file.filename != '' and upload_datei_gueltig(file):
                    ba_filename = save_file_with_stoff_name(file, name or "Gefahrstoff", "BA")
                elif file and file.filename != '':
                    flash('Ungültiger Dateityp oder Dateiinhalt passt nicht zur Endung (Betriebsanweisung).', 'error')
                    return redirect(url_for('add'))

            if 'gefaehrdungsbeurteilung' in request.files:
                file = request.files['gefaehrdungsbeurteilung']
                if file and file.filename != '' and upload_datei_gueltig(file):
                    gb_filename = save_file_with_stoff_name(file, name or "Gefahrstoff", "GB")
                elif file and file.filename != '':
                    flash('Ungültiger Dateityp oder Dateiinhalt passt nicht zur Endung (Gefährdungsbeurteilung).', 'error')
                    return redirect(url_for('add'))

            neuer_stoff = Gefahrstoff(
                name=name, cas_nummer=cas_nummer, eg_nummer=eg_nummer,
                signalwort=signalwort if signalwort else None,
                piktogramme=piktogramme, gefahrenkategorien=gefahrenkategorien, h_saetze=h_saetze, p_saetze=p_saetze,
                lagerort=lagerort, lagerklasse=lagerklasse, menge=menge, mengeneinheit=mengeneinheit,
                sdb_datum=sdb_datum,
                substitutionspruefung=substitutionspruefung,
                ersatzstoff=ersatzstoff,
                begruendung=begruendung,
                substitution_geprueft_am=substitution_geprueft_am,
                sicherheitsdatenblatt=sdb_filename, betriebsanweisung=ba_filename,
                gefaehrdungsbeurteilung=gb_filename,
                unterbereich_id=unterbereich_id,
                user_id=current_user.id,
                is_approved=not is_cmr_stoff(h_saetze)
            )

            db.session.add(neuer_stoff)
            db.session.commit()
            
            log_audit_event('CREATE', 'Gefahrstoff', neuer_stoff.id, {'name': neuer_stoff.name})
            
            if not neuer_stoff.is_approved:
                flash(f'Gefahrstoff "{name}" erfolgreich hinzugefügt! Hinweis: Da es sich um einen CMR-Stoff handelt, muss er vor der Sichtbarkeit von einem Moderator/Admin freigegeben werden.', 'warning')
            else:
                flash(f'Gefahrstoff "{name}" erfolgreich hinzugefügt!', 'success')
            # Mengenschwellen des Lagerabschnitts prüfen und warnen (nicht blockieren).
            mengenschwellen_warnung_nach_speichern(neuer_stoff)
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            import traceback
            traceback.print_exc()
            app.logger.exception('Fehler beim Speichern des Gefahrstoffs')
            flash(f'Fehler beim Speichern des Gefahrstoffs. Details stehen im Server-Log.', 'error')
            return redirect(url_for('add'))

    return render_template('add.html', bereiche=bereiche)


@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_stoff(id):
    stoff = Gefahrstoff.query.get_or_404(id)
    if not can_edit_gefahrstoff(stoff):
        flash('Keine Berechtigung, diesen Gefahrstoff zu bearbeiten.', 'error')
        return redirect(url_for('index'))

    bereiche = get_accessible_bereiche()

    if request.method == 'POST':
        # Lagerklasse vor dem ersten Schreibzugriff auf das Objekt prüfen:
        # Ein späteres redirect darf keine halb geänderten Felder hinterlassen.
        lagerklasse, lagerklasse_fehler = _lagerklasse_aus_formular(
            request.form.get('lagerklasse'))
        if lagerklasse_fehler:
            flash(lagerklasse_fehler, 'error')
            return redirect(url_for('edit_stoff', id=id))

        stoff.name       = request.form.get('name')
        stoff.cas_nummer = request.form.get('cas_nummer')
        stoff.eg_nummer  = request.form.get('eg_nummer')
        signalwort       = request.form.get('signalwort')
        stoff.signalwort = signalwort if signalwort else None

        # Ziel-Standort prüfen - dieselbe Prüfung wie in /add, /move und /copy.
        unterbereich_id, fehler = ziel_standort_pruefen(
            request.form.get('unterbereich_id'), bereiche)
        if fehler:
            flash(fehler, 'error')
            return redirect(url_for('edit_stoff', id=id))
        stoff.unterbereich_id = unterbereich_id

        piktogramme_list = request.form.getlist('piktogramme')
        stoff.piktogramme = ",".join(piktogramme_list) if piktogramme_list else None
        stoff.gefahrenkategorien = request.form.get('gefahrenkategorien')
        stoff.h_saetze    = request.form.get('h_saetze')
        stoff.p_saetze    = request.form.get('p_saetze')
        stoff.lagerort    = request.form.get('lagerort')
        stoff.lagerklasse = lagerklasse
        stoff.mengeneinheit = request.form.get('mengeneinheit')
        
        # Neue Felder Section 5
        sdb_datum_str = request.form.get('sdb_datum')
        if sdb_datum_str:
            try:
                stoff.sdb_datum = datetime.strptime(sdb_datum_str, '%Y-%m-%d').date()
            except ValueError:
                stoff.sdb_datum = None
        else:
            stoff.sdb_datum = None
            
        stoff.substitutionspruefung = request.form.get('substitutionspruefung')
        stoff.ersatzstoff = request.form.get('ersatzstoff') if stoff.substitutionspruefung == 'ja' else None
        stoff.begruendung = request.form.get('begruendung') if stoff.substitutionspruefung == 'nein' else None

        try:
            stoff.substitution_geprueft_am = _datum_aus_formular(
                request.form.get('substitution_geprueft_am'))
        except ValueError:
            flash('Ungültiges Datum bei "Substitutionsprüfung zuletzt geprüft am".', 'error')
            return redirect(url_for('edit_stoff', id=id))

        menge_str = request.form.get('menge')
        if menge_str:
            try:
                stoff.menge = float(menge_str.replace(',', '.'))
            except ValueError:
                flash('Ungültiges Zahlenformat bei der Menge.', 'error')
                return redirect(url_for('edit_stoff', id=id))
        else:
            stoff.menge = None

        # Dokumente löschen
        if request.form.get('delete_sdb') == '1' and stoff.sicherheitsdatenblatt:
            try: os.remove(os.path.join(app.config['UPLOAD_FOLDER'], stoff.sicherheitsdatenblatt))
            except: pass
            stoff.sicherheitsdatenblatt = None

        if request.form.get('delete_ba') == '1' and stoff.betriebsanweisung:
            try: os.remove(os.path.join(app.config['UPLOAD_FOLDER'], stoff.betriebsanweisung))
            except: pass
            stoff.betriebsanweisung = None

        if request.form.get('delete_gb') == '1' and stoff.gefaehrdungsbeurteilung:
            try: os.remove(os.path.join(app.config['UPLOAD_FOLDER'], stoff.gefaehrdungsbeurteilung))
            except: pass
            stoff.gefaehrdungsbeurteilung = None

        # Neue Dokumente hochladen
        if 'sicherheitsdatenblatt' in request.files:
            file = request.files['sicherheitsdatenblatt']
            if file and file.filename != '' and upload_datei_gueltig(file):
                sdb_filename = save_file_with_stoff_name(file, stoff.name, "SDB")
                stoff.sicherheitsdatenblatt = sdb_filename
            elif file and file.filename != '':
                flash('Ungültiger Dateityp oder Dateiinhalt passt nicht zur Endung.', 'error')
                return redirect(url_for('edit_stoff', id=id))

        if 'betriebsanweisung' in request.files:
            file = request.files['betriebsanweisung']
            if file and file.filename != '' and upload_datei_gueltig(file):
                ba_filename = save_file_with_stoff_name(file, stoff.name, "BA")
                stoff.betriebsanweisung = ba_filename
            elif file and file.filename != '':
                flash('Ungültiger Dateityp oder Dateiinhalt passt nicht zur Endung.', 'error')
                return redirect(url_for('edit_stoff', id=id))
                
        if 'gefaehrdungsbeurteilung' in request.files:
            file = request.files['gefaehrdungsbeurteilung']
            if file and file.filename != '' and upload_datei_gueltig(file):
                gb_filename = save_file_with_stoff_name(file, stoff.name, "GB")
                stoff.gefaehrdungsbeurteilung = gb_filename
            elif file and file.filename != '':
                flash('Ungültiger Dateityp oder Dateiinhalt passt nicht zur Endung.', 'error')
                return redirect(url_for('edit_stoff', id=id))

        # Die Freigabe aendert ausschliesslich /approve bzw. /reject. Ein
        # Edit darf sie hoechstens entziehen: Wird ein freigegebener Stoff
        # durch die neuen H-Saetze zum CMR-Stoff, verliert er die Freigabe
        # und muss erneut geprueft werden. Frueher setzte der Edit sonst
        # is_approved=True - damit liess sich ein wartender CMR-Stoff durch
        # Entfernen der CMR-H-Saetze selbst freigeben.
        if is_cmr_stoff(stoff.h_saetze):
            stoff.is_approved = False

        try:
            db.session.commit()
            log_audit_event('UPDATE', 'Gefahrstoff', stoff.id, {'name': stoff.name})
            
            if not stoff.is_approved:
                flash(f'Gefahrstoff "{stoff.name}" erfolgreich aktualisiert! Hinweis: Er muss nun als CMR-Stoff neu freigegeben werden.', 'warning')
            else:
                flash(f'Gefahrstoff "{stoff.name}" erfolgreich aktualisiert!', 'success')
            # Mengenschwellen des Lagerabschnitts prüfen und warnen (nicht blockieren).
            mengenschwellen_warnung_nach_speichern(stoff)
            return redirect(url_for('view_stoff', id=stoff.id))
        except Exception as e:
            db.session.rollback()
            app.logger.exception('Fehler beim Speichern')
            flash(f'Fehler beim Speichern. Details stehen im Server-Log.', 'error')

    return render_template('edit.html', stoff=stoff, bereiche=bereiche)


@app.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_stoff(id):
    stoff = Gefahrstoff.query.get_or_404(id)
    if not can_edit_gefahrstoff(stoff):
        flash('Keine Berechtigung, diesen Gefahrstoff zu löschen.', 'error')
        return redirect(url_for('index'))
    try:
        # Soft delete
        stoff.is_deleted = True
        stoff.deleted_at = datetime.utcnow()
        db.session.commit()
        
        log_audit_event('DELETE', 'Gefahrstoff', stoff.id, {'name': stoff.name})
        
        flash(f'Gefahrstoff "{stoff.name}" wurde erfolgreich gelöscht.', 'success')
    except Exception as e:
        db.session.rollback()
        app.logger.exception('Fehler beim Löschen')
        flash(f'Fehler beim Löschen. Details stehen im Server-Log.', 'error')
    return redirect(url_for('index'))


@app.route('/restore/<int:id>', methods=['POST'])
@login_required
def restore_stoff(id):
    """Holt einen gelöschten Gefahrstoff aus dem Archiv.

    Löschen setzt seit jeher nur `is_deleted`; das Objekt blieb also erhalten,
    war aber über die Oberfläche nicht mehr erreichbar. Dieses Gegenstück gibt
    es nur für Administratoren: Wer löschen darf, ist nicht automatisch der,
    der versehentliche Löschungen rückgängig macht.

    Der Eintrag in der Historie bleibt stehen - gelöscht wurde ja -, und die
    Wiederherstellung schreibt einen eigenen hinzu. Eine Historie, die den
    Vorgang wieder ausblendet, wäre keine.
    """
    if not current_user.is_admin:
        flash('Keine Berechtigung, einen gelöschten Gefahrstoff wiederherzustellen.', 'error')
        return redirect(url_for('index'))

    stoff = Gefahrstoff.query.get_or_404(id)

    if not stoff.is_deleted:
        flash(f'„{stoff.name}" ist nicht gelöscht - nichts wiederherzustellen.', 'info')
        return redirect(url_for('audit_logs'))

    try:
        stoff.is_deleted = False
        stoff.deleted_at = None
        db.session.commit()

        log_audit_event('RESTORE', 'Gefahrstoff', stoff.id, {'name': stoff.name})
        flash(f'Gefahrstoff „{stoff.name}" wurde wiederhergestellt.', 'success')
    except Exception:
        db.session.rollback()
        app.logger.exception('Fehler beim Wiederherstellen')
        flash('Fehler beim Wiederherstellen. Details stehen im Server-Log.', 'error')
    return redirect(url_for('audit_logs'))


@app.route('/move/<int:id>', methods=['GET', 'POST'])
@login_required
def move_stoff(id):
    stoff = Gefahrstoff.query.get_or_404(id)
    if not can_edit_gefahrstoff(stoff):
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('index'))
    bereiche = get_accessible_bereiche()
    if request.method == 'POST':
        # Das Ziel wird geprüft, bevor es gespeichert wird. /add und /edit prüfen
        # an derselben Stelle gegen die zugänglichen Bereiche - /move war die
        # einzige Ausnahme, sodass sich ein Gefahrstoff mit einem selbst gebauten
        # Request in einen fremden Bereich schieben ließ.
        ziel_id, fehler = ziel_standort_pruefen(request.form.get('unterbereich_id'), bereiche)
        if fehler:
            flash(fehler, 'error')
            return redirect(url_for('move_stoff', id=id))

        alter_standort = standort_text(stoff.unterbereich_id)
        stoff.unterbereich_id = ziel_id
        try:
            db.session.commit()
            log_audit_event('MOVE', 'Gefahrstoff', stoff.id,
                            f'"{stoff.name}" verschoben: {alter_standort} -> '
                            f'{standort_text(stoff.unterbereich_id)}.')
            flash(f'Gefahrstoff "{stoff.name}" erfolgreich verschoben!', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            app.logger.exception('Fehler beim Verschieben')
            flash(f'Fehler beim Verschieben. Details stehen im Server-Log.', 'error')
    return render_template('move_copy.html', stoff=stoff, bereiche=bereiche, action='Verschieben')


@app.route('/copy/<int:id>', methods=['GET', 'POST'])
@login_required
def copy_stoff(id):
    stoff = Gefahrstoff.query.get_or_404(id)
    if not can_edit_gefahrstoff(stoff):
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('index'))
    bereiche = get_accessible_bereiche()
    if request.method == 'POST':
        # Wie bei /move: die Kopie darf nicht in einem fremden Bereich landen.
        ziel_id, fehler = ziel_standort_pruefen(request.form.get('unterbereich_id'), bereiche)
        if fehler:
            flash(fehler, 'error')
            return redirect(url_for('copy_stoff', id=id))

        neuer_stoff = Gefahrstoff(
            name=stoff.name, cas_nummer=stoff.cas_nummer, eg_nummer=stoff.eg_nummer,
            signalwort=stoff.signalwort, piktogramme=stoff.piktogramme,
            h_saetze=stoff.h_saetze, p_saetze=stoff.p_saetze,
            gefahrenkategorien=stoff.gefahrenkategorien,
            lagerort=stoff.lagerort, lagerklasse=stoff.lagerklasse,
            menge=stoff.menge, mengeneinheit=stoff.mengeneinheit,
            sdb_datum=stoff.sdb_datum,
            substitutionspruefung=stoff.substitutionspruefung,
            ersatzstoff=stoff.ersatzstoff,
            begruendung=stoff.begruendung,
            substitution_geprueft_am=stoff.substitution_geprueft_am,
            sicherheitsdatenblatt=stoff.sicherheitsdatenblatt,
            betriebsanweisung=stoff.betriebsanweisung,
            gefaehrdungsbeurteilung=stoff.gefaehrdungsbeurteilung,
            unterbereich_id=ziel_id,
            user_id=current_user.id,
            # Dieselbe Regel wie in /add. Ohne diese Zeile bekam die Kopie den
            # Spaltenstandard True und war damit sofort sichtbar - auch bei einem
            # CMR-Stoff, dessen Original auf Freigabe wartet. Damit ließ sich die
            # Freigabe umgehen, indem man den Stoff direkt kopierte.
            is_approved=not is_cmr_stoff(stoff.h_saetze)
        )
        try:
            db.session.add(neuer_stoff)
            db.session.commit()
            log_audit_event('COPY', 'Gefahrstoff', neuer_stoff.id,
                            f'"{neuer_stoff.name}" aus Gefahrstoff #{stoff.id} kopiert, '
                            f'Standort: {standort_text(neuer_stoff.unterbereich_id)}.')
            if not neuer_stoff.is_approved:
                flash(f'Gefahrstoff "{stoff.name}" kopiert. Hinweis: Da es sich um einen '
                      f'CMR-Stoff handelt, muss die Kopie vor der Sichtbarkeit von einem '
                      f'Moderator/Admin freigegeben werden.', 'warning')
            else:
                flash(f'Gefahrstoff "{stoff.name}" erfolgreich kopiert!', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            app.logger.exception('Fehler beim Kopieren')
            flash(f'Fehler beim Kopieren. Details stehen im Server-Log.', 'error')
    return render_template('move_copy.html', stoff=stoff, bereiche=bereiche, action='Kopieren')

# ─── Import ──────────────────────────────────────────────────────────────────
#
# Zwei Schritte, wie beim SDB-Import: Erst wird geprüft und angezeigt, was
# passieren würde, gespeichert wird erst nach Bestätigung. Ein Direktimport in
# einem POST wäre in einem Verzeichnis, das der Betrieb gegenüber der
# Aufsicht vertritt, nicht vertretbar - eine falsch gelesene Spalte fällt
# sonst erst beim nächsten Audit auf.
#
# Die Regeln selbst stehen in import_gefahrstoffe.py (Datei lesen, Spalten
# erkennen, Zeile prüfen). Hier bleibt, was die Datenbank braucht: Standorte
# auflösen, Duplikate finden, anlegen und protokollieren.

def _import_ordner_sicherstellen():
    os.makedirs(IMPORT_ORDNER, exist_ok=True)


def _import_pfad(token):
    return os.path.join(IMPORT_ORDNER, f'{token}.json')


def _import_aufraeumen():
    """Löscht Zwischenstände, die älter als eine Stunde sind."""
    _import_ordner_sicherstellen()
    grenze = time.time() - IMPORT_ZWISCHENSTAND_SEKUNDEN
    try:
        namen = os.listdir(IMPORT_ORDNER)
    except OSError:
        return
    for name in namen:
        pfad = os.path.join(IMPORT_ORDNER, name)
        try:
            if os.path.isfile(pfad) and os.path.getmtime(pfad) < grenze:
                os.remove(pfad)
        except OSError:
            # Ein liegengebliebener Zwischenstand ist kein Grund, den Import
            # scheitern zu lassen.
            pass


def _import_json_default(wert):
    """Datumswerte für den Zwischenstand als ISO-Text ablegen."""
    if isinstance(wert, (datetime, date)):
        return wert.isoformat()
    raise TypeError(f'{type(wert).__name__} ist nicht JSON-serialisierbar')


def _import_als_datum(wert):
    if isinstance(wert, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', wert):
        try:
            return date.fromisoformat(wert)
        except ValueError:
            return None
    return wert


def _standort_index(bereiche):
    """Zwei Register für die Standortauflösung im Import.

    'lang' enthält den vollständigen Pfad ("Bereich › Unterbereich › Kind"),
    'kurz' den namentlichen Unterbereich. Die Normalisierung entfernt
    Trennzeichen und Umlaute, damit "Labor > Schrank 2", "Labor › Schrank 2"
    und "Labor/Schrank 2" denselben Eintrag treffen.

    Ein Kurzname, der in zwei Bereichen vorkommt, wird auf None gesetzt: Dann
    ist die Angabe mehrdeutig und die Zeile bekommt einen Fehler, statt im
    falschen Bereich zu landen.
    """
    lang = {}
    kurz = {}
    for bereich in bereiche:
        unterbereiche = Unterbereich.query.filter_by(
            bereich_id=bereich.id).all()
        for unter in unterbereiche:
            lang[import_gefahrstoffe.kopf_normalisieren(
                unter.get_full_path())] = unter.id
            schluessel = import_gefahrstoffe.kopf_normalisieren(unter.name)
            if schluessel in kurz:
                if kurz[schluessel] != unter.id:
                    kurz[schluessel] = None
            else:
                kurz[schluessel] = unter.id
    return lang, kurz


def _standort_aufloeser(lang, kurz):
    def aufloesen(text):
        schluessel = import_gefahrstoffe.kopf_normalisieren(text)
        if schluessel in lang:
            return lang[schluessel], None
        if schluessel in kurz and kurz[schluessel] is not None:
            return kurz[schluessel], None
        if schluessel in kurz:
            return None, (f'Standort „{text}“ ist nicht eindeutig - bitte '
                          'Bereich und Unterbereich angeben.')
        return None, f'Standort „{text}“ wurde nicht gefunden.'
    return aufloesen


def _import_finde_duplikat(werte):
    """Vorhandener Stoff am selben Standort, gleiche CAS-Nummer oder gleicher
    Name.

    Der Standort gehört zum Schlüssel: Derselbe Stoff in zwei Bereichen ist im
    Verzeichnis ein normaler Fall (so arbeitet auch /copy), und ein Import in
    einen zweiten Standort soll diesen Eintrag nicht als Dublette abtun.
    """
    ziel = werte.get('unterbereich_id')

    def am_standort(abfrage):
        if ziel is None:
            return abfrage.filter(Gefahrstoff.unterbereich_id.is_(None))
        return abfrage.filter(Gefahrstoff.unterbereich_id == ziel)

    cas = (werte.get('cas_nummer') or '').strip()
    if cas:
        stoff = am_standort(
            Gefahrstoff.query.filter(
                Gefahrstoff.is_deleted == False,
                db.func.lower(Gefahrstoff.cas_nummer) == cas.lower())
        ).order_by(Gefahrstoff.id).first()
        if stoff is not None:
            return stoff

    name = (werte.get('name') or '').strip()
    if not name:
        return None
    return am_standort(
        Gefahrstoff.query.filter(
            Gefahrstoff.is_deleted == False,
            db.func.lower(Gefahrstoff.name) == name.lower())
    ).order_by(Gefahrstoff.id).first()


def _import_neuer_stoff(werte):
    """Baut den Gefahrstoff aus geprüften Werten - dieselben Felder wie /add."""
    return Gefahrstoff(
        name=werte.get('name'),
        cas_nummer=werte.get('cas_nummer'),
        eg_nummer=werte.get('eg_nummer'),
        signalwort=werte.get('signalwort'),
        piktogramme=werte.get('piktogramme'),
        gefahrenkategorien=werte.get('gefahrenkategorien'),
        h_saetze=werte.get('h_saetze'),
        p_saetze=werte.get('p_saetze'),
        lagerort=werte.get('lagerort'),
        lagerklasse=werte.get('lagerklasse'),
        menge=werte.get('menge'),
        mengeneinheit=werte.get('mengeneinheit'),
        sdb_datum=_import_als_datum(werte.get('sdb_datum')),
        substitutionspruefung=werte.get('substitutionspruefung'),
        ersatzstoff=werte.get('ersatzstoff'),
        begruendung=werte.get('begruendung'),
        substitution_geprueft_am=_import_als_datum(
            werte.get('substitution_geprueft_am')),
        unterbereich_id=werte.get('unterbereich_id'),
        user_id=current_user.id,
        # Dieselbe CMR-Regel wie in /add und /copy, ergänzt um die
        # CMR-Kennzeichnung der Quelldatei: Eine Liste, die CMR selbst führt,
        # nennt oft keine H-Sätze.
        is_approved=not (is_cmr_stoff(werte.get('h_saetze'))
                         or werte.get('cmr')),
    )


def _import_aktualisiere(stoff, werte):
    """Füllt leere Felder eines vorhandenen Stoffes. Rückgabe: geändert?

    Vorhandene Werte bleiben stehen - der Import ist keine Rückschreib-
    funktion für das Verzeichnis. Das entspricht dem SDB-Import, der
    Unterschiede nur als Konflikt anzeigt.
    """
    geaendert = False
    neue_h_saetze = False
    neue_cmr_angabe = bool(werte.get('cmr'))
    for feld in IMPORT_AKTUALISIERBARE_FELDER:
        neuer_wert = werte.get(feld)
        if feld in ('sdb_datum', 'substitution_geprueft_am'):
            neuer_wert = _import_als_datum(neuer_wert)
        if neuer_wert in (None, ''):
            continue
        alt = getattr(stoff, feld, None)
        if alt not in (None, ''):
            continue
        setattr(stoff, feld, neuer_wert)
        geaendert = True
        if feld == 'h_saetze':
            neue_h_saetze = True

    # Wenn erst der Import H-Sätze ergänzt und diese einen CMR-Stoff ergeben,
    # muss er vor der Sichtbarkeit freigegeben werden - sonst ließe sich die
    # Freigabepflicht über einen Nachtrag umgehen.
    if ((neue_h_saetze and is_cmr_stoff(stoff.h_saetze))
            or neue_cmr_angabe):
        if stoff.is_approved:
            stoff.is_approved = False
            geaendert = True
    return geaendert


def _import_zuordnung_anzeigen(tabelle, zuordnung):
    """Spalte → Feld für die Vorschau, in der Reihenfolge der Datei.

    Ohne diese Anzeige wäre bei einer fremden Datei nicht nachprüfbar, welche
    Spalte die App als Namen, Standort oder Menge gelesen hat. Gerade weil
    die Erkennung jetzt rät, muss das Ergebnis sichtbar sein.
    """
    anzeige = []
    for feld, index in sorted(zuordnung.items(), key=lambda paar: paar[1]):
        anzeige.append({
            'spalte': import_gefahrstoffe.spaltenname(tabelle, index),
            'feld': import_gefahrstoffe.FELDER[feld]['label'],
        })
    return anzeige


def _import_zeile_als_dict(zeile):
    return {
        'zeilennummer': zeile.zeilennummer,
        'werte': zeile.werte,
        'fehler': zeile.fehler,
        'warnungen': zeile.warnungen,
        'standort_text': zeile.standort_text,
    }


def _import_zeile_aus_dict(daten):
    return import_gefahrstoffe.PruefZeile(
        zeilennummer=daten.get('zeilennummer', 0),
        werte=daten.get('werte', {}),
        fehler=daten.get('fehler', []),
        warnungen=daten.get('warnungen', []),
        standort_text=daten.get('standort_text', ''),
    )


@app.route('/import', methods=['GET'])
@login_required
def import_seite():
    if not current_user.can_write:
        flash('Keine Schreibberechtigung (Leser-Rolle).', 'error')
        return redirect(url_for('index'))
    return render_template('import.html', bereiche=get_accessible_bereiche(),
                           vorschau=None, ziel_id=None)


@app.route('/import', methods=['POST'])
@login_required
def import_vorschau():
    if not current_user.can_write:
        flash('Keine Schreibberechtigung (Leser-Rolle).', 'error')
        return redirect(url_for('index'))

    datei = request.files.get('datei')
    if not datei or not datei.filename:
        flash('Bitte eine Datei auswählen.', 'error')
        return redirect(url_for('import_seite'))

    # Browser schicken je nach Herkunft einen Pfad mit ("C:\\fakepath\\...").
    # Für Anzeige und Endung zählt nur der Dateiname.
    anzeige_name = os.path.basename(datei.filename.replace('\\', '/'))
    endung = (anzeige_name.rsplit('.', 1)[-1].lower()
              if '.' in anzeige_name else '')
    if endung not in import_gefahrstoffe.UNTERSTUETZTE_ENDUNGEN:
        flash('Nur .xlsx und .csv werden unterstützt.', 'error')
        return redirect(url_for('import_seite'))

    bereiche = get_accessible_bereiche()
    ziel_id, fehler = ziel_standort_pruefen(
        request.form.get('unterbereich_id'), bereiche)
    if fehler:
        flash(fehler, 'error')
        return redirect(url_for('import_seite'))

    try:
        tabelle = import_gefahrstoffe.lies_datei(datei.read(), anzeige_name)
        zuordnung, _, _ = import_gefahrstoffe.erkenne_spalten(tabelle.kopf)
        # Was die Kopfzeile nicht hergibt, wird aus dem Zelleninhalt bestimmt
        # (CAS-Muster, H-Sätze, GHS-Codes, Textspalte als Name). Dateien mit
        # fremden Beschriftungen und solche ganz ohne Kopfzeile werden damit
        # lesbar, statt abgelehnt zu werden.
        zuordnung, inhalt_hinweise = import_gefahrstoffe.ergaenze_aus_inhalt(
            tabelle, zuordnung)
        tabelle.hinweise.extend(inhalt_hinweise)
        # Eine Spalte, die der Inhalt zugeordnet hat, ist nicht mehr
        # "ignoriert" - die Liste wird deshalb aus der endgültigen Zuordnung
        # neu gebildet.
        unbekannt, doppelt = import_gefahrstoffe.spalten_bericht(
            tabelle, zuordnung)
    except import_gefahrstoffe.ImportFehler as ausnahme:
        flash(str(ausnahme), 'error')
        return redirect(url_for('import_seite'))

    lang, kurz = _standort_index(bereiche)
    aufloesen = _standort_aufloeser(lang, kurz)
    zeilen = []
    for nummer, roh in import_gefahrstoffe.zeilen_als_dicts(tabelle, zuordnung):
        zeilen.append(import_gefahrstoffe.pruefe_zeile(
            roh, nummer, standort_aufloesen=aufloesen,
            standard_standort_id=ziel_id,
            standard_standort_name=standort_text(ziel_id),
            epoche=tabelle.epoche))

    import_gefahrstoffe.markiere_duplikate(zeilen)

    # Vorhandene Stoffe gleich mitschicken: Das ist die Information, die aus
    # einer Liste einen Import macht, der nicht 200 Dubletten anlegt.
    # Zusammengefasste und aufgebrauchte Zeilen werden nicht angelegt und
    # brauchen deshalb auch keinen Vergleich mit dem Bestand.
    for zeile in zeilen:
        if (not zeile.gueltig or zeile.werte.get('zusammengefasst_in')
                or zeile.werte.get('aufgebraucht')):
            continue
        stoff = _import_finde_duplikat(zeile.werte)
        if stoff is not None:
            zeile.werte['vorhanden_id'] = stoff.id
            zeile.werte['vorhanden_name'] = stoff.name
            zeile.warnungen.append(
                f'Bereits im Verzeichnis: „{stoff.name}“ (ID {stoff.id}).')

    _import_aufraeumen()
    token = secrets.token_urlsafe(24)
    zwischenstand = {
        'dateiname': anzeige_name,
        'user_id': current_user.id,
        'angelegt': datetime.utcnow().isoformat(),
        'standard_standort_id': ziel_id,
        'hinweise': tabelle.hinweise,
        'unbekannt': unbekannt,
        'doppelt': doppelt,
        'zeilen': [_import_zeile_als_dict(z) for z in zeilen],
    }
    with open(_import_pfad(token), 'w', encoding='utf-8') as datei_obj:
        json.dump(zwischenstand, datei_obj, ensure_ascii=False,
                  default=_import_json_default)

    return render_template(
        'import.html', bereiche=bereiche, ziel_id=ziel_id,
        vorschau={
            'token': token,
            'dateiname': anzeige_name,
            'ziel_name': standort_text(ziel_id),
            'hinweise': tabelle.hinweise,
            'unbekannt': unbekannt,
            'doppelt': doppelt,
            'zuordnung': _import_zuordnung_anzeigen(tabelle, zuordnung),
            'zeilen': zeilen,
            'anzahl': len(zeilen),
            'fehler_anzahl': sum(1 for z in zeilen if not z.gueltig),
            'zusammengefasst_anzahl': sum(
                1 for z in zeilen if z.werte.get('zusammengefasst_in')),
            'aufgebraucht_anzahl': sum(
                1 for z in zeilen if z.werte.get('aufgebraucht')),
            'duplikat_anzahl': sum(
                1 for z in zeilen
                if z.gueltig and z.werte.get('vorhanden_id')),
            'standort_ersatz_anzahl': sum(
                1 for z in zeilen if z.werte.get('standort_ersatz')),
        })


@app.route('/import/vorlage')
@login_required
def import_vorlage():
    if not current_user.can_write:
        flash('Keine Schreibberechtigung (Leser-Rolle).', 'error')
        return redirect(url_for('index'))
    return send_file(
        BytesIO(import_gefahrstoffe.vorlage_xlsx()),
        download_name='gefahrstoffe_import_vorlage.xlsx',
        as_attachment=True)


@app.route('/import/bestaetigen', methods=['POST'])
@login_required
def import_bestaetigen():
    if not current_user.can_write:
        flash('Keine Schreibberechtigung (Leser-Rolle).', 'error')
        return redirect(url_for('index'))

    token = request.form.get('token', '')
    if not IMPORT_TOKEN_MUSTER.fullmatch(token):
        flash('Der Import ist abgelaufen. Bitte die Datei erneut hochladen.',
              'error')
        return redirect(url_for('import_seite'))

    pfad = _import_pfad(token)
    try:
        with open(pfad, encoding='utf-8') as datei_obj:
            zwischenstand = json.load(datei_obj)
    except (OSError, ValueError):
        flash('Der Import ist abgelaufen. Bitte die Datei erneut hochladen.',
              'error')
        return redirect(url_for('import_seite'))

    # Der Zwischenstand gehört dem Benutzer, der ihn erzeugt hat. Das Token
    # allein soll nicht genügen, auch wenn es zufällig ist.
    if zwischenstand.get('user_id') != current_user.id:
        abort(403)

    strategie = request.form.get('duplikate', 'ueberspringen')
    if strategie not in ('ueberspringen', 'aktualisieren'):
        strategie = 'ueberspringen'

    rohdaten = zwischenstand.get('zeilen', [])
    auswahl = set()
    for wert in request.form.getlist('zeilen'):
        try:
            index = int(wert)
        except (TypeError, ValueError):
            continue
        if 0 <= index < len(rohdaten):
            auswahl.add(index)

    if not auswahl:
        flash('Es wurde keine Zeile zum Import ausgewählt.', 'warning')
        return redirect(url_for('import_seite'))

    zugriff_ids = {b.id for b in get_accessible_bereiche()}
    angelegt = aktualisiert = uebersprungen = abgelehnt = 0
    zusammengefasst = aufgebraucht = 0
    cmr_angelegt = 0

    try:
        for index in sorted(auswahl):
            daten = rohdaten[index]
            zeile = _import_zeile_aus_dict(daten)
            if zeile.werte.get('zusammengefasst_in'):
                zusammengefasst += 1
                continue
            if zeile.werte.get('aufgebraucht'):
                aufgebraucht += 1
                continue
            if not zeile.gueltig:
                uebersprungen += 1
                continue

            werte = zeile.werte
            if not werte.get('name'):
                abgelehnt += 1
                continue

            # Standort erneut prüfen: Zwischen Vorschau und Bestätigung können
            # Bereiche gelöscht oder entzogen worden sein.
            ziel = werte.get('unterbereich_id')
            if ziel is not None:
                unter = db.session.get(Unterbereich, ziel)
                if unter is None or unter.bereich_id not in zugriff_ids:
                    abgelehnt += 1
                    continue

            vorhanden = _import_finde_duplikat(werte)
            if vorhanden is not None:
                if strategie == 'ueberspringen':
                    uebersprungen += 1
                    continue
                if _import_aktualisiere(vorhanden, werte):
                    aktualisiert += 1
                else:
                    uebersprungen += 1
                continue

            db.session.add(_import_neuer_stoff(werte))
            angelegt += 1
            if is_cmr_stoff(werte.get('h_saetze')) or werte.get('cmr'):
                cmr_angelegt += 1

        db.session.commit()
    except Exception:
        db.session.rollback()
        app.logger.exception('Fehler beim Import')
        flash('Der Import wurde abgebrochen, es wurde nichts gespeichert.',
              'error')
        return redirect(url_for('import_seite'))

    # Erst nach dem Commit aufräumen: Scheitert der Import, bleibt der
    # Zwischenstand für einen zweiten Versuch liegen (und läuft nach einer
    # Stunde ohnehin aus).
    try:
        os.remove(pfad)
    except OSError:
        pass

    log_audit_event('IMPORT', 'Gefahrstoff', None, {
        'datei': zwischenstand.get('dateiname', ''),
        'angelegt': angelegt,
        'aktualisiert': aktualisiert,
        'uebersprungen': uebersprungen,
        'abgelehnt': abgelehnt,
        'zusammengefasst': zusammengefasst,
        'aufgebraucht': aufgebraucht,
    })

    teile = [f'{angelegt} angelegt']
    if aktualisiert:
        teile.append(f'{aktualisiert} aktualisiert')
    if zusammengefasst:
        teile.append(f'{zusammengefasst} Zeilen zu Gebinden zusammengefasst')
    if aufgebraucht:
        teile.append(f'{aufgebraucht} als aufgebraucht übersprungen')
    if uebersprungen:
        teile.append(f'{uebersprungen} übersprungen')
    if abgelehnt:
        teile.append(f'{abgelehnt} abgelehnt')
    kategorie = 'success' if angelegt or aktualisiert else 'warning'
    flash('Import abgeschlossen: ' + ', '.join(teile) + '.', kategorie)
    if cmr_angelegt:
        flash(f'{cmr_angelegt} CMR-Stoff(e) aus dem Import warten wie beim '
              'Anlegen auf die Freigabe.', 'info')
    return redirect(url_for('index'))


# ─── Export ──────────────────────────────────────────────────────────────────

@app.route('/export/excel')
@login_required
def export_excel():
    if current_user.role == 'lesen':
        flash('Keine Berechtigung zum Exportieren von Daten (Leser-Rolle).', 'error')
        return redirect(url_for('index'))
    import json
    query, _, _, error_message = get_filtered_gefahrstoff_query_for_request()
    if error_message:
        flash(error_message, 'error')
        return redirect(url_for('index'))
    stoffe = query.order_by(Gefahrstoff.name).all()
    data = []
    for s in stoffe:
        standort = f"{s.unterbereich.bereich.name} > {s.unterbereich.name}" if s.unterbereich else (s.lagerort or "-")

        # Getrennte Standortspalten für den Import. "Arbeitsbereich" bleibt
        # unverändert (zwei Ebenen, für Menschen gedacht); die neuen Spalten
        # tragen den vollständigen Pfad, sonst verlöre ein verschachtelter
        # Unterbereich beim Reimport seine oberste Ebene.
        if s.unterbereich:
            pfad_teile = s.unterbereich.get_full_path().split(' › ')
            bereich_name = pfad_teile[0]
            unterbereich_pfad = ' › '.join(pfad_teile[1:])
        else:
            bereich_name = '-'
            unterbereich_pfad = '-'
        
        piktos_str = ""
        if s.piktogramme:
            try:
                piktos_str = ", ".join(json.loads(s.piktogramme))
            except:
                piktos_str = str(s.piktogramme)
                
        data.append({
            'Name': s.name, 
            'CAS-Nummer': s.cas_nummer, 
            'EG-Nummer': s.eg_nummer,
            'Einstufung & Gefahren': s.gefahrenkategorien,
            'Piktogramme': piktos_str,
            'Signalwort': s.signalwort,
            'H-Sätze': s.h_saetze, 
            'P-Sätze': s.p_saetze,
            'Menge': f"{s.menge} {s.mengeneinheit}" if s.menge else "-",
            'Lagerklasse': s.lagerklasse,
            'Arbeitsbereich': standort,
            'Datum SDB': s.sdb_datum.strftime('%d.%m.%Y') if s.sdb_datum else "-",
            'Substitutionsprüfung': s.substitutionspruefung,
            'Ersatzstoff': s.ersatzstoff,
            'Begründung': s.begruendung,
            # Zusatzspalten, damit die exportierte Datei wieder importiert
            # werden kann (siehe import_gefahrstoffe.py).
            'Bereich': bereich_name,
            'Unterbereich': unterbereich_pfad,
            'Menge (Zahl)': s.menge,
            'Einheit': s.mengeneinheit,
        })
    df = pd.DataFrame(data)
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Gefahrstoffe')
        
        # Styling anpassen
        worksheet = writer.sheets['Gefahrstoffe']
        from openpyxl.styles import Font
        
        # Überschriften fett
        for cell in worksheet[1]:
            cell.font = Font(bold=True)
            
        # Spaltenbreiten anpassen (mit Maximalbreite)
        for col in worksheet.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                if cell.value:
                    length = len(str(cell.value))
                    if length > max_length:
                        max_length = length
                        
            # Spaltenbreite berechnen (minimale Breite, maximale Breite = 45 Zeichen für lange H-Sätze)
            adjusted_width = min(max_length + 2, 45)
            # Mindestbreite für kurze Spalten
            worksheet.column_dimensions[column].width = max(adjusted_width, 10)
            
    output.seek(0)
    return send_file(output, download_name='gefahrstoffe_export.xlsx', as_attachment=True)


@app.route('/export/pdf')
@login_required
def export_pdf():
    if current_user.role == 'lesen':
        flash('Keine Berechtigung zum Exportieren von Daten (Leser-Rolle).', 'error')
        return redirect(url_for('index'))
    from svglib.svglib import svg2rlg
    from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    import json
    import os

    query, _, _, error_message = get_filtered_gefahrstoff_query_for_request()
    if error_message:
        flash(error_message, 'error')
        return redirect(url_for('index'))
    stoffe = query.order_by(Gefahrstoff.name).all()
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=landscape(A4), leftMargin=1*cm, rightMargin=1*cm, topMargin=1*cm, bottomMargin=1*cm)
    elements = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    cell_style = ParagraphStyle('CellStyle', parent=styles['Normal'], fontSize=8, leading=10)

    elements.append(Paragraph("Gefahrstoff-Übersicht", styles['Title']))
    elements.append(Spacer(1, 10))
    
    # 6 Columns: 1:Name&CAS, 2:Einstufung, 3:Menge&LGK, 4:Standort, 5:Datum SDB, 6:Substitution
    data = [[
        Paragraph('<b>Name & Identifikation</b>', styles['Normal']), 
        Paragraph('<b>Einstufung & Gefahren</b>', styles['Normal']), 
        Paragraph('<b>Menge & LGK</b>', styles['Normal']), 
        Paragraph('<b>Arbeitsbereich</b>', styles['Normal']), 
        Paragraph('<b>Datum SDB</b>', styles['Normal']), 
        Paragraph('<b>Substitutionsprüfung</b>', styles['Normal'])
    ]]
    
    for s in stoffe:
        # Col 1: Name & CAS
        # Paragraph() wertet Mini-HTML aus. Alle Freitextfelder werden
        # escaped, sonst laesst sich ueber den Stoffnamen Markup in das PDF
        # schmuggeln (Links, Bilder).
        name_cas = f"<b>{html_escape(s.name or '')}</b><br/>"
        if s.cas_nummer:
            name_cas += f"CAS: {html_escape(s.cas_nummer)}<br/>"
        if s.eg_nummer:
            name_cas += f"EG: {html_escape(s.eg_nummer)}"
        p_name_cas = Paragraph(name_cas, cell_style)
        
        # Col 2: Einstufung (Piktogramme & H-Sätze)
        einstufung_elements = []
        if s.piktogramme:
            try:
                piktos = json.loads(s.piktogramme)
                img_elements = []
                for p in piktos:
                    svg_path = os.path.join(app.static_folder, 'pictograms', f"{p}.svg")
                    if os.path.exists(svg_path):
                        drawing = svg2rlg(svg_path)
                        if drawing:
                            scaling_factor = 20.0 / max(drawing.width, drawing.height)
                            drawing.width = drawing.width * scaling_factor
                            drawing.height = drawing.height * scaling_factor
                            drawing.scale(scaling_factor, scaling_factor)
                            img_elements.append(drawing)
                if img_elements:
                    pikto_table = Table([img_elements], colWidths=[22]*len(img_elements))
                    pikto_table.setStyle(TableStyle([
                        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), 
                        ('LEFTPADDING', (0,0), (-1,-1), 0), 
                        ('RIGHTPADDING', (0,0), (-1,-1), 2),
                        ('TOPPADDING', (0,0), (-1,-1), 0),
                        ('BOTTOMPADDING', (0,0), (-1,-1), 2)
                    ]))
                    einstufung_elements.append(pikto_table)
            except Exception as e:
                pass
        
        if s.gefahrenkategorien:
            einstufung_elements.append(
                Paragraph(html_escape(s.gefahrenkategorien), cell_style))
        if s.signalwort:
            einstufung_elements.append(
                Paragraph(f"<i>{html_escape(s.signalwort)}</i>", cell_style))
        if s.h_saetze:
            einstufung_elements.append(
                Paragraph(html_escape(s.h_saetze), cell_style))
            
        # Col 3: Menge & LGK
        menge_str = f"{s.menge} {html_escape(str(s.mengeneinheit or ''))}" if s.menge else "-"
        if s.lagerklasse:
            menge_str += f"<br/>LGK: {html_escape(str(s.lagerklasse))}"
        p_menge = Paragraph(menge_str, cell_style)
        
        # Col 4: Arbeitsbereich
        standort = (f"{html_escape(s.unterbereich.bereich.name)} > "
                    f"{html_escape(s.unterbereich.name)}"
                    if s.unterbereich else html_escape(s.lagerort or "-"))
        p_standort = Paragraph(standort, cell_style)
        
        # Col 5: Datum SDB
        sdb_datum = s.sdb_datum.strftime('%d.%m.%Y') if s.sdb_datum else "-"
        p_sdb = Paragraph(sdb_datum, cell_style)
        
        # Col 6: Substitution
        subst_str = f"<b>{html_escape(s.substitutionspruefung or '-')}</b>"
        if s.ersatzstoff:
            subst_str += f"<br/>Ersatzstoff: {html_escape(s.ersatzstoff)}"
        if s.begruendung:
            subst_str += f"<br/>Begründung: {html_escape(s.begruendung)}"
        p_subst = Paragraph(subst_str, cell_style)
        
        data.append([p_name_cas, einstufung_elements, p_menge, p_standort, p_sdb, p_subst])
        
    table = Table(data, colWidths=[130, 200, 70, 150, 70, 165])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
    ]))
    elements.append(table)
    doc.build(elements)
    output.seek(0)
    return send_file(output, download_name='gefahrstoffe_export.pdf', as_attachment=True)


@app.route('/uploads/<filename>')
@login_required
def uploaded_file(filename):
    if current_user.role == 'lesen':
        flash('Keine Berechtigung zum Herunterladen von Dokumenten (Leser-Rolle).', 'error')
        return redirect(url_for('index'))
    # Die Rolle allein genuegt nicht: sonst laedt jeder Benutzer jedes Dokument
    # herunter, auch aus Bereichen, die ihm nicht zugeordnet sind. Der
    # Dateiname muss zu einem Stoff gehoeren, den get_gefahrstoff_query()
    # fuer diesen Benutzer liefert.
    erlaubt = get_gefahrstoff_query().filter(db.or_(
        Gefahrstoff.sicherheitsdatenblatt == filename,
        Gefahrstoff.betriebsanweisung == filename,
        Gefahrstoff.gefaehrdungsbeurteilung == filename,
    )).first()
    if not erlaubt:
        # Bewusst 404 statt 403: sonst verraet die Antwort, dass es die Datei
        # gibt. Dateinamen sind aus dem Stoffnamen ableitbar.
        abort(404)
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ─── Profil & Freigaben ────────────────────────────────────────────────────────

@app.context_processor
def inject_fristen_zaehler():
    """Zähler für den Navigationseintrag „Fristen".

    Läuft bei jedem Seitenaufbau und liest dafür alle zugänglichen
    Gefahrstoffe - das ist derselbe Aufwand, den index() ohnehin hat, und
    fristen_alle() rechnet innerhalb eines Requests nur einmal. Bewusst nicht
    als eigene Abfrage nachgebaut: sonst gäbe es wieder zwei Regeln, die
    auseinanderlaufen können.
    """
    if not current_user.is_authenticated:
        return dict(fristen_count=0)
    try:
        return dict(fristen_count=len(fristen_alle()))
    except Exception as e:
        # Ein Zähler darf nie eine Seite verhindern.
        print(f"Fristenzähler nicht berechenbar: {e}")
        return dict(fristen_count=0)


@app.context_processor
def inject_mengenschwellen_zaehler():
    """Zähler für den Navigationseintrag „Mengenschwellen".

    Wie beim Fristenzähler: dieselbe Berechnung wie die Seite, einmal pro
    Request. Ein Fehler darf den Seitenaufbau nicht verhindern.
    """
    if not current_user.is_authenticated:
        return dict(mengenschwellen_count=0)
    try:
        return dict(mengenschwellen_count=len(mengenschwellen_alle()))
    except Exception as e:
        print(f"Mengenschwellen-Zähler nicht berechenbar: {e}")
        return dict(mengenschwellen_count=0)


@app.context_processor
def inject_pending_approvals():
    if current_user.is_authenticated and current_user.role in ['admin', 'moderator']:
        if current_user.is_admin:
            count = Gefahrstoff.query.filter_by(is_approved=False, is_deleted=False).count()
        else:
            owned_ids   = [b.id for b in Bereich.query.filter_by(owner_id=current_user.id).all()]
            assigned_ids = [b.id for b in current_user.assigned_bereiche.all()]
            all_ids     = list(set(owned_ids + assigned_ids))
            sub_ids     = [u.id for u in Unterbereich.query.filter(Unterbereich.bereich_id.in_(all_ids)).all()]
            count = Gefahrstoff.query.filter(
                Gefahrstoff.is_approved == False,
                Gefahrstoff.is_deleted == False,
                Gefahrstoff.unterbereich_id.in_(sub_ids)
            ).count()
        return dict(pending_approvals_count=count)
    return dict(pending_approvals_count=0)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        if current_user.auth_source == 'ldap':
            flash('Dieses Konto wird über den Verzeichnisdienst verwaltet. '
                  'Bitte ändere das Passwort dort.', 'error')
            return redirect(url_for('profile'))
        old_password    = request.form.get('old_password')
        new_password    = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        if not current_user.check_password(old_password):
            flash('Altes Passwort ist nicht korrekt.', 'error')
        elif new_password != confirm_password:
            flash('Die neuen Passwörter stimmen nicht überein.', 'error')
        elif passwort_hinweis(new_password):
            flash(passwort_hinweis(new_password), 'error')
        else:
            current_user.set_password(new_password)
            db.session.commit()
            # Die eigene Sitzung behaelt ihre Gueltigkeit, alle anderen
            # Geraete des Kontos werden abgemeldet.
            session['_session_version'] = current_user.session_version or 0
            # Wie bei der Unterschrift: nur das Ereignis, nie das Passwort.
            log_audit_event('USER_PASSWORD', 'User', current_user.id,
                            'Passwort im eigenen Profil geändert.')
            flash('Dein Passwort wurde erfolgreich geändert.', 'success')
            return redirect(url_for('profile'))
            
    pending_gefahrstoffe = []
    if current_user.role in ['admin', 'moderator']:
        if current_user.is_admin:
            pending_gefahrstoffe = Gefahrstoff.query.filter_by(is_approved=False, is_deleted=False).all()
        else:
            owned_ids   = [b.id for b in Bereich.query.filter_by(owner_id=current_user.id).all()]
            assigned_ids = [b.id for b in current_user.assigned_bereiche.all()]
            all_ids     = list(set(owned_ids + assigned_ids))
            sub_ids     = [u.id for u in Unterbereich.query.filter(Unterbereich.bereich_id.in_(all_ids)).all()]
            pending_gefahrstoffe = Gefahrstoff.query.filter(
                Gefahrstoff.is_approved == False,
                Gefahrstoff.is_deleted == False,
                Gefahrstoff.unterbereich_id.in_(sub_ids)
            ).all()

    return render_template('profile.html', pending_gefahrstoffe=pending_gefahrstoffe)

@app.route('/approve/<int:id>', methods=['POST'])
@login_required
def approve_stoff(id):
    if current_user.role not in ['admin', 'moderator']:
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('index'))
    
    stoff = Gefahrstoff.query.get_or_404(id)
    if current_user.role == 'moderator':
        if not stoff.unterbereich:
            flash('Keine Berechtigung für diesen Stoff.', 'error')
            return redirect(url_for('profile'))
        owned_ids   = [b.id for b in Bereich.query.filter_by(owner_id=current_user.id).all()]
        assigned_ids = [b.id for b in current_user.assigned_bereiche.all()]
        if stoff.unterbereich.bereich_id not in owned_ids + assigned_ids:
            flash('Keine Berechtigung für diesen Stoff.', 'error')
            return redirect(url_for('profile'))

    stoff.is_approved = True
    db.session.commit()
    log_audit_event('APPROVE', 'Gefahrstoff', stoff.id, {'name': stoff.name})
    flash(f'Gefahrstoff "{stoff.name}" wurde freigegeben.', 'success')
    # Wurde von der Detailseite freigegeben, dort bleiben; sonst zurueck zur
    # Freigabeliste. Nur relative Pfade (kein offenes Weiterleiten).
    ziel = request.form.get('next', '')
    # Nur echte lokale Pfade: '//evil.com' ist protokollrelativ und leitet auf
    # eine Fremddomain, Backslash wird von manchen Browsern wie '/' behandelt.
    if ziel.startswith('/') and not ziel.startswith('//') and '\\' not in ziel:
        return redirect(ziel)
    return redirect(url_for('profile'))

@app.route('/reject/<int:id>', methods=['POST'])
@login_required
def reject_stoff(id):
    if current_user.role not in ['admin', 'moderator']:
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('index'))
    
    stoff = Gefahrstoff.query.get_or_404(id)
    if current_user.role == 'moderator':
        if not stoff.unterbereich:
            flash('Keine Berechtigung für diesen Stoff.', 'error')
            return redirect(url_for('profile'))
        owned_ids   = [b.id for b in Bereich.query.filter_by(owner_id=current_user.id).all()]
        assigned_ids = [b.id for b in current_user.assigned_bereiche.all()]
        if stoff.unterbereich.bereich_id not in owned_ids + assigned_ids:
            flash('Keine Berechtigung für diesen Stoff.', 'error')
            return redirect(url_for('profile'))

    db.session.delete(stoff)
    db.session.commit()
    log_audit_event('REJECT', 'Gefahrstoff', id, {'name': stoff.name})
    flash(f'Gefahrstoff "{stoff.name}" wurde abgelehnt und entfernt.', 'success')
    return redirect(url_for('profile'))

# ─── Benutzerverwaltung ──────────────────────────────────────────────────────

@app.route('/users')
@login_required
def users():
    if current_user.role in ('benutzer', 'lesen'):
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('index'))

    if current_user.is_admin:
        all_users   = User.query.order_by(User.username).all()
        all_bereiche = Bereich.query.order_by(Bereich.name).all()
    else:
        # Moderator sieht nur seine angelegten Benutzer
        all_users   = User.query.filter_by(created_by=current_user.id).order_by(User.username).all()
        all_bereiche = Bereich.query.filter_by(owner_id=current_user.id).order_by(Bereich.name).all()

    return render_template('users.html', users=all_users, bereiche=all_bereiche)


@app.route('/users/create', methods=['GET', 'POST'])
@login_required
def create_user():
    if current_user.role in ('benutzer', 'lesen'):
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('index'))

    allowed_roles   = ['admin', 'moderator', 'benutzer', 'lesen'] if current_user.is_admin else ['benutzer', 'lesen']
    accessible      = get_accessible_bereiche()

    if request.method == 'POST':
        username   = request.form.get('username', '').strip()
        password   = request.form.get('password', '')
        role       = request.form.get('role', 'benutzer')
        bereich_ids = request.form.getlist('bereich_ids')

        if not username or not password:
            flash('Benutzername und Passwort sind Pflichtfelder.', 'error')
            return redirect(url_for('create_user'))

        if passwort_hinweis(password):
            flash(passwort_hinweis(password), 'error')
            return redirect(url_for('create_user'))

        if role not in allowed_roles:
            flash('Ungültige Rolle.', 'error')
            return redirect(url_for('create_user'))

        if User.query.filter_by(username=username).first():
            flash('Dieser Benutzername ist bereits vergeben.', 'error')
            return redirect(url_for('create_user'))

        new_user = User(username=username, role=role, created_by=current_user.id)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.flush()  # ID generieren

        # Bereiche zuweisen
        if role in ['benutzer', 'moderator', 'lesen']:
            if current_user.role == 'moderator' and role in ['benutzer', 'lesen']:
                # Automatisch alle eigenen Bereiche zuweisen
                for b in accessible:
                    new_user.assigned_bereiche.append(b)
            elif current_user.is_admin:
                # Admin: manuelle Auswahl
                for bid in bereich_ids:
                    b = Bereich.query.get(int(bid))
                    if b:
                        new_user.assigned_bereiche.append(b)

        try:
            db.session.commit()
            log_audit_event('USER_CREATE', 'User', new_user.id,
                            f'Benutzer "{username}" angelegt (Rolle: {role}).')
            flash(f'Benutzer "{username}" erfolgreich angelegt!', 'success')
            return redirect(url_for('users'))
        except Exception as e:
            db.session.rollback()
            app.logger.exception('Fehler')
            flash(f'Fehler. Details stehen im Server-Log.', 'error')

    return render_template('create_user.html', allowed_roles=allowed_roles, bereiche=accessible)


@app.route('/users/set_role/<int:id>', methods=['POST'])
@login_required
def set_role(id):
    if current_user.role in ('benutzer', 'lesen'):
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('index'))

    user = User.query.get_or_404(id)
    if user.username == 'admin':
        flash('Der Haupt-Admin-Account kann nicht geändert werden.', 'error')
        return redirect(url_for('users'))

    if current_user.role == 'moderator' and user.created_by != current_user.id:
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('users'))

    allowed_roles = ['admin', 'moderator', 'benutzer', 'lesen'] if current_user.is_admin else ['benutzer', 'lesen']
    new_role = request.form.get('role')
    if new_role not in allowed_roles:
        flash('Ungültige Rolle.', 'error')
        return redirect(url_for('users'))

    # Ein Moderator darf keinen Administrator anfassen. Erreichbar ist das,
    # weil ein Administrator einen vom Moderator angelegten Benutzer später zum
    # Administrator machen kann - über created_by bleibt der Moderator dann
    # "Eigentümer" eines Kontos, das er nicht mehr verwalten dürfen soll.
    if not current_user.is_admin and user.role == 'admin':
        flash('Administratoren können nur von Administratoren geändert werden.', 'error')
        return redirect(url_for('users'))

    if new_role != 'admin' and is_last_admin(user):
        flash('Der letzte Administrator kann nicht degradiert werden.', 'error')
        return redirect(url_for('users'))

    alte_rolle = user.role
    user.role = new_role
    db.session.commit()
    log_audit_event('USER_ROLE', 'User', user.id,
                    f'Rolle von "{user.username}" von "{alte_rolle}" auf "{new_role}" geändert.')
    flash(f'Rolle von "{user.username}" auf "{new_role}" gesetzt.', 'success')
    return redirect(url_for('users'))


@app.route('/users/assign_bereiche/<int:id>', methods=['POST'])
@login_required
def assign_bereiche(id):
    if current_user.role in ('benutzer', 'lesen'):
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('index'))

    user = User.query.get_or_404(id)
    if current_user.role == 'moderator' and user.created_by != current_user.id:
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('users'))

    bereich_ids  = [int(x) for x in request.form.getlist('bereich_ids')]
    accessible   = get_accessible_bereiche()
    accessible_ids = {b.id for b in accessible}

    # Bestehende Zuweisungen in zugänglichen Bereichen entfernen, dann neu setzen
    vorher = {b.name for b in user.assigned_bereiche.all()}
    current_assignments = user.assigned_bereiche.all()
    for b in current_assignments:
        if b.id in accessible_ids:
            user.assigned_bereiche.remove(b)

    for bid in bereich_ids:
        if bid in accessible_ids:
            b = Bereich.query.get(bid)
            if b:
                user.assigned_bereiche.append(b)

    db.session.commit()
    nachher = {b.name for b in user.assigned_bereiche.all()}
    log_audit_event('USER_BEREICHE', 'User', user.id,
                    f'Bereichszuweisung für "{user.username}": '
                    f'{", ".join(sorted(vorher)) or "keine"} -> '
                    f'{", ".join(sorted(nachher)) or "keine"}.')
    flash(f'Bereichszuweisung für "{user.username}" aktualisiert.', 'success')
    return redirect(url_for('users'))


@app.route('/users/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_user(id):
    if current_user.role in ('benutzer', 'lesen'):
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('index'))

    user = User.query.get_or_404(id)
    
    if user.username == 'admin' and current_user.username != 'admin':
        flash('Der Haupt-Admin kann nicht bearbeitet werden.', 'error')
        return redirect(url_for('users'))
        
    if current_user.role == 'moderator' and user.created_by != current_user.id:
        flash('Keine Berechtigung, diesen Benutzer zu bearbeiten.', 'error')
        return redirect(url_for('users'))

    if not current_user.is_admin and user.role == 'admin':
        flash('Administratoren können nur von Administratoren bearbeitet werden.', 'error')
        return redirect(url_for('users'))

    allowed_roles = ['admin', 'moderator', 'benutzer', 'lesen'] if current_user.is_admin else ['benutzer', 'lesen']
    accessible = get_accessible_bereiche()

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', user.role)
        bereich_ids = request.form.getlist('bereich_ids')

        if not username:
            flash('Benutzername ist ein Pflichtfeld.', 'error')
            return redirect(url_for('edit_user', id=id))

        # Dieselbe Mindestlaenge wie bei Registrierung, Benutzeranlage und
        # eigenem Passwortwechsel. Ohne diese Pruefung liess sich die Policy
        # umgehen, indem ein Administrator (oder ein Moderator fuer selbst
        # angelegte Benutzer) ein Ein-Zeichen-Passwort setzte.
        if password and passwort_hinweis(password):
            flash(passwort_hinweis(password), 'error')
            return redirect(url_for('edit_user', id=id))

        if role not in allowed_roles:
            role = user.role
            
        # Check if username exists and is not the current user
        existing = User.query.filter_by(username=username).first()
        if existing and existing.id != user.id:
            flash('Dieser Benutzername ist bereits vergeben.', 'error')
            return redirect(url_for('edit_user', id=id))

        # Ausgangszustand für die Systemhistorie festhalten, bevor die Felder
        # überschrieben werden. Das Passwort wird dort nur als Ereignis vermerkt,
        # nie im Klartext - es ist wie die Unterschrift ein personenbezogenes
        # Datum und gehört nicht in die Historie.
        alte_werte = (user.username, user.role)
        vorher_bereiche = {b.name for b in user.assigned_bereiche.all()}

        user.username = username
        if user.username != 'admin':
            if role != 'admin' and is_last_admin(user):
                flash('Der letzte Administrator kann nicht degradiert werden.', 'error')
                return redirect(url_for('edit_user', id=id))
            user.role = role
            
        if password:
            user.set_password(password)

        if current_user.is_admin and role in ['benutzer', 'moderator']:
            accessible_ids = {b.id for b in accessible}
            current_assignments = user.assigned_bereiche.all()
            for b in current_assignments:
                if b.id in accessible_ids:
                    user.assigned_bereiche.remove(b)

            for bid in bereich_ids:
                if int(bid) in accessible_ids:
                    b = Bereich.query.get(int(bid))
                    if b:
                        user.assigned_bereiche.append(b)

        try:
            db.session.commit()
            aenderungen = []
            if alte_werte[0] != user.username:
                aenderungen.append(f'Benutzername "{alte_werte[0]}" -> "{user.username}"')
            if alte_werte[1] != user.role:
                aenderungen.append(f'Rolle "{alte_werte[1]}" -> "{user.role}"')
            if password:
                aenderungen.append('Passwort neu gesetzt')
            nachher_bereiche = {b.name for b in user.assigned_bereiche.all()}
            if vorher_bereiche != nachher_bereiche:
                aenderungen.append(
                    f'Bereiche: {", ".join(sorted(vorher_bereiche)) or "keine"} -> '
                    f'{", ".join(sorted(nachher_bereiche)) or "keine"}')
            log_audit_event('USER_UPDATE', 'User', user.id,
                            '; '.join(aenderungen) if aenderungen else 'Ohne inhaltliche Änderung.')
            flash(f'Benutzer "{username}" erfolgreich aktualisiert!', 'success')
            return redirect(url_for('users'))
        except Exception as e:
            db.session.rollback()
            app.logger.exception('Fehler')
            flash(f'Fehler. Details stehen im Server-Log.', 'error')

    return render_template('edit_user.html', user=user, allowed_roles=allowed_roles, bereiche=accessible)

@app.route('/users/delete/<int:id>', methods=['POST'])
@login_required
def delete_user(id):
    if current_user.role in ('benutzer', 'lesen'):
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('index'))

    user = User.query.get_or_404(id)
    if user.username == 'admin':
        flash('Der Haupt-Admin Account kann nicht gelöscht werden.', 'error')
        return redirect(url_for('users'))
    if user.id == current_user.id:
        flash('Du kannst nicht deinen eigenen Account löschen.', 'error')
        return redirect(url_for('users'))
    if user.role == 'moderator' and not current_user.is_admin:
        flash('Moderatoren können nur durch den Administrator gelöscht werden.', 'error')
        return redirect(url_for('users'))
    if current_user.role == 'moderator' and user.created_by != current_user.id:
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('users'))

    if not current_user.is_admin and user.role == 'admin':
        flash('Administratoren können nur von Administratoren gelöscht werden.', 'error')
        return redirect(url_for('users'))

    # Doppelt abgesichert: nach der Rollenprüfung oben kann hier nur noch ein
    # Administrator stehen, der einen anderen Administrator löscht - dann gibt es
    # aber mindestens zwei. Die Zeile greift, falls die Prüfung oben später
    # einmal verändert wird.
    if is_last_admin(user):
        flash('Der letzte Administrator kann nicht gelöscht werden.', 'error')
        return redirect(url_for('users'))

    # Name und Rolle vor dem Löschen sichern: die Meldung und der Eintrag in der
    # Systemhistorie sollen nicht von einem bereits gelöschten Objekt abhängen.
    # Der Name steht mit im Eintrag, weil die Zeile selbst danach verschwindet.
    geloeschter_name = user.username
    geloeschte_rolle = user.role
    geloeschte_id     = user.id

    db.session.delete(user)
    db.session.commit()
    log_audit_event('USER_DELETE', 'User', geloeschte_id,
                    f'Benutzer "{geloeschter_name}" (Rolle: {geloeschte_rolle}) gelöscht.')
    # Der Loescheintrag oben nennt den Namen noch im Klartext, damit die
    # Meldung nicht von einem bereits geloeschten Objekt abhaengt. Danach
    # werden alle Eintraege dieses Kontos - einschliesslich dieses einen -
    # pseudonymisiert (F-32).
    _pseudonymisiere_audit_eintraege(geloeschte_id, geloeschter_name)
    flash(f'Benutzer "{geloeschter_name}" wurde gelöscht.', 'info')
    return redirect(url_for('users'))

# ─── Datenbank-Init & Migration ──────────────────────────────────────────────

def migrate_database():
    """Fügt neue Spalten zu bestehenden Tabellen hinzu, ohne Daten zu verlieren."""
    with db.engine.connect() as conn:
        # User-Tabelle
        user_cols = [row[1] for row in conn.execute(text("PRAGMA table_info(user)"))]
        if 'role' not in user_cols:
            conn.execute(text("ALTER TABLE user ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'benutzer'"))
            conn.execute(text("UPDATE user SET role = 'admin' WHERE is_admin = 1"))
            conn.commit()
        if 'created_by' not in user_cols:
            conn.execute(text("ALTER TABLE user ADD COLUMN created_by INTEGER REFERENCES user(id)"))
            conn.commit()

        # Bereich-Tabelle
        bereich_cols = [row[1] for row in conn.execute(text("PRAGMA table_info(bereich)"))]
        if 'owner_id' not in bereich_cols:
            conn.execute(text("ALTER TABLE bereich ADD COLUMN owner_id INTEGER REFERENCES user(id)"))
            # Bestehende Bereiche dem Admin zuweisen
            conn.execute(text(
                "UPDATE bereich SET owner_id = (SELECT id FROM user WHERE role = 'admin' LIMIT 1)"
            ))
            conn.commit()
            
        # Gefahrstoff-Tabelle
        stoff_cols = [row[1] for row in conn.execute(text("PRAGMA table_info(gefahrstoff)"))]
        if 'gefaehrdungsbeurteilung' not in stoff_cols:
            conn.execute(text("ALTER TABLE gefahrstoff ADD COLUMN gefaehrdungsbeurteilung VARCHAR(200)"))
            conn.commit()
        if 'sdb_datum' not in stoff_cols:
            conn.execute(text("ALTER TABLE gefahrstoff ADD COLUMN sdb_datum DATE"))
            conn.execute(text("ALTER TABLE gefahrstoff ADD COLUMN substitutionspruefung VARCHAR(10)"))
            conn.execute(text("ALTER TABLE gefahrstoff ADD COLUMN ersatzstoff VARCHAR(200)"))
            conn.execute(text("ALTER TABLE gefahrstoff ADD COLUMN begruendung VARCHAR(500)"))
            conn.commit()
            
        # Unterbereich-Tabelle
        ub_cols = [row[1] for row in conn.execute(text("PRAGMA table_info(unterbereich)"))]
        if 'parent_id' not in ub_cols:
            conn.execute(text("ALTER TABLE unterbereich ADD COLUMN parent_id INTEGER REFERENCES unterbereich(id)"))
            conn.commit()


with app.app_context():
    try:
        db.create_all()
    except Exception as e:
        print(f"create_all note: {e}")
    migrate_database()

def _sdb_pdf_auswerten(daten):
    """Liest Seitentext und Tabellen aus einem SDB-PDF.

    Text seitenweise holen und Tabellen nur dort, wo sie fachlich relevant
    sind (Einstufung, Zusammensetzung). extract_tables() ist teuer; auf
    jeder Seite aufzurufen kostet mehr Zeit als der gesamte uebrige Import.
    """
    seiten, tabellen = [], []
    with pdfplumber.open(BytesIO(daten)) as pdf:
        seitenzahl = len(pdf.pages)
        if seitenzahl > PDF_MAX_SEITEN:
            return {
                'fehler': f'Das PDF hat {seitenzahl} Seiten; erlaubt sind '
                          f'höchstens {PDF_MAX_SEITEN}.'
            }
        for nummer, page in enumerate(pdf.pages[:15]):
            text = page.extract_text() or ''
            seiten.append(text)
            if (nummer < 6 and len(tabellen) < 12
                    and any(k in text.lower() for k in (
                        'einstufung', 'zusammensetzung', 'classification',
                        'composition'))):
                try:
                    tabellen.extend(page.extract_tables() or [])
                except Exception:
                    pass
    return {'seiten': seiten, 'tabellen': tabellen}


def pdf_seiten_auslesen(daten):
    """Wertet ein SDB-PDF mit Seiten- und Zeitlimit aus.

    Gibt (ergebnis, fehler) zurueck. Bei einer Zeitueberschreitung laeuft der
    Arbeits-Thread als Daemon weiter, die Anfrage wird aber sofort beantwortet
    - ein einzelnes PDF blockiert damit keinen Waitress-Thread dauerhaft.
    """
    ergebnis = {}
    fehler = {}

    def _lauf():
        try:
            ergebnis['wert'] = _sdb_pdf_auswerten(daten)
        except Exception as exc:      # Meldung wird vom Aufrufer uebersetzt
            fehler['wert'] = exc

    lauf = threading.Thread(target=_lauf, daemon=True)
    lauf.start()
    lauf.join(PDF_MAX_PARSE_SEKUNDEN)
    if lauf.is_alive():
        return None, 'zeitlimit'
    if 'wert' in fehler:
        return None, fehler['wert']
    return ergebnis.get('wert'), None


@app.route('/api/parse_sdb', methods=['POST'])
@login_required
def parse_sdb():
    if not current_user.can_write:
        return {'error': 'Keine Schreibberechtigung (Leser-Rolle)'}, 403

    if 'file' not in request.files:
        return {'error': 'Keine Datei hochgeladen'}, 400

    file = request.files['file']
    if file.filename == '':
        return {'error': 'Keine Datei ausgewählt'}, 400

    if not file.filename.lower().endswith('.pdf'):
        return {'error': 'Bitte eine PDF-Datei hochladen'}, 400

    daten = file.read()
    if not signatur_passt(daten, 'pdf'):
        return {'error': 'Die Datei ist leer oder kein gültiges PDF.'}, 400

    auswertung, fehler = pdf_seiten_auslesen(daten)
    if fehler == 'zeitlimit':
        app.logger.warning(
            'SDB-PDF: Zeitlimit von %s Sekunden ueberschritten',
            PDF_MAX_PARSE_SEKUNDEN)
        return {
            'error': 'Die Auswertung des PDFs hat das Zeitlimit von '
                     f'{PDF_MAX_PARSE_SEKUNDEN} Sekunden überschritten.'
        }, 400
    if fehler is not None:
        # Die Meldung von pdfminer ("No /Root object!") ist für den Nutzer
        # wertlos und nennt Interna. Sie geht ins Log, nicht ins Formular.
        app.logger.warning('SDB-PDF nicht lesbar: %s', fehler)
        return {
            'error': 'Das PDF konnte nicht geöffnet werden. Ist die Datei '
                     'beschädigt oder passwortgeschützt?'
        }, 400

    if auswertung.get('fehler'):
        return {'error': auswertung['fehler']}, 400

    ergebnis = sdb_parser.analysiere(auswertung['seiten'],
                                     auswertung['tabellen'])
    if not ergebnis.get('success'):
        return ergebnis, 422
    return ergebnis

@app.route('/audit_logs')
@login_required
def audit_logs():
    if not current_user.is_admin:
        flash('Keine Berechtigung für diese Seite.', 'error')
        return redirect(url_for('index'))
    
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(100).all()

    # Welche gelöschten Stoffe lassen sich noch zurückholen? Nur die bekommen
    # in der Historie einen Knopf; ein Knopf, der auf einen längst entfernten
    # Datensatz zeigt, wäre ein Versprechen ohne Deckung.
    wiederherstellbar = {
        zeile.id for zeile in
        db.session.query(Gefahrstoff.id).filter(Gefahrstoff.is_deleted == True).all()
    }

    return render_template('audit_logs.html', logs=logs,
                           wiederherstellbar=wiederherstellbar)

@app.route('/admin/system')
@login_required
def admin_system():
    if not current_user.is_admin:
        flash('Keine Berechtigung für diese Seite.', 'error')
        return redirect(url_for('index'))
    
    try:
        remote_url = subprocess.check_output(['git', 'config', '--get', 'remote.origin.url'], stderr=subprocess.STDOUT).decode('utf-8').strip()
    except Exception:
        remote_url = "https://github.com/Donmeusi/gefahrstoffverzeichnis"
        
    updates_available = False
    local_commit = "Unbekannt"
    remote_commit = "Unbekannt"
    current_branch = "main"
    try:
        current_branch = subprocess.check_output(['git', 'rev-parse', '--abbrev-ref', 'HEAD'], stderr=subprocess.STDOUT).decode('utf-8').strip()
        subprocess.check_call([*GIT_HART, 'fetch'], stderr=subprocess.STDOUT,
                              timeout=120)
        local_commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], stderr=subprocess.STDOUT).decode('utf-8').strip()[:7]
        remote_commit = subprocess.check_output(['git', 'rev-parse', f'origin/{current_branch}'], stderr=subprocess.STDOUT).decode('utf-8').strip()[:7]
        if local_commit != remote_commit:
            updates_available = True
    except Exception as e:
        pass

    return render_template('admin_system.html', remote_url=remote_url, local_commit=local_commit, remote_commit=remote_commit, updates_available=updates_available, current_branch=current_branch)

@app.route('/admin/system/update_repo', methods=['POST'])
@login_required
def update_repo():
    if not current_user.is_admin:
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('index'))
    new_url = (request.form.get('repo_url', '').strip() or UPDATE_REPO_URL).rstrip('/')
    # Nur das konfigurierte Repository. Ohne diese Prüfung konnte ein
    # Admin-Konto über "eigenes Repo + Update" beliebigen Code ausführen.
    if new_url != UPDATE_REPO_URL:
        flash('Diese Repository-URL ist nicht zugelassen. Erlaubt ist nur '
              f'{UPDATE_REPO_URL} (änderbar über UPDATE_REPO_URL in der .env).',
              'error')
        return redirect(url_for('admin_system'))
    erfolg = False
    try:
        subprocess.check_call([*GIT_HART, 'remote', 'set-url', 'origin', '--', new_url],
                              stderr=subprocess.STDOUT)
        flash('Repository-URL erfolgreich aktualisiert.', 'success')
        erfolg = True
    except subprocess.CalledProcessError:
        try:
            subprocess.check_call([*GIT_HART, 'remote', 'add', 'origin', '--', new_url],
                                  stderr=subprocess.STDOUT)
            flash('Repository-URL erfolgreich hinzugefügt.', 'success')
            erfolg = True
        except Exception as e:
            flash(f'Fehler beim Setzen der URL: {e}', 'error')
    except Exception as e:
        flash(f'Ein unerwarteter Fehler ist aufgetreten: {e}', 'error')

    # Nur der erfolgreiche Fall wird protokolliert. Das Ziel der URL bestimmt,
    # woher künftige Updates kommen - das ist eine sicherheitsrelevante Angabe.
    if erfolg:
        log_audit_event('SYSTEM_UPDATE', 'System', None,
                        f'Repository-URL auf "{new_url}" gesetzt.')

    return redirect(url_for('admin_system'))

@app.route('/admin/system/do_update', methods=['POST'])
@login_required
def do_update():
    if not current_user.is_admin:
        flash('Keine Berechtigung.', 'error')
        return redirect(url_for('index'))
    target_branch = request.form.get('target_branch', '').strip() or None
    if target_branch and not BRANCH_MUSTER.fullmatch(target_branch):
        flash('Ungültiger Branch-Name.', 'error')
        return redirect(url_for('admin_system'))

    # Vor dem Start des Threads protokollieren, nicht darin: der Update-Thread
    # beendet den Prozess am Ende mit os._exit(0), ein Eintrag aus dem Thread
    # ginge dabei verloren.
    log_audit_event('SYSTEM_UPDATE', 'System', None,
                    f'Update ausgelöst (Ziel-Branch: {target_branch or "unverändert"}).')

    def trigger_update_script():
        import time, os, subprocess
        time.sleep(2)

        # Umgebungsvariable mit Ziel-Branch setzen
        env = os.environ.copy()
        if target_branch:
            env['TARGET_BRANCH'] = target_branch

        if os.environ.get('RUNNING_IN_DOCKER') == 'true':
            # In Docker: Backup DB, branch wechseln, git pull, dann exit.
            db_path = os.path.join(app_data_dir, "gefahrstoffe.db")
            if os.path.exists(db_path):
                backup_dir = os.path.join(app_data_dir, "backups")
                os.makedirs(backup_dir, exist_ok=True)
                import shutil
                from datetime import datetime
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                shutil.copy(db_path, os.path.join(backup_dir, f"gefahrstoffe_{timestamp}.db"))

            if target_branch:
                subprocess.run([*GIT_HART, "fetch"], timeout=120)
                subprocess.run([*GIT_HART, "checkout", target_branch], timeout=60)
            subprocess.run([*GIT_HART, "pull"], timeout=300)
        else:
            import platform
            if platform.system() == "Windows":
                subprocess.Popen(["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", "update.ps1"], env=env)
            else:
                subprocess.Popen(["bash", "update.sh"], env=env)

        os._exit(0)
        
    import threading
    threading.Thread(target=trigger_update_script).start()
    
    flash('Update wird im Hintergrund ausgeführt. Der Server startet neu.', 'success')
    return redirect(url_for('index'))


# ─── PubChem-Hilfen für den Autofill ─────────────────────────────────────────

def pubchem_bevorzugte_referenz(info_liste, quellen):
    """Waehlt unter mehreren Quellenangaben die EU-Referenz.

    ⚠️ Nötig, weil PubChem zu einer CAS-Nummer Einstufungen aus verschiedenen
    Rechtsräumen führt: zu Salzsäure steht dort neben der VO (EG) 1272/2008
    auch japanisches Recht (NITE-CMC) mit H330, H334, H370 und H372. Ohne diese
    Wahl landete je nach Stoff irgendeine Jurisdiktion im Verzeichnis.
    Reihenfolge: EU-Quelle, sonst die erste genannte, sonst None.
    """
    eu, alle = [], []
    for info in info_liste:
        nummer = info.get('ReferenceNumber')
        if not nummer:
            continue
        if nummer not in alle:
            alle.append(nummer)
        name = quellen.get(nummer, '')
        if any(m in name for m in ('EU', 'European', 'ECHA', '1272/2008')):
            if nummer not in eu:
                eu.append(nummer)
    return (eu or alle or [None])[0]


def pubchem_p_saetze(cid):
    """Die P-Satz-Codes eines Stoffes aus PubChem.

    P-Sätze sind **nicht** harmonisiert - sie werden vom Hersteller ausgewählt,
    dafür gibt es keine amtliche Liste. Sie kommen deshalb weiter von dort.
    Gibt bei jedem Fehler eine leere Liste zurück: die P-Sätze sind Zugabe und
    dürfen den Autofill nicht scheitern lassen.
    """
    url = (f'https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}'
           '/JSON/?heading=Safety+and+Hazards')
    try:
        res = json.loads(urllib.request.urlopen(url, timeout=5).read())
    except Exception:
        return []

    record = res.get('Record', {})
    quellen = {r.get('ReferenceNumber'): r.get('SourceName', '')
               for r in record.get('Reference', [])}
    codes = []
    for sec in record.get('Section', []):
        if sec.get('TOCHeading') != 'Safety and Hazards':
            continue
        for s1 in sec.get('Section', []):
            if s1.get('TOCHeading') != 'Hazards Identification':
                continue
            for s2 in s1.get('Section', []):
                if s2.get('TOCHeading') != 'GHS Classification':
                    continue
                info_liste = s2.get('Information', [])
                best = pubchem_bevorzugte_referenz(info_liste, quellen)
                for info in info_liste:
                    if info.get('Name') != 'Precautionary Statement Codes':
                        continue
                    if best and info.get('ReferenceNumber') != best:
                        continue
                    for m in info.get('Value', {}).get('StringWithMarkup', []):
                        codes += re.findall(r'P\d{3}[a-zA-Z]*', m.get('String', ''))
    return codes


@app.route('/api/autofill/<cas_nummer>')
@login_required
def api_autofill(cas_nummer):
    if not current_user.can_write:
        return jsonify({'error': 'Keine Schreibberechtigung (Leser-Rolle)'}), 403

    import urllib.request
    import urllib.parse
    import json
    import re
    
    cas = cas_nummer.strip()
    if not cas:
        return jsonify({'error': 'Keine CAS-Nummer angegeben'}), 400
    # Die Nummer landet in einer SPARQL-Abfrage. Ohne diese Pruefung laesst
    # sich die Abfrage mit einem Anfuehrungszeichen verlassen und der Server
    # als Sprungbrett fuer beliebige Wikidata-Abfragen benutzen.
    if not re.fullmatch(r'\d{2,7}-\d{2}-\d', cas):
        return jsonify({'error': 'Ungueltige CAS-Nummer'}), 400
        
    try:
        # 1) Amtliche harmonisierte Einstufung aus Anhang VI der CLP-VO. Die
        # Tabelle liegt lokal (echa_anhang_vi.json, erzeugt von
        # werkzeuge/echa_import.py) und braucht kein Netz. Steht der Stoff
        # darin, gilt sie - das Piktogramm folgt nach CLP aus der
        # Gefahrenklasse, nicht aus dem H-Satz, und ist aus den H-Saetzen
        # allein nicht immer herzuleiten.
        echa = echa_anhang_vi.eintrag(cas=cas)

        # 2) PubChem liefert weiter die P-Saetze. Die sind nicht harmonisiert,
        # sondern werden vom Hersteller ausgewaehlt - dafuer gibt es keine
        # amtliche Liste. Ausserdem dient PubChem als Rueckfall, wenn der Stoff
        # nicht in Anhang VI steht (selbsteingestufte Stoffe).
        cid = None
        url1 = f'https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{urllib.parse.quote(cas)}/cids/JSON'
        try:
            req1 = urllib.request.urlopen(url1, timeout=5)
            res1 = json.loads(req1.read())
            cid = res1['IdentifierList']['CID'][0]
        except Exception:
            cid = None

        if cid is None and not echa:
            return jsonify({'error': 'CAS-Nummer ist weder in Anhang VI der '
                                     'CLP-Verordnung noch bei PubChem zu finden.'}), 404

        name = ""
        if cid is not None:
            name_url = f'https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/property/Title/JSON'
            try:
                name_req = urllib.request.urlopen(name_url, timeout=5)
                name_res = json.loads(name_req.read())
                name = name_res['PropertyTable']['Properties'][0]['Title']
            except Exception:
                name = ""

        # Deutsche Bezeichnung aus Wikidata. Die Namen in der ECHA-Tabelle sind
        # englisch ("hydrogen chloride"), PubChem kennt ebenfalls nur englische.
        # Die Abfrage ist Beiwerk: liefert sie nichts - kein Netz, kein
        # Wikidata-Eintrag, eine Drosselung -, bleibt es beim Namen aus der
        # amtlichen Tabelle bzw. bei PubChem. Welcher der Treffer passt,
        # entscheidet der Nutzer (mehrere gibt es z. B. bei Salzsaeure: Gas und
        # waessrige Loesung); hier wird nur sortiert.
        namen = wikidata.namen_zu_cas(cas, cid)
        quelle = 'wikidata'
        if namen:
            name = namen[0]['name']
        elif echa:
            name = echa.get('n', '')
            quelle = 'echa'
        else:
            quelle = 'pubchem'

        # 3) Gefahrendaten. Steht der Stoff in Anhang VI, kommen H-Saetze,
        # Gefahrenkategorien, Piktogramme und Signalwort von dort; die
        # P-Saetze weiter aus PubChem.
        if echa:
            werte = echa_anhang_vi.formularwerte(echa)
            p_saetze = []
            if cid is not None:
                p_saetze = pubchem_p_saetze(cid)
            return jsonify({
                'name': name,
                'namen': namen,
                'name_quelle': quelle,
                'h_saetze': werte['h_saetze'],
                'p_saetze': ', '.join(sorted(set(p_saetze))),
                'piktogramme': werte['piktogramme'],
                'signalwort': werte['signalwort'],
                'gefahrenkategorien': werte['gefahrenkategorien'],
                'unbekannte_h_saetze': [],
                'quelle': 'echa',
                'index_nummer': werte['index_nummer'],
                'atp': werte['atp'],
            })

        url2 = f'https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}/JSON/?heading=Safety+and+Hazards'
        try:
            req2 = urllib.request.urlopen(url2, timeout=5)
            res2 = json.loads(req2.read())
        except Exception:
            return jsonify({'error': 'Keine GHS-Gefahrstoffdaten bei PubChem hinterlegt.'}), 404
            
        ghs_data = {
            'name': name,
            # Alle deutschen Bezeichnungen zur Auswahl; 'name' ist der erste
            # (nach PubChem-Kennung passende) Treffer, damit aeltere Aufrufer
            # unveraendert weiterarbeiten.
            'namen': namen,
            # 'wikidata' (deutsch) oder 'pubchem' (dann ist der Name englisch)
            'name_quelle': quelle,
            'signalwort': '',
            'h_saetze': [],
            'p_saetze': [],
            'piktogramme': [],
            'unbekannte_h_saetze': [],
            # Der Stoff steht nicht in Anhang VI: Hier ist die Ableitung aus
            # den H-Saetzen die einzige Quelle, und Gefahrenkategorien liefert
            # PubChem nicht in der Notation des Verzeichnisses.
            'gefahrenkategorien': '',
            'quelle': 'pubchem',
        }
        # PubChem-Piktogramme getrennt sammeln: sie sind nur noch Rueckfall
        # fuer Codes, die piktogramme.py nicht kennt.
        piktos_pubchem = []

        references = {ref.get('ReferenceNumber'): ref.get('SourceName', '') for ref in res2.get('Record', {}).get('Reference', [])}

        # Die Auswahl der Referenz steht als pubchem_bevorzugte_referenz() oben
        # bei den PubChem-Hilfen - sie wird auch fuer die P-Saetze gebraucht.
        def get_best_reference(info_list):
            return pubchem_bevorzugte_referenz(info_list, references)

        sections = res2.get('Record', {}).get('Section', [])
        for sec in sections:
            if sec.get('TOCHeading') == 'Safety and Hazards':
                for subsec in sec.get('Section', []):
                    if subsec.get('TOCHeading') == 'Hazards Identification':
                        for subsubsec in subsec.get('Section', []):
                            if subsubsec.get('TOCHeading') == 'GHS Classification':
                                info_list = subsubsec.get('Information', [])
                                best_ref = get_best_reference(info_list)
                                
                                for info in info_list:
                                    if best_ref and info.get('ReferenceNumber') != best_ref:
                                        continue
                                        
                                    name_val = info.get('Name')
                                    markup = info.get('Value', {}).get('StringWithMarkup', [])
                                    
                                    if name_val == 'Pictogram(s)':
                                        for m in markup:
                                            for mk in m.get('Markup', []):
                                                url = mk.get('URL', '')
                                                match = re.search(r'(GHS0\d)', url, re.IGNORECASE)
                                                if match:
                                                    piktos_pubchem.append(match.group(1).upper())

                                    elif name_val == 'GHS Hazard Statements':
                                        # ⚠️ Hier stand ein eigenes Muster
                                        # r'(H\d{3}[a-zA-Z]*)'. Es las aus einer
                                        # Zeile "EUH014: Reagiert heftig mit
                                        # Wasser" ein "H014" heraus - ein
                                        # Code, den es nicht gibt, der aber im
                                        # Feld H-Saetze landete. codes_aus_text
                                        # grenzt nach links ab.
                                        for m in markup:
                                            ghs_data['h_saetze'].extend(
                                                codes_aus_text(m.get('String', '')))

                                    elif name_val == 'Precautionary Statement Codes':
                                        for m in markup:
                                            s = m.get('String', '')
                                            matches = re.findall(r'(P\d{3}[a-zA-Z]*)', s)
                                            ghs_data['p_saetze'].extend(matches)

        ghs_data['h_saetze'] = ", ".join(sorted(set(ghs_data['h_saetze'])))
        ghs_data['p_saetze'] = ", ".join(sorted(set(ghs_data['p_saetze'])))

        # Piktogramme und Signalwort werden aus den H-Saetzen abgeleitet, nicht
        # von PubChem uebernommen. Grund: PubChem mischt zu einer CAS-Nummer
        # Quellen verschiedener Rechtsraeume - zu Salzsaeure steht dort neben
        # der EU-Einstufung auch japanisches Recht (NITE-CMC) mit ganz anderen
        # Codes. Die H-Satz-Codes sind dagegen sprachneutral und eindeutig; die
        # Zuordnung steht in piktogramme.py und stammt aus der CLP-VO.
        ghs_data['piktogramme'] = piktogramme_fuer(ghs_data['h_saetze'])
        ghs_data['signalwort'] = signalwort_fuer(ghs_data['h_saetze']) or ''

        # Fuer Codes ausserhalb der Tabelle kann die Ableitung nichts sagen.
        # Dann bleibt die PubChem-Angabe als Rueckfall stehen - lieber ein
        # Piktogramm zu viel zum Pruefen als eines zu wenig.
        unbekannt = unbekannte_codes(ghs_data['h_saetze'])
        if unbekannt:
            app.logger.info('Autofill: H-Saetze ohne Zuordnung in piktogramme.py: %s',
                            ', '.join(unbekannt))
            ghs_data['piktogramme'] = sorted(set(ghs_data['piktogramme']) | set(piktos_pubchem))
        ghs_data['unbekannte_h_saetze'] = unbekannt

        return jsonify(ghs_data)
        
    except Exception:
        # Interne Meldungen (SQL, Pfade, Parser-Details) bleiben im Log und
        # gehen nicht an den Client.
        app.logger.exception('Autofill fehlgeschlagen')
        return jsonify({'error': 'Interner Fehler bei der Stoffabfrage.'}), 500

# ─── Security Headers & Error Handlers ─────────────────────────────────────────

@app.after_request
def add_security_headers(response):
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'same-origin'
    # Die Templates nutzen Inline-Skripte und Inline-Styles, daher bleibt
    # 'unsafe-inline' noetig. Der Rest der Direktiven begrenzt trotzdem, was
    # nachgeladen werden darf (kein object/embed, keine fremden Frames).
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; "
        "img-src 'self' data:; "
        "style-src 'self' 'unsafe-inline'; "
        "script-src 'self' 'unsafe-inline'; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "frame-ancestors 'self'"
    )
    # Stoffdaten, Namen und Dokumentlisten sollen nicht im Browsercache eines
    # gemeinsam genutzten Rechners liegen bleiben.
    if not request.path.startswith('/static/'):
        response.headers.setdefault('Cache-Control', 'no-store')
    # HSTS ist nur ueber HTTPS wirksam; ueber HTTP gesetzt ist es wirkungslos
    # und kann bei reinen LAN-Hosts Nebenwirkungen haben.
    if request.is_secure:
        response.headers['Strict-Transport-Security'] = 'max-age=31536000'
    return response

@app.errorhandler(404)
def not_found_error(error):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    import traceback
    traceback.print_exc()
    db.session.rollback()
    return render_template('errors/500.html'), 500

# ─── Application Start ───────────────────────────────────────────────────────

if __name__ == '__main__':
    with app.app_context():
        # Falls DB nicht existiert, erstellen
        if not os.path.exists(os.path.join(app_data_dir, 'gefahrstoffe.db')):
            db.create_all()
            print("Datenbank gefahrstoffe.db erstellt.")
    
    # Eingebauter Entwicklungsserver. Der Debugger ist standardmäßig AUS: er
    # liefert bei einem Fehler eine Konsolenoberfläche aus, die beliebigen
    # Python-Code ausführt und nur durch eine PIN im Klartext-Log geschützt ist.
    # Einschalten bewusst über FLASK_DEBUG=1. Für den Dauerbetrieb run_prod.py
    # (Waitress) verwenden.
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')
