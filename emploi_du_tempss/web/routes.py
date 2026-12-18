"""Toutes les pages. Chaque route appelle integration.py / backend/ / database/ ;
le HTML est dans web/templates, le CSS dans web/static."""

import io
import os
import re
import tempfile
from datetime import datetime
from functools import wraps

from flask import (Blueprint, abort, current_app, flash, g, jsonify, redirect, render_template,
                   request, send_file, session, url_for)

import integration
from backend.controller import rechercher_salles, statistiques
from backend.generation_optimisation import JOURS, generer_creneaux
from classes.administrateur import Administrateur
from classes.enseignant import Enseignant
from classes.equipement import Equipement
from classes.etudiant import Etudiant
from classes.filiere import Filiere
from classes.groupe import Groupe
from classes.matiere import Matiere
from classes.reservation import Reservation
from classes.salle import Salle
from classes.seance import Seance
from classes.utilisateur import Utilisateur
from database.ajouter_db import ajoutdb
from database.lecture_db import lecturedb
from database.modifier_db import modifierdb
from database.supprimer_db import supprimerdb
from web.helpers import construire_grille, liste, occupation_maintenant
from web import assistant

bp = Blueprint("main", __name__)

MENUS = {
    "Administrateur": [("Emploi du temps", "main.admin_emploi"),
                       ("Utilisateurs", "main.admin_utilisateurs"),
                       ("Filières & groupes", "main.admin_filieres"),
                       ("Matières", "main.admin_matieres"),
                       ("Salles & séances", "main.admin_donnees"),
                       ("Réservations", "main.admin_reservations"),
                       ("Indisponibilités", "main.admin_indisponibilites"),
                       ("Salles libres", "main.salles_libres"),
                       ("Statistiques", "main.admin_statistiques")],
    "Enseignant": [("Mon emploi du temps", "main.enseignant_emploi"),
                   ("Salles libres", "main.salles_libres"),
                   ("Réserver une salle", "main.enseignant_reservations"),
                   ("Indisponibilité", "main.enseignant_indisponibilite")],
    "Etudiant": [("Emploi du temps", "main.etudiant_emploi"),
                 ("Modifications", "main.etudiant_modifications"),
                 ("Salles / créneaux libres", "main.salles_libres")],
}
ACCUEIL = {"Administrateur": "main.admin_emploi", "Enseignant": "main.enseignant_emploi",
           "Etudiant": "main.etudiant_emploi"}
JOURS_RESERVATION = JOURS + ["Samedi"]
TYPES_MIME = {"csv": "text/csv", "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
              "pdf": "application/pdf"}


def db():
    return current_app.config["NOM_DB"]


def lecture():
    return lecturedb(db())


def role_requis(*roles):
    """Connexion obligatoire ; si `roles` est donné, seuls ces rôles passent (sinon 403)."""
    def decorateur(fonction):
        @wraps(fonction)
        def enveloppe(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("main.login"))
            if roles and g.user.role not in roles:
                abort(403)
            return fonction(*args, **kwargs)
        return enveloppe
    return decorateur


# ============================================================ connexion
@bp.route("/")
def accueil():
    if g.user is None:
        return redirect(url_for("main.login"))
    return redirect(url_for(ACCUEIL[g.user.role]))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:
        return redirect(url_for(ACCUEIL[g.user.role]))
    if request.method == "POST":
        utilisateur = integration.connecter(lecture(), request.form.get("identifiant", "").strip(),
                                            request.form.get("mot_de_passe", ""))
        if utilisateur is None:
            flash("Identifiant ou mot de passe incorrect.", "error")
        else:
            session.clear()
            session["identifiant"] = utilisateur.identifiant
            return redirect(url_for(ACCUEIL[utilisateur.role]))
    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("main.login"))


@bp.app_errorhandler(400)
@bp.app_errorhandler(403)
@bp.app_errorhandler(404)
def erreur(e):
    messages = {400: "Requête invalide.", 403: "Accès interdit pour votre profil.", 404: "Page introuvable."}
    return render_template("erreur.html", code=e.code,
                           message=getattr(e, "description", None) or messages.get(e.code, "")), e.code


