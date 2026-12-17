"""Liaison base de données <-> classes <-> algorithmes.
La base renvoie des dictionnaires ; ici on les transforme en objets (Salle, Seance...)
et on sauvegarde les résultats de l'algo dans la base."""

from classes.administrateur import Administrateur
from classes.disponibilite import Disponibilite
from classes.enseignant import Enseignant
from classes.equipement import Equipement
from classes.etudiant import Etudiant
from classes.reservation import Reservation
from classes.salle import Salle
from classes.seance import Seance
from classes.utilisateur import Utilisateur
from database.ajouter_db import ajoutdb
from database.lecture_db import lecturedb
from database.supprimer_db import supprimerdb
from backend.controller import generer_planning, reajuster_planning


# ---------- base -> objets ----------
def charger_salles(lecture):
    salles = []
    for r in lecture.get_salles():
        salle = Salle(r["id"], r["numero"], r["capacite"], r["type_salle"])
        for e in lecture.get_equipements_par_salle(r["numero"]):
            salle.ajouter_equipement(
                Equipement(e["id"], e["nom"], e["quantite"], e["description"]))
        salles.append(salle)
    return salles


def charger_seances(lecture):
    return [Seance(r["id"], r["matiere"], r["enseignant"], r["groupe"], r["filiere"],
                   r["salle"], r["jour"], r["heure_debut"], r["heure_fin"])
            for r in lecture.get_seances()]


def charger_disponibilites(lecture):
    return [Disponibilite(r["id"], r["enseignant"], r["jour"], r["heure_debut"],
                          r["heure_fin"], bool(r["disponible"]))
            for r in lecture.get_disponibilites()]


def charger_reservations(lecture, statut=None):
    reservations = []
    for r in lecture.get_reservations(statut):
        res = Reservation(r["id"], r["enseignant"], r["salle"], r["jour"],
                          r["heure_debut"], r["heure_fin"], r.get("date"), r.get("motif") or "")
        res.statut = r["statut"]
        reservations.append(res)
    return reservations


def charger_dicos(lecture):
    """effectifs {nom_groupe: nb} et équipements {nom_matière: [noms]} pour l'algo."""
    effectifs = {g["nom"]: g["nombre_etudiants"] for g in lecture.get_groupes()}
    equipements = {}
    for m in lecture.get_matieres():
        texte = m["equipements_requis"]
        equipements[m["nom"]] = [x.strip() for x in texte.split(",")] if texte else []
    return effectifs, equipements


def construire_utilisateur(ligne):
    """Ligne de la table utilisateur (dict) -> Administrateur / Enseignant / Etudiant."""
    base = (ligne["id"], ligne["nom"], ligne["prenom"], ligne["identifiant"],
            ligne["mot_de_passe_hash"])
    if ligne["role"] == "Administrateur":
        return Administrateur(*base)
    if ligne["role"] == "Enseignant":
        return Enseignant(*base, ligne["specialite"])
    return Etudiant(*base, ligne["groupe_nom"], ligne["filiere_nom"])


def connecter(lecture, identifiant, mot_de_passe):
    """Retourne l'objet utilisateur si les identifiants sont bons, sinon None."""
    ligne = lecture.get_utilisateur_identifiant(identifiant)
    if not ligne:
        return None
    utilisateur = construire_utilisateur(ligne)
    return utilisateur if utilisateur.verifier_identifiants(identifiant, mot_de_passe) else None


# ---------- objets -> base ----------
def sauvegarder_planning(nom_db, planning, non_placees=(), message=None):
    """Remplace les séances de la base par le planning (placées + non placées)."""
    supprimerdb(nom_db).vider_seances()
    ajout = ajoutdb(nom_db)
    for s in list(planning) + list(non_placees):
        ajout.ajouter_seance(s)
    if message:
        ajout.ajouter_modification(message)


