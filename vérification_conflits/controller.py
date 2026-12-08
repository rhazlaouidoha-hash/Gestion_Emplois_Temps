"""Fonctions de contrôle pour utiliser les modules du backend."""

from .verification_conflits import detecter_conflits
from .verification_disponibilites import verifier_disponibilite_enseignant
from .recherche_salles import proposer_salle_adaptee
from .generation_optimisation import generer_emploi_du_temps


def verifier_seance(seance, liste_seances, disponibilites=None):
    """Vérifier les conflits puis les indisponibilités de l'enseignant."""
    resultat, messages = detecter_conflits(seance, liste_seances)
    if not resultat:
        return False, messages
    resultat_disponibilite, message = verifier_disponibilite_enseignant(
        seance, disponibilites or []
    )
    if not resultat_disponibilite:
        return False, [message]
    return True, []


def rechercher_salles(jour, debut, fin, effectif, salles, seances,
                      equipements_requis=None):
    return proposer_salle_adaptee(jour, debut, fin, effectif,
                                  salles, seances, equipements_requis)


def generer_planning(salles, seances, disponibilites=None,
                     effectifs_groupes=None, equipements_matieres=None):
    return generer_emploi_du_temps(
        salles, seances, disponibilites,
        effectifs_groupes, equipements_matieres
    )