# ============================================================ administrateur
@bp.route("/admin")
@role_requis("Administrateur")
def admin_emploi():
    lect = lecture()
    toutes = integration.charger_seances(lect)
    filieres = sorted({s.filiere for s in toutes if s.filiere})
    filiere = request.args.get("filiere", "")
    if filiere not in filieres:
        filiere = ""

    groupes = [x["nom"] for x in lect.get_groupes()]
    seances = toutes
    if filiere:
        seances = [s for s in toutes if s.filiere == filiere]
        groupes = sorted({s.groupe for s in seances})

    non_placees = [s for s in seances if not s.est_planifiee()]
    groupe = request.args.get("groupe", "")
    if groupe in groupes:
        seances = [s for s in seances if s.groupe == groupe]
    else:
        groupe = ""
    grille = construire_grille(seances, "enseignant" if groupe else "les_deux")
    return render_template("admin_emploi.html", grille=grille, groupes=groupes, groupe=groupe,
                           filieres=filieres, filiere=filiere, non_placees=non_placees)


@bp.route("/admin/generer", methods=["POST"])
@role_requis("Administrateur")
def admin_generer():
    planning, non_placees = integration.generer_et_sauvegarder(db())
    flash(f"{len(planning)} séance(s) placée(s).", "success")
    if non_placees:
        noms = ", ".join(f"{s.matiere} ({s.groupe})" for s in non_placees)
        flash(f"Non placées (aucune salle / créneau valide) : {noms}", "error")
    return redirect(url_for("main.admin_emploi"))


@bp.route("/admin/export")
@role_requis("Administrateur")
def admin_export():
    format_ = request.args.get("format", "pdf")
    if format_ not in TYPES_MIME:
        abort(404)
    groupe = request.args.get("groupe") or None
    filiere = request.args.get("filiere") or None
    descripteur, chemin = tempfile.mkstemp(suffix="." + format_)
    os.close(descripteur)
    try:
        integration.exporter_planning(db(), chemin, groupe, filiere)
        with open(chemin, "rb") as f:
            contenu = io.BytesIO(f.read())
    except ImportError as e:
        flash(str(e), "error")
        return redirect(url_for("main.admin_emploi"))
    finally:
        os.remove(chemin)
    return send_file(contenu, as_attachment=True, mimetype=TYPES_MIME[format_],
                     download_name=f"emploi_du_temps.{format_}")


@bp.route("/admin/donnees")
@role_requis("Administrateur")
def admin_donnees():
    lect = lecture()
    return render_template(
        "admin_donnees.html", salles=integration.charger_salles(lect),
        matieres=[m["nom"] for m in lect.get_matieres()],
        enseignants=[u["identifiant"] for u in lect.get_tous_utilisateurs("Enseignant")],
        groupes=[x["nom"] for x in lect.get_groupes()])


@bp.route("/admin/salles/ajouter", methods=["POST"])
@role_requis("Administrateur")
def admin_ajouter_salle():
    numero = request.form.get("numero", "").strip()
    type_salle = request.form.get("type_salle", "")
    try:
        capacite = int(request.form.get("capacite", ""))
        if capacite <= 0 or not numero or type_salle not in ("Amphi", "TD", "TP"):
            raise ValueError
    except ValueError:
        flash("Numéro obligatoire, type valide et capacité = nombre positif.", "error")
        return redirect(url_for("main.admin_donnees"))
    salle = Salle(None, numero, capacite, type_salle)
    for nom in liste(request.form.get("equipements")):
        salle.ajouter_equipement(Equipement(None, nom, 1, ""))
    if ajoutdb(db()).ajouter_salle(salle):
        flash(f"Salle {numero} ajoutée.", "success")
    else:
        flash("Ce numéro de salle existe déjà.", "error")
    return redirect(url_for("main.admin_donnees"))


@bp.route("/admin/salles/supprimer", methods=["POST"])
@role_requis("Administrateur")
def admin_supprimer_salle():
    numero = request.form.get("numero", "")
    for s in lecture().get_salles():
        if s["numero"] == numero:
            supprimerdb(db()).supprimer_salle(s["id"])
            flash(f"Salle {numero} supprimée.", "success")
            break
    else:
        flash("Salle introuvable.", "error")
    return redirect(url_for("main.admin_donnees"))


