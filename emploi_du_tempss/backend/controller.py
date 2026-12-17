"""Point d'entrée unique du backend : l'interface et main.py n'appellent que ce fichier."""

from .verification_conflits import (detecter_conflits, verifier_capacite_salle,
                                    verifier_equipements)
from .verification_disponibilites import verifier_disponibilite_enseignant
from .recherche_salles import proposer_salle_adaptee
from .generation_optimisation import generer_emploi_du_temps, replanifier
from .statistiques import taux_occupation_salles, creneaux_surcharges


def verifier_seance(seance, liste_seances, disponibilites=None,
                    salles=None, effectif=None, equipements=None):
    """Vérifie conflits, indisponibilité, et (si salles fournies) capacité/équipements.
    Retourne (bool, liste_de_messages)."""
    ok, messages = detecter_conflits(seance, liste_seances)
    if not ok:
        return False, messages

    ok, message = verifier_disponibilite_enseignant(seance, disponibilites or [])
    if not ok:
        return False, [message]

    if salles is not None and effectif is not None:
        ok, message = verifier_capacite_salle(seance, salles, effectif)
        if not ok:
            return False, [message]
        ok, message = verifier_equipements(seance, salles, equipements)
        if not ok:
            return False, [message]
    return True, []


def rechercher_salles(jour, debut, fin, effectif, salles, seances,
                      equipements_requis=None, reservations=None):
    return proposer_salle_adaptee(jour, debut, fin, effectif, salles, seances,
                                  equipements_requis, reservations)


def generer_planning(salles, seances, disponibilites=None,
                     effectifs_groupes=None, equipements_matieres=None,
                     reservations=None):
    return generer_emploi_du_temps(salles, seances, disponibilites,
                                   effectifs_groupes, equipements_matieres,
                                   reservations=reservations)


def reajuster_planning(emploi_du_temps, disponibilites, salles,
                       effectifs_groupes=None, equipements_matieres=None,
                       reservations=None):
    return replanifier(emploi_du_temps, disponibilites, salles,
                       effectifs_groupes, equipements_matieres, reservations)


def statistiques(salles, seances):
    return {"taux_occupation": taux_occupation_salles(salles, seances),
            "creneaux_surcharges": creneaux_surcharges(salles, seances)}
