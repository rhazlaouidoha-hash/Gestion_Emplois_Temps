"""Statistiques d'occupation des salles."""

from .generation_optimisation import JOURS, generer_creneaux
from .recherche_salles import se_chevauchent


def _occupe(salle_numero, jour, debut, fin, seances):
    for s in seances:
        if (s.salle == salle_numero and s.jour == jour
                and s.heure_debut and s.heure_fin
                and se_chevauchent(debut, fin, s.heure_debut, s.heure_fin)):
            return True
    return False


def taux_occupation_salles(salles, seances):
    """{numero_salle: pourcentage de créneaux standards occupés dans la semaine}."""
    total = len(JOURS) * len(generer_creneaux())
    resultat = {}
    for salle in salles:
        n = sum(1 for j in JOURS for d, f in generer_creneaux()
                if _occupe(salle.numero, j, d, f, seances))
        resultat[salle.numero] = round(100 * n / total, 1)
    return resultat


def creneaux_surcharges(salles, seances, seuil=0.8):
    """Créneaux où au moins `seuil` (80 %) des salles sont occupées."""
    if not salles:
        return []
    surcharges = []
    for j in JOURS:
        for d, f in generer_creneaux():
            occupees = sum(1 for s in salles if _occupe(s.numero, j, d, f, seances))
            taux = occupees / len(salles)
            if taux >= seuil:
                surcharges.append((j, d, f, round(100 * taux, 1)))
    return surcharges
