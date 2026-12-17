"""Données d'exemple du site (créées au premier lancement, si la base est vide)."""

from classes.utilisateur import Utilisateur
from classes.administrateur import Administrateur
from classes.enseignant import Enseignant
from classes.etudiant import Etudiant
from classes.filiere import Filiere
from classes.groupe import Groupe
from classes.salle import Salle
from classes.equipement import Equipement
from classes.matiere import Matiere
from classes.seance import Seance
from database.ajouter_db import ajoutdb


def remplir_donnees(nom_db):
    ajout = ajoutdb(nom_db)
    ajout.ajouter_filiere(Filiere(None, "Informatique", "Licence informatique"))
    ajout.ajouter_groupe(Groupe(None, "G1", "L3", 30), "Informatique")
    ajout.ajouter_groupe(Groupe(None, "G2", "L3", 25), "Informatique")

    for numero, cap, type_s, equip in [("A1", 40, "Amphi", ["Projecteur"]),
                                       ("B12", 30, "TP", ["Projecteur", "PC"]),
                                       ("C3", 20, "TD", [])]:
        salle = Salle(None, numero, cap, type_s)
        for nom in equip:
            salle.ajouter_equipement(Equipement(None, nom, 1, ""))
        ajout.ajouter_salle(salle)

    ajout.ajouter_matiere(Matiere(None, "Python", 30, "TP", ["PC"]))
    ajout.ajouter_matiere(Matiere(None, "SQL", 30, "TP", ["PC"]))
    ajout.ajouter_matiere(Matiere(None, "Reseaux", 20, "Cours", ["Projecteur"]))

    h = Utilisateur.hasher
    ajout.ajouter_utilisateur(Administrateur(
        None, "Alaoui", "Abdellah", "abdellah.alaoui", h("abdellah.alaoui.12345")))
    ajout.ajouter_utilisateur(Enseignant(
        None, "Bennani", "Sara", "sara.bennani", h("sara.bennani.12345"), "Python"))
    ajout.ajouter_utilisateur(Enseignant(
        None, "Idrissi", "Mehdi", "mehdi.idrissi", h("mehdi.idrissi.12345"), "SQL"))
    ajout.ajouter_utilisateur(Etudiant(
        None, "Tazi", "Aya", "aya.tazi", h("aya.tazi.12345"), "G1", "Informatique"))
    ajout.ajouter_utilisateur(Etudiant(
        None, "Lahlou", "Rayane", "rayane.lahlou", h("rayane.lahlou.12345"), "G2", "Informatique"))

    # séances à placer (sans salle ni horaire) : le site les place via « Générer »
    for mat, ens, grp in [("Python", "sara.bennani", "G1"), ("Python", "sara.bennani", "G2"),
                          ("SQL", "mehdi.idrissi", "G1"), ("SQL", "mehdi.idrissi", "G2"),
                          ("Reseaux", "mehdi.idrissi", "G1"), ("Reseaux", "mehdi.idrissi", "G2")]:
        ajout.ajouter_seance(Seance(None, mat, ens, grp, "Informatique"))