@bp.route("/admin/seances/ajouter", methods=["POST"])
@role_requis("Administrateur")
def admin_ajouter_seance():
    matiere = request.form.get("matiere", "")
    enseignant = request.form.get("enseignant", "")
    groupe = request.form.get("groupe", "")
    filieres = {x["nom"]: x["filiere_nom"] for x in lecture().get_groupes()}
    if not (matiere and enseignant and groupe in filieres):
        flash("Choisissez la matière, l'enseignant et le groupe.", "error")
    elif ajoutdb(db()).ajouter_seance(Seance(None, matiere, enseignant, groupe, filieres[groupe])):
        flash("Séance ajoutée (non planifiée). Cliquez sur « Générer » dans Emploi du temps.", "success")
    else:
        flash("Impossible d'ajouter la séance.", "error")
    return redirect(url_for("main.admin_donnees"))


@bp.route("/admin/reservations")
@role_requis("Administrateur")
def admin_reservations():
    return render_template("admin_reservations.html",
                           reservations=integration.charger_reservations(lecture()))


@bp.route("/admin/reservations/<int:id_reservation>/<action>", methods=["POST"])
@role_requis("Administrateur")
def admin_decider(id_reservation, action):
    if action not in ("accepter", "refuser"):
        abort(404)
    ok, message = integration.decider_reservation(db(), id_reservation, action == "accepter")
    flash(message, "success" if ok else "error")
    return redirect(url_for("main.admin_reservations"))


def _enregistrer_indisponibilite(identifiant):
    jour = request.form.get("jour", "")
    debut, fin = request.form.get("debut", ""), request.form.get("fin", "")
    if jour not in JOURS:
        return flash("Jour invalide.", "error")
    try:
        integration.verifier_creneau(debut, fin)
    except ValueError as e:
        return flash(str(e), "error")
    deplacees, non_placees = integration.signaler_indisponibilite_et_reajuster(
        db(), identifiant, jour, debut, fin)
    flash("Indisponibilité enregistrée.", "success")
    if deplacees:
        flash("Séances déplacées : " + ", ".join(f"{s.matiere} ({s.groupe})" for s in deplacees), "info")
    if non_placees:
        flash("Impossible de replacer : " + ", ".join(f"{s.matiere} ({s.groupe})" for s in non_placees), "error")


@bp.route("/admin/indisponibilites", methods=["GET", "POST"])
@role_requis("Administrateur")
def admin_indisponibilites():
    lect = lecture()
    enseignants = [u["identifiant"] for u in lect.get_tous_utilisateurs("Enseignant")]
    if request.method == "POST":
        identifiant = request.form.get("enseignant", "")
        if identifiant not in enseignants:
            flash("Enseignant invalide.", "error")
        else:
            _enregistrer_indisponibilite(identifiant)
        return redirect(url_for("main.admin_indisponibilites"))
    dispos = [d for d in integration.charger_disponibilites(lect) if not d.disponible]
    return render_template("indisponibilites.html", enseignants=enseignants, dispos=dispos,
                           jours=JOURS, choisir=True, action=url_for("main.admin_indisponibilites"))


@bp.route("/admin/statistiques")
@role_requis("Administrateur")
def admin_statistiques():
    lect = lecture()
    salles = integration.charger_salles(lect)
    seances = [s for s in integration.charger_seances(lect) if s.est_planifiee()]
    return render_template("admin_statistiques.html", stats=statistiques(salles, seances),
                           direct=occupation_maintenant(salles, seances),
                           maintenant=datetime.now().strftime("%A %H:%M"))



# ============================================================ gestion : utilisateurs, filières, groupes, matières
ROLES = ("Administrateur", "Enseignant", "Etudiant")
TYPES_SEANCE = ("Cours", "TD", "TP")
IDENTIFIANT_VALIDE = re.compile(r"^[A-Za-z0-9._-]{3,30}$")
LONGUEUR_MIN_MDP = 6


def _retour(endpoint):
    return redirect(url_for(endpoint))


def _journal(message):
    """Garde une trace visible par les étudiants (page Modifications)."""
    ajoutdb(db()).ajouter_modification(message)


def _texte(nom, maximum=60):
    valeur = request.form.get(nom, "").strip()
    return valeur if 0 < len(valeur) <= maximum else None


