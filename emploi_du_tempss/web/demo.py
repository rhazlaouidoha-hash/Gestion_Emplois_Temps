"""Données d'exemple pour le premier lancement."""

from database.lecture_db import lecturedb
import integration
import main

AIDE = ("Comptes d'exemple :\n"
        "abdellah.alaoui / abdellah.alaoui.12345  (Administrateur)\n"
        "sara.bennani / sara.bennani.12345  ou  mehdi.idrissi / mehdi.idrissi.12345  (Enseignants)\n"
        "aya.tazi / aya.tazi.12345  ou  rayane.lahlou / rayane.lahlou.12345  (Etudiants)")


def preparer_base(nom_db):
    """Si la base est vide, crée les données d'exemple et génère un emploi du temps.
    Retourne le texte d'aide des comptes (tant que les comptes d'exemple existent)."""
    lecture = lecturedb(nom_db)
    if not lecture.get_tous_utilisateurs():
        main.remplir_donnees(nom_db)
        integration.generer_et_sauvegarder(nom_db)
        return AIDE if lecture.get_utilisateur_identifiant("sara.bennani") else ""
