"""Vérification des indisponibilités déclarées."""

from .recherche_salles import se_chevauchent


def verifier_disponibilite_enseignant(nouvelle_seance, disponibilites):
    for dispo in disponibilites:
        # Une indisponibilité ne concerne que l'enseignant qui l'a déclarée.
        if getattr(dispo, "enseignant", None) != nouvelle_seance.enseignant:
            continue
        if getattr(dispo, "jour", None) != nouvelle_seance.jour:
            continue
        # Dans le projet, disponible=False signifie que l'enseignant est indisponible.
        if not bool(getattr(dispo, "disponible", True)):
            if se_chevauchent(nouvelle_seance.heure_debut,
                              nouvelle_seance.heure_fin,
                              dispo.heure_debut, dispo.heure_fin):
                return False, "L'enseignant est indisponible pendant ce créneau."
    return True, "L'enseignant est disponible."


def verifier_disponibilite_salle(nouvelle_seance, liste_seances):
    from .verification_conflits import verifier_conflit_salle
    return verifier_conflit_salle(nouvelle_seance, liste_seances)
