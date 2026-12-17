"""Interface web (HTML / CSS) : Flask utilise integration.py, database/ et backend/."""

import os
import secrets

from flask import Flask, abort, g, request, session

import integration
from database.connexion import CHEMIN_PAR_DEFAUT
from database.lecture_db import lecturedb

DOSSIER_RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cle_secrete():
    """Clé de session : variable d'environnement, sinon fichier .secret_key créé une fois."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    chemin = os.path.join(DOSSIER_RACINE, ".secret_key")
    if not os.path.exists(chemin):
        with open(chemin, "w") as f:
            f.write(secrets.token_hex(32))
    with open(chemin) as f:
        return f.read().strip()


def create_app(nom_db=None, aide_connexion="", cle_secrete=None):
    app = Flask(__name__)
    app.config["NOM_DB"] = nom_db or CHEMIN_PAR_DEFAUT
    app.config["AIDE_CONNEXION"] = aide_connexion
    app.config["SECRET_KEY"] = cle_secrete or _cle_secrete()
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    from web.routes import bp, MENUS
    app.register_blueprint(bp)

    @app.before_request
    def charger_utilisateur():
        g.user = None
        identifiant = session.get("identifiant")
        if identifiant:
            ligne = lecturedb(app.config["NOM_DB"]).get_utilisateur_identifiant(identifiant)
            if ligne:
                g.user = integration.construire_utilisateur(ligne)

    @app.before_request
    def verifier_csrf():
        if request.method == "POST":
            envoye = request.form.get("csrf_token", "")
            attendu = session.get("csrf_token", "")
            if not attendu or not secrets.compare_digest(envoye, attendu):
                abort(400, "Jeton CSRF invalide : rechargez la page et réessayez.")

    @app.context_processor
    def contexte():
        def csrf_token():
            if "csrf_token" not in session:
                session["csrf_token"] = secrets.token_hex(16)
            return session["csrf_token"]
        user = g.get("user")
        return {"user": user, "csrf_token": csrf_token,
                "menu": MENUS.get(user.role, []) if user else [],
                "aide_connexion": app.config["AIDE_CONNEXION"]}

    return app
