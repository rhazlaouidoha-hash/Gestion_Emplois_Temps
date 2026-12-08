"""Détection des conflits entre salles, enseignants et groupes."""

from .recherche_salles import se_chevauchent


def verifier_conflit_salle(nouvelle_seance, liste_seances):
    for seance in liste_seances:
        if (nouvelle_seance.salle == seance.salle
                and nouvelle_seance.jour == seance.jour
                and se_chevauchent(nouvelle_seance.heure_debut,
                                   nouvelle_seance.heure_fin,
                                   seance.heure_debut, seance.heure_fin)):
            return False, "La salle est déjà occupée pendant ce créneau."
    return True, "La salle est disponible."


def verifier_conflit_enseignant(nouvelle_seance, liste_seances):
    for seance in liste_seances:
        if (nouvelle_seance.enseignant == seance.enseignant
                and nouvelle_seance.jour == seance.jour
                and se_chevauchent(nouvelle_seance.heure_debut,
                                   nouvelle_seance.heure_fin,
                                   seance.heure_debut, seance.heure_fin)):
            return False, "L'enseignant a déjà une séance à cette heure."
    return True, "L'enseignant est libre."


def verifier_conflit_groupe(nouvelle_seance, liste_seances):
    for seance in liste_seances:
        if (nouvelle_seance.groupe == seance.groupe
                and nouvelle_seance.jour == seance.jour
                and se_chevauchent(nouvelle_seance.heure_debut,
                                   nouvelle_seance.heure_fin,
                                   seance.heure_debut, seance.heure_fin)):
            return False, "Le groupe a déjà une séance à cette heure."
    return True, "Le groupe est libre."


def verifier_capacite_salle(nouvelle_seance, liste_salles, nombre_etudiants):
    for salle in liste_salles:
        if nouvelle_seance.salle == salle.numero:
            if nombre_etudiants > salle.capacite:
                return False, "La capacité de la salle est insuffisante."
            return True, "La capacité de la salle est suffisante."
    return False, "La salle demandée est introuvable."


def verifier_equipements(nouvelle_seance, liste_salles, equipements_requis):
    for salle in liste_salles:
        if nouvelle_seance.salle == salle.numero:
            noms = [getattr(e, "nom", e) for e in salle.equipements]
            manquants = [nom for nom in (equipements_requis or []) if nom not in noms]
            if manquants:
                return False, "Équipement(s) manquant(s) : " + ", ".join(manquants)
            return True, "Tous les équipements sont disponibles."
    return False, "La salle demandée est introuvable."


def detecter_conflits(nouvelle_seance, liste_seances):
    """Conserver la forme de retour utilisée par le générateur : (bool, message)."""
    controles = [
        verifier_conflit_salle(nouvelle_seance, liste_seances),
        verifier_conflit_enseignant(nouvelle_seance, liste_seances),
        verifier_conflit_groupe(nouvelle_seance, liste_seances),
    ]
    conflits = [message for resultat, message in controles if not resultat]
    if conflits:
        return False, conflits
    return True, "Aucun conflit détecté."