def _entier(nom, minimum, maximum):
    try:
        valeur = int(request.form.get(nom, ""))
    except ValueError:
        return None
    return valeur if minimum <= valeur <= maximum else None


# ---------- utilisateurs
@bp.route("/admin/utilisateurs")
@role_requis("Administrateur")
def admin_utilisateurs():
    lect = lecture()
    return render_template("admin_utilisateurs.html", utilisateurs=lect.get_tous_utilisateurs(),
                           groupes=lect.get_groupes(), roles=ROLES, min_mdp=LONGUEUR_MIN_MDP)


@bp.route("/admin/utilisateurs/ajouter", methods=["POST"])
@role_requis("Administrateur")
def admin_ajouter_utilisateur():
    nom, prenom = _texte("nom"), _texte("prenom")
    identifiant = request.form.get("identifiant", "").strip()
    mot_de_passe = request.form.get("mot_de_passe", "")
    role = request.form.get("role", "")
    groupe = request.form.get("groupe", "")
    filieres = {x["nom"]: x["filiere_nom"] for x in lecture().get_groupes()}

    probleme = None
    if not nom or not prenom:
        probleme = "Le nom et le prénom sont obligatoires."
    elif not IDENTIFIANT_VALIDE.match(identifiant):
        probleme = "Identifiant : 3 à 30 caractères (lettres, chiffres, point, tiret, tiret bas)."
    elif len(mot_de_passe) < LONGUEUR_MIN_MDP:
        probleme = f"Le mot de passe doit contenir au moins {LONGUEUR_MIN_MDP} caractères."
    elif role not in ROLES:
        probleme = "Rôle invalide."
    elif role == "Etudiant" and groupe not in filieres:
        probleme = "Choisissez un groupe pour l'étudiant (créez d'abord filières et groupes)."
    if probleme:
        flash(probleme, "error")
        return _retour("main.admin_utilisateurs")

    hache = Utilisateur.hasher(mot_de_passe)
    if role == "Administrateur":
        nouveau = Administrateur(None, nom, prenom, identifiant, hache)
    elif role == "Enseignant":
        nouveau = Enseignant(None, nom, prenom, identifiant, hache,
                             request.form.get("specialite", "").strip()[:60] or None)
    else:
        nouveau = Etudiant(None, nom, prenom, identifiant, hache, groupe, filieres[groupe])
    if ajoutdb(db()).ajouter_utilisateur(nouveau):
        flash(f"Compte « {identifiant} » créé ({role}).", "success")
    else:
        flash("Cet identifiant existe déjà.", "error")
    return _retour("main.admin_utilisateurs")
COLONNES_IMPORT = ["role", "nom", "prenom", "identifiant", "mot_de_passe", "groupe", "specialite"]
MAX_LIGNES_IMPORT = 500


def _cellule(valeur):
    """Valeur d'une cellule Excel -> texte (un mot de passe numérique n'a pas de « .0 »)."""
    if valeur is None:
        return ""
    if isinstance(valeur, float) and valeur.is_integer():
        valeur = int(valeur)
    return str(valeur).strip()


def _role_canonique(texte):
    cle = texte.lower().replace("é", "e").replace("è", "e")
    for r in ROLES:
        if r.lower() == cle:
            return r
    return None


def _creer_compte(role, nom, prenom, identifiant, mot_de_passe, groupe, specialite, filieres):
    """Mêmes contrôles que le formulaire. Retourne None si le compte est créé, sinon le motif du refus."""
    if not nom or not prenom:
        return "nom ou prénom manquant"
    if not IDENTIFIANT_VALIDE.match(identifiant):
        return "identifiant invalide"
    if len(mot_de_passe) < LONGUEUR_MIN_MDP:
        return f"mot de passe trop court (minimum {LONGUEUR_MIN_MDP})"
    if role not in ROLES:
        return "rôle invalide"
    if role == "Etudiant" and groupe not in filieres:
        return "groupe inconnu"
    hache = Utilisateur.hasher(mot_de_passe)
    if role == "Administrateur":
        nouveau = Administrateur(None, nom, prenom, identifiant, hache)
    elif role == "Enseignant":
        nouveau = Enseignant(None, nom, prenom, identifiant, hache, specialite or None)
    else:
        nouveau = Etudiant(None, nom, prenom, identifiant, hache, groupe, filieres[groupe])
    if not ajoutdb(db()).ajouter_utilisateur(nouveau):
        return "identifiant déjà utilisé"
    return None