def generer_et_sauvegarder(nom_db):
    """Charge tout, génère l'emploi du temps, sauvegarde. Retourne (planning, non_placees)."""
    lecture = lecturedb(nom_db)
    salles = charger_salles(lecture)
    seances = charger_seances(lecture)
    effectifs, equipements = charger_dicos(lecture)
    planning, non_placees = generer_planning(
        salles, seances, charger_disponibilites(lecture), effectifs, equipements,
        reservations=charger_reservations(lecture))
    sauvegarder_planning(nom_db, planning, non_placees,
                         "Emploi du temps généré automatiquement")
    return planning, non_placees


def signaler_indisponibilite_et_reajuster(nom_db, identifiant, jour, heure_debut, heure_fin):
    """Un enseignant signale une indisponibilité : on l'enregistre puis on replace
    automatiquement les séances touchées. Retourne (déplacées, non_placées)."""
    ajoutdb(nom_db).ajouter_disponibilite(
        Disponibilite(None, identifiant, jour, heure_debut, heure_fin, False))

    lecture = lecturedb(nom_db)
    salles = charger_salles(lecture)
    effectifs, equipements = charger_dicos(lecture)
    planning_actuel = [s for s in charger_seances(lecture) if s.est_planifiee()]
    non_planifiees = [s for s in charger_seances(lecture) if not s.est_planifiee()]

    nouveau, deplacees, non_placees = reajuster_planning(
        planning_actuel, charger_disponibilites(lecture), salles, effectifs, equipements,
        charger_reservations(lecture))

    if deplacees:
        noms = ", ".join(f"{s.matiere} ({s.groupe})" for s in deplacees)
        sauvegarder_planning(nom_db, nouveau, list(non_placees) + non_planifiees,
                             f"Réajustement suite à l'indisponibilité de {identifiant} : {noms}")
    return deplacees, non_placees


# ---------- réservations, export, statistiques (utilisés par l'interface) ----------
def decider_reservation(nom_db, id_reservation, accepter):
    """L'admin accepte ou refuse une réservation. Avant d'accepter, on vérifie que la
    salle est vraiment libre. Retourne (ok, message)."""
    from backend.recherche_salles import rechercher_salles_libres
    from database.modifier_db import modifierdb

    lecture = lecturedb(nom_db)
    res = [r for r in charger_reservations(lecture) if r.id == id_reservation]
    if not res:
        return False, "Réservation introuvable."
    r = res[0]

    if accepter:
        salles = [s for s in charger_salles(lecture) if s.numero == r.salle]
        autres = [x for x in charger_reservations(lecture, "Acceptée") if x.id != r.id]
        libres = rechercher_salles_libres(r.jour, r.heure_debut, r.heure_fin, salles,
                                          charger_seances(lecture), autres)
        if not libres:
            return False, f"La salle {r.salle} est déjà occupée le {r.jour} {r.heure_debut}-{r.heure_fin}."

    statut = "Acceptée" if accepter else "Refusée"
    modifierdb(nom_db).modifier_reservation(id_reservation, statut=statut)
    ajoutdb(nom_db).ajouter_modification(
        f"Réservation de la salle {r.salle} ({r.jour} {r.heure_debut}-{r.heure_fin}) {statut.lower()}")
    return True, f"Réservation {statut.lower()}."


def exporter_planning(nom_db, chemin, groupe=None, filiere=None):
    """Exporte vers .csv / .xlsx / .pdf selon l'extension de `chemin`."""
    from backend import export
    seances = [s for s in charger_seances(lecturedb(nom_db)) if s.est_planifiee()]
    if filiere:
        seances = [s for s in seances if s.filiere == filiere]
    if groupe:
        seances = [s for s in seances if s.groupe == groupe]
    fonctions = {".csv": export.exporter_csv, ".xlsx": export.exporter_excel,
                 ".pdf": export.exporter_pdf}
    for extension, fonction in fonctions.items():
        if chemin.lower().endswith(extension):
            return fonction(seances, chemin)
    raise ValueError("Format non supporté : utilisez .csv, .xlsx ou .pdf")


def verifier_creneau(debut, fin):
    """Lève ValueError si les heures ne sont pas au format HH:MM ou si début >= fin."""
    from backend.recherche_salles import se_chevauchent
    se_chevauchent(debut, fin, debut, fin)
