"""Fonctions d'aide pour les pages (aucun code HTML ici)."""

from datetime import datetime

from backend.generation_optimisation import JOURS, generer_creneaux
from backend.recherche_salles import _minutes


def construire_grille(seances, detail="enseignant"):
    """Prépare l'emploi du temps hebdomadaire pour le template.
    detail : 'enseignant', 'groupe' ou 'les_deux' (ce qu'on affiche dans chaque case)."""
    creneaux = generer_creneaux()
    cellules = {(j, d): [] for j in JOURS for d, _ in creneaux}
    autres = []
    for s in seances:
        if not s.est_planifiee():
            continue
        info = {"matiere": s.matiere, "salle": s.salle,
                "enseignant": s.enseignant if detail in ("enseignant", "les_deux") else None,
                "groupe": s.groupe if detail in ("groupe", "les_deux") else None}
        cle = (s.jour, s.heure_debut)
        if cle in cellules:
            cellules[cle].append(info)
        else:
            autres.append(f"{s.jour} {s.heure_debut}-{s.heure_fin} : {s.matiere} (salle {s.salle})")
    lignes = [{"debut": d, "fin": f, "cases": [cellules[(j, d)] for j in JOURS]}
              for d, f in creneaux]
    return {"jours": JOURS, "lignes": lignes, "autres": autres}


def occupation_maintenant(salles, seances, maintenant=None):
    """Pour chaque salle : la séance en cours (ou None) — occupation « en direct »."""
    maintenant = maintenant or datetime.now()
    resultat = []
    if maintenant.weekday() < len(JOURS):
        jour = JOURS[maintenant.weekday()]
        minute = maintenant.hour * 60 + maintenant.minute
    else:
        jour, minute = None, None
    for salle in salles:
        en_cours = None
        for s in seances:
            if (jour and s.est_planifiee() and s.salle == salle.numero and s.jour == jour
                    and _minutes(s.heure_debut) <= minute < _minutes(s.heure_fin)):
                en_cours = s
                break
        resultat.append((salle, en_cours))
    return resultat


def liste(texte):
    return [x.strip() for x in (texte or "").split(",") if x.strip()]