@bp.route("/admin/utilisateurs/importer", methods=["POST"])
@role_requis("Administrateur")
def admin_importer_utilisateurs():
    fichier = request.files.get("fichier")
    if not fichier or not fichier.filename.lower().endswith(".xlsx"):
        flash("Choisissez un fichier Excel (.xlsx).", "error")
        return _retour("main.admin_utilisateurs")
    try:
        from openpyxl import load_workbook
    except ImportError:
        flash("Import impossible : installez openpyxl (pip install openpyxl).", "error")
        return _retour("main.admin_utilisateurs")
    try:
        classeur = load_workbook(io.BytesIO(fichier.read()), read_only=True, data_only=True)
        lignes = list(classeur.active.iter_rows(values_only=True))
    except Exception:
        flash("Fichier illisible : utilisez le modèle .xlsx.", "error")
        return _retour("main.admin_utilisateurs")
    if len(lignes) < 2:
        flash("Le fichier ne contient aucune ligne de données.", "error")
        return _retour("main.admin_utilisateurs")

    entetes = [_cellule(c).lower().replace("é", "e").replace(" ", "_") for c in lignes[0]]
    manquantes = [c for c in COLONNES_IMPORT[:5] if c not in entetes]
    if manquantes:
        flash("Colonnes manquantes : " + ", ".join(manquantes) + ".", "error")
        return _retour("main.admin_utilisateurs")
    donnees = lignes[1:]
    if len(donnees) > MAX_LIGNES_IMPORT:
        flash(f"Maximum {MAX_LIGNES_IMPORT} lignes par fichier.", "error")
        return _retour("main.admin_utilisateurs")

    filieres = {x["nom"]: x["filiere_nom"] for x in lecture().get_groupes()}
    crees, refus = 0, []
    for numero, brut in enumerate(donnees, start=2):
        ligne = {nom: _cellule(brut[i]) if i < len(brut) else "" for i, nom in enumerate(entetes)}
        if not any(ligne.values()):
            continue
        motif = _creer_compte(
            _role_canonique(ligne.get("role", "")), ligne.get("nom", "")[:60],
            ligne.get("prenom", "")[:60], ligne.get("identifiant", ""),
            ligne.get("mot_de_passe", ""), ligne.get("groupe", ""),
            ligne.get("specialite", "")[:60], filieres)
        if motif:
            refus.append((numero, ligne.get("identifiant", "") or "vide", motif))
        else:
            crees += 1

    if crees:
        flash(f"{crees} compte(s) créé(s).", "success")
    if refus:
        details = " ; ".join(f"ligne {n} ({i}) : {m}" for n, i, m in refus[:10])
        suite = " …" if len(refus) > 10 else ""
        flash(f"{len(refus)} ligne(s) refusée(s) — {details}{suite}", "error")
    if not crees and not refus:
        flash("Aucune ligne à importer.", "error")
    return _retour("main.admin_utilisateurs")


