"""Génération automatique simple des emplois du temps."""

from .recherche_salles import proposer_salle_adaptee
from .verification_conflits import detecter_conflits
from .verification_disponibilites import verifier_disponibilite_enseignant


def generer_creneaux():
    return [("09:00", "10:30"), ("10:45", "12:15"),
            ("14:00", "15:30"), ("15:45", "17:15")]


def trier_seances(liste_seances):
    # Les séances avec le plus d'équipements demandés sont traitées en premier.
    return sorted(liste_seances,
                  key=lambda seance: len(getattr(seance, "equipements_requis", [])),
                  reverse=True)


def chercher_salle_pour_seance(seance, jour, debut, fin,
                                liste_salles, emploi_du_temps,
                                nombre_etudiants=None, equipements_requis=None):
    if nombre_etudiants is None:
        nombre_etudiants = getattr(seance, "nombre_etudiants", 0)
    if equipements_requis is None:
        equipements_requis = getattr(seance, "equipements_requis", [])
    return proposer_salle_adaptee(jour, debut, fin, nombre_etudiants,
                                  liste_salles, emploi_du_temps,
                                  equipements_requis)


def generer_emploi_du_temps(liste_salles, liste_seances,
                            disponibilites=None,
                            nombre_etudiants_par_groupe=None,
                            equipements_par_matiere=None):
    """Placer les séances sans modifier les classes du projet.

    Les deux dictionnaires optionnels permettent de fournir les effectifs et
    équipements, car la classe Seance d'origine ne contient pas ces attributs.
    """
    jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi"]
    disponibilites = disponibilites or []
    nombre_etudiants_par_groupe = nombre_etudiants_par_groupe or {}
    equipements_par_matiere = equipements_par_matiere or {}

    emploi_du_temps = []
    seances_non_programmees = []

    for seance in trier_seances(liste_seances):
        affectee = False
        effectif = nombre_etudiants_par_groupe.get(
            seance.groupe, getattr(seance, "nombre_etudiants", 0)
        )
        equipements = equipements_par_matiere.get(
            seance.matiere, getattr(seance, "equipements_requis", [])
        )

        for jour in jours:
            if affectee:
                break
            for debut, fin in generer_creneaux():
                salles = chercher_salle_pour_seance(
                    seance, jour, debut, fin, liste_salles, emploi_du_temps,
                    effectif, equipements
                )
                for salle in salles:
                    # Garder les anciennes valeurs au cas où le créneau est refusé.
                    anciennes_valeurs = (seance.jour, seance.heure_debut,
                                         seance.heure_fin, seance.salle)
                    seance.jour, seance.heure_debut = jour, debut
                    seance.heure_fin, seance.salle = fin, salle.numero

                    sans_conflit, messages = detecter_conflits(seance, emploi_du_temps)
                    disponible, message_dispo = verifier_disponibilite_enseignant(
                        seance, disponibilites
                    )
                    capacite_ok = salle.capacite >= effectif
                    equipements_ok = all(
                        nom in [getattr(e, "nom", e) for e in salle.equipements]
                        for nom in equipements
                    )

                    if sans_conflit and disponible and capacite_ok and equipements_ok:
                        emploi_du_temps.append(seance)
                        affectee = True
                        break

                    (seance.jour, seance.heure_debut,
                     seance.heure_fin, seance.salle) = anciennes_valeurs

                if affectee:
                    break

        if not affectee:
            seances_non_programmees.append(seance)

    return emploi_du_temps, seances_non_programmees