@bp.route("/admin/utilisateurs/modele")
@role_requis("Administrateur")
def admin_modele_utilisateurs():
    try:
        from openpyxl import Workbook
    except ImportError:
        flash("Modèle indisponible : installez openpyxl (pip install openpyxl).", "error")
        return _retour("main.admin_utilisateurs")
    classeur = Workbook()
    feuille = classeur.active
    feuille.title = "Utilisateurs"
    feuille.append(COLONNES_IMPORT)
    feuille.append(["Etudiant", "Tazi", "Aya", "aya.tazi", "aya.tazi.12345", "G1", ""])
    feuille.append(["Enseignant", "Bennani", "Sara", "sara.bennani", "sara.bennani.12345", "", "Python"])
    flux = io.BytesIO()
    classeur.save(flux)
    flux.seek(0)
    return send_file(flux, as_attachment=True, download_name="modele_utilisateurs.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@bp.route("/admin/utilisateurs/<int:id_utilisateur>/supprimer", methods=["POST"])
@role_requis("Administrateur")
def admin_supprimer_utilisateur(id_utilisateur):
    tous = lecture().get_tous_utilisateurs()
    cible = next((u for u in tous if u["id"] == id_utilisateur), None)
    if cible is None:
        flash("Utilisateur introuvable.", "error")
    elif cible["identifiant"] == g.user.identifiant:
        flash("Vous ne pouvez pas supprimer votre propre compte.", "error")
    elif cible["role"] == "Administrateur" and sum(1 for u in tous if u["role"] == "Administrateur") <= 1:
        flash("Impossible : c'est le seul administrateur.", "error")
    else:
        supprimerdb(db()).supprimer_utilisateur(id_utilisateur)
        if cible["role"] == "Enseignant":
            _journal(f"Enseignant {cible['identifiant']} supprimé : ses séances ont été retirées.")
        flash(f"Compte « {cible['identifiant']} » supprimé.", "success")
    return _retour("main.admin_utilisateurs")


@bp.route("/admin/utilisateurs/<int:id_utilisateur>/mot-de-passe", methods=["POST"])
@role_requis("Administrateur")
def admin_changer_mot_de_passe(id_utilisateur):
    mot_de_passe = request.form.get("mot_de_passe", "")
    if not any(u["id"] == id_utilisateur for u in lecture().get_tous_utilisateurs()):
        flash("Utilisateur introuvable.", "error")
    elif len(mot_de_passe) < LONGUEUR_MIN_MDP:
        flash(f"Le mot de passe doit contenir au moins {LONGUEUR_MIN_MDP} caractères.", "error")
    else:
        modifierdb(db()).modifier_mot_de_passe(id_utilisateur, Utilisateur.hasher(mot_de_passe))
        flash("Mot de passe modifié.", "success")
    return _retour("main.admin_utilisateurs")


# ---------- filières et groupes
@bp.route("/admin/filieres")
@role_requis("Administrateur")
def admin_filieres():
    lect = lecture()
    groupes = lect.get_groupes()
    filieres = [dict(f, groupes=[x for x in groupes if x["filiere_nom"] == f["nom"]])
                for f in lect.get_filieres()]
    return render_template("admin_filieres.html", filieres=filieres,
                           sans_filiere=[x for x in groupes if not x["filiere_nom"]])


@bp.route("/admin/filieres/ajouter", methods=["POST"])
@role_requis("Administrateur")
def admin_ajouter_filiere():
    nom = _texte("nom")
    if not nom:
        flash("Le nom de la filière est obligatoire.", "error")
    elif ajoutdb(db()).ajouter_filiere(Filiere(None, nom, request.form.get("description", "").strip()[:200])):
        flash(f"Filière « {nom} » créée.", "success")
    else:
        flash("Cette filière existe déjà.", "error")
    return _retour("main.admin_filieres")


@bp.route("/admin/filieres/<int:id_filiere>/supprimer", methods=["POST"])
@role_requis("Administrateur")
def admin_supprimer_filiere(id_filiere):
    cible = next((f for f in lecture().get_filieres() if f["id"] == id_filiere), None)
    if cible is None:
        flash("Filière introuvable.", "error")
    else:
        supprimerdb(db()).supprimer_filiere(id_filiere)
        _journal(f"Filière {cible['nom']} supprimée avec ses groupes et leurs séances.")
        flash(f"Filière « {cible['nom']} » supprimée (avec ses groupes et leurs séances).", "success")
    return _retour("main.admin_filieres")


@bp.route("/admin/groupes/ajouter", methods=["POST"])
@role_requis("Administrateur")
def admin_ajouter_groupe():
    nom, niveau = _texte("nom"), _texte("niveau", 30)
    effectif = _entier("nombre_etudiants", 1, 1000)
    filiere = request.form.get("filiere", "")
    if not nom or not niveau or effectif is None:
        flash("Nom, niveau et nombre d'étudiants (1 à 1000) sont obligatoires.", "error")
    elif filiere not in [f["nom"] for f in lecture().get_filieres()]:
        flash("Choisissez une filière existante.", "error")
    elif ajoutdb(db()).ajouter_groupe(Groupe(None, nom, niveau, effectif), filiere):
        flash(f"Groupe « {nom} » créé.", "success")
    else:
        flash("Ce groupe existe déjà.", "error")
    return _retour("main.admin_filieres")


@bp.route("/admin/groupes/<int:id_groupe>/modifier", methods=["POST"])
@role_requis("Administrateur")
def admin_modifier_groupe(id_groupe):
    effectif = _entier("nombre_etudiants", 1, 1000)
    if effectif is None:
        flash("Le nombre d'étudiants doit être entre 1 et 1000.", "error")
    elif modifierdb(db()).modifier_groupe(id_groupe, nombre_etudiants=effectif):
        flash("Effectif modifié. Régénérez l'emploi du temps si des salles deviennent trop petites.", "success")
    else:
        flash("Groupe introuvable.", "error")
    return _retour("main.admin_filieres")


@bp.route("/admin/groupes/<int:id_groupe>/supprimer", methods=["POST"])
@role_requis("Administrateur")
def admin_supprimer_groupe(id_groupe):
    cible = next((x for x in lecture().get_groupes() if x["id"] == id_groupe), None)
    if cible is None:
        flash("Groupe introuvable.", "error")
    else:
        supprimerdb(db()).supprimer_groupe(id_groupe)
        _journal(f"Groupe {cible['nom']} supprimé avec ses séances.")
        flash(f"Groupe « {cible['nom']} » supprimé (avec ses séances).", "success")
    return _retour("main.admin_filieres")


# ---------- matières
@bp.route("/admin/matieres")
@role_requis("Administrateur")
def admin_matieres():
    return render_template("admin_matieres.html", matieres=lecture().get_matieres(),
                           types=TYPES_SEANCE)


@bp.route("/admin/matieres/ajouter", methods=["POST"])
@role_requis("Administrateur")
def admin_ajouter_matiere():
    nom = _texte("nom")
    volume = _entier("volume_horaire", 1, 500)
    type_seance = request.form.get("type_seance", "")
    if not nom or volume is None or type_seance not in TYPES_SEANCE:
        flash("Nom, volume horaire (1 à 500 h) et type valide sont obligatoires.", "error")
    elif ajoutdb(db()).ajouter_matiere(
            Matiere(None, nom, volume, type_seance, liste(request.form.get("equipements")))):
        flash(f"Matière « {nom} » ajoutée.", "success")
    else:
        flash("Cette matière existe déjà.", "error")
    return _retour("main.admin_matieres")


@bp.route("/admin/matieres/<int:id_matiere>/supprimer", methods=["POST"])
@role_requis("Administrateur")
def admin_supprimer_matiere(id_matiere):
    cible = next((m for m in lecture().get_matieres() if m["id"] == id_matiere), None)
    if cible is None:
        flash("Matière introuvable.", "error")
    else:
        supprimerdb(db()).supprimer_matiere(id_matiere)
        _journal(f"Matière {cible['nom']} supprimée avec ses séances.")
        flash(f"Matière « {cible['nom']} » supprimée (avec ses séances).", "success")
    return _retour("main.admin_matieres")

# ============================================================ enseignant
@bp.route("/enseignant")
@role_requis("Enseignant")
def enseignant_emploi():
    seances = g.user.consulter_emploi_du_temps(integration.charger_seances(lecture()))
    return render_template("enseignant_emploi.html", grille=construire_grille(seances, "groupe"))


@bp.route("/enseignant/reservations", methods=["GET", "POST"])
@role_requis("Enseignant")
def enseignant_reservations():
    lect = lecture()
    numeros = [s["numero"] for s in lect.get_salles()]
    if request.method == "POST":
        f = request.form
        date = f.get("date", "").strip() or None
        probleme = None
        try:
            integration.verifier_creneau(f.get("debut", ""), f.get("fin", ""))
        except ValueError as e:
            probleme = str(e)
        if probleme is None and (f.get("salle") not in numeros or f.get("jour") not in JOURS_RESERVATION):
            probleme = "Salle ou jour invalide."
        if probleme is None and date:
            try:
                datetime.strptime(date, "%Y-%m-%d")
            except ValueError:
                probleme = "Date invalide (format AAAA-MM-JJ)."
        if probleme:
            flash(probleme, "error")
            return redirect(url_for("main.enseignant_reservations"))
        r = Reservation(None, g.user.identifiant, f["salle"], f["jour"], f["debut"], f["fin"],
                        date, f.get("motif", "").strip())
        if ajoutdb(db()).ajouter_reservation(r):
            flash("Demande envoyée. L'administrateur va la valider ou la refuser.", "success")
        else:
            flash("Impossible d'enregistrer la demande.", "error")
        return redirect(url_for("main.enseignant_reservations"))
    mes = [r for r in integration.charger_reservations(lect) if r.enseignant == g.user.identifiant]
    return render_template("enseignant_reservations.html", reservations=mes, salles=numeros,
                           jours=JOURS_RESERVATION)


@bp.route("/enseignant/indisponibilite", methods=["GET", "POST"])
@role_requis("Enseignant")
def enseignant_indisponibilite():
    if request.method == "POST":
        _enregistrer_indisponibilite(g.user.identifiant)
        return redirect(url_for("main.enseignant_indisponibilite"))
    dispos = [d for d in integration.charger_disponibilites(lecture())
              if d.enseignant == g.user.identifiant and not d.disponible]
    return render_template("indisponibilites.html", enseignants=[], dispos=dispos, jours=JOURS,
                           choisir=False, action=url_for("main.enseignant_indisponibilite"))


# ============================================================ étudiant
@bp.route("/etudiant")
@role_requis("Etudiant")
def etudiant_emploi():
    choix = request.args.get("choix", "groupe")
    if choix not in ("groupe", "filiere"):
        choix = "groupe"
    seances = g.user.consulter_emploi_du_temps(integration.charger_seances(lecture()), choix)
    return render_template("etudiant_emploi.html", choix=choix,
                           grille=construire_grille(seances, "les_deux" if choix == "filiere" else "enseignant"))


@bp.route("/etudiant/modifications")
@role_requis("Etudiant")
def etudiant_modifications():
    mods = g.user.consulter_modifications(lecture().get_modifications(30))
    return render_template("etudiant_modifications.html", modifications=mods)


# ============================================================ recherche de salles (tous les profils)
@bp.route("/salles")
@role_requis()
def salles_libres():
    mode = request.args.get("mode", "")
    lect = lecture()
    salles = integration.charger_salles(lect)
    form = {"jour": request.args.get("jour", "Lundi"), "debut": request.args.get("debut", "09:00"),
            "fin": request.args.get("fin", "10:30"), "capacite": request.args.get("capacite", "0"),
            "equipements": request.args.get("equipements", "")}
    resultats = None
    if mode in ("salle", "creneaux"):
        probleme = None
        effectif = 0
        try:
            effectif = int(form["capacite"] or 0)
            if effectif < 0:
                raise ValueError
        except ValueError:
            probleme = "La capacité doit être un nombre positif."
        if probleme is None and form["jour"] not in JOURS_RESERVATION:
            probleme = "Jour invalide."
        if probleme is None and mode == "salle":
            try:
                integration.verifier_creneau(form["debut"], form["fin"])
            except ValueError as e:
                probleme = str(e)
        if probleme:
            flash(probleme, "error")
        else:
            seances = integration.charger_seances(lect)
            reservations = integration.charger_reservations(lect)
            equipements = liste(form["equipements"])
            creneaux = ([(form["jour"], form["debut"], form["fin"])] if mode == "salle" else
                        [(j, d, f) for j in JOURS for d, f in generer_creneaux()])
            resultats = []
            for jour, debut, fin in creneaux:
                for salle in rechercher_salles(jour, debut, fin, effectif, salles, seances,
                                               equipements, reservations):
                    resultats.append({"jour": jour, "creneau": f"{debut}-{fin}", "salle": salle})
    noms_equipements = sorted({e.nom for s in salles for e in s.equipements})
    return render_template("salles_libres.html", form=form, resultats=resultats, mode=mode,
                           jours=JOURS_RESERVATION, noms_equipements=noms_equipements)
@bp.route("/chat", methods=["POST"])
def chat():
    if not g.user:
        abort(403)
    question = request.form.get("question", "")[:300]
    return jsonify(assistant.repondre(question, db(), session.get("identifiant")))