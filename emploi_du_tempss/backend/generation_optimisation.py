"""Génération automatique des emplois du temps + réajustement."""

from .recherche_salles import proposer_salle_adaptee
from .verification_conflits import detecter_conflits
from .verification_disponibilites import verifier_disponibilite_enseignant

JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"]


def generer_creneaux():
    return [("09:00", "10:30"), ("10:45", "12:15"),
            ("14:00", "15:30"), ("15:45", "17:15")]


def _effectif(seance, effectifs):
    if seance.groupe in effectifs:
        return effectifs[seance.groupe]
    return getattr(seance.groupe, "nombre_etudiants", 0)


def _equipements(seance, equipements):
    if seance.matiere in equipements:
        return equipements[seance.matiere]
    return getattr(seance.matiere, "equipements_requis", [])


def trier_seances(liste_seances, effectifs=None, equipements=None):
    """Les séances les plus contraignantes (équipements, gros effectif) d'abord."""
    effectifs, equipements = effectifs or {}, equipements or {}
    return sorted(liste_seances,
                  key=lambda s: (len(_equipements(s, equipements)),
                                 _effectif(s, effectifs)),
                  reverse=True)


def chercher_salle_pour_seance(seance, jour, debut, fin, liste_salles,
                               emploi_du_temps, nombre_etudiants=0,
                               equipements_requis=None, reservations=None):
    return proposer_salle_adaptee(jour, debut, fin, nombre_etudiants,
                                  liste_salles, emploi_du_temps,
                                  equipements_requis, reservations)


def generer_emploi_du_temps(liste_salles, liste_seances,
                            disponibilites=None,
                            nombre_etudiants_par_groupe=None,
                            equipements_par_matiere=None,
                            emploi_initial=None,
                            reservations=None):
    """Place chaque séance dans le premier créneau valide (jours les moins
    chargés pour le groupe en premier).

    Retourne (emploi_du_temps, seances_non_programmees).
    emploi_initial : séances déjà planifiées à conserver (utile au réajustement).
    reservations : réservations (celles "Acceptée" bloquent les salles).
    """
    disponibilites = disponibilites or []
    effectifs = nombre_etudiants_par_groupe or {}
    equipements_map = equipements_par_matiere or {}

    emploi_du_temps = list(emploi_initial or [])
    seances_non_programmees = []

    for seance in trier_seances(liste_seances, effectifs, equipements_map):
        affectee = False
        effectif = _effectif(seance, effectifs)
        equipements = _equipements(seance, equipements_map)

        jours_tries = sorted(
            JOURS,
            key=lambda j: sum(1 for s in emploi_du_temps
                              if s.groupe == seance.groupe and s.jour == j))

        for jour in jours_tries:
            if affectee:
                break
            for debut, fin in generer_creneaux():
                salles = chercher_salle_pour_seance(
                    seance, jour, debut, fin, liste_salles, emploi_du_temps,
                    effectif, equipements, reservations)
                for salle in salles:
                    seance.jour, seance.heure_debut = jour, debut
                    seance.heure_fin, seance.salle = fin, salle.numero

                    sans_conflit, _ = detecter_conflits(seance, emploi_du_temps)
                    disponible, _ = verifier_disponibilite_enseignant(
                        seance, disponibilites)

                    if sans_conflit and disponible:
                        emploi_du_temps.append(seance)
                        affectee = True
                        break
                if affectee:
                    break

        if not affectee:
            seance.jour = seance.heure_debut = seance.heure_fin = seance.salle = None
            seances_non_programmees.append(seance)

    return emploi_du_temps, seances_non_programmees


def replanifier(emploi_du_temps, disponibilites, liste_salles,
                nombre_etudiants_par_groupe=None, equipements_par_matiere=None,
                reservations=None):
    """Réajustement automatique après une indisponibilité.

    Les séances qui tombent sur une indisponibilité sont retirées puis replacées.
    Retourne (nouvel_emploi_du_temps, seances_deplacees, seances_non_placees).
    """
    conservees, a_replacer = [], []
    for s in emploi_du_temps:
        ok, _ = verifier_disponibilite_enseignant(s, disponibilites)
        (conservees if ok else a_replacer).append(s)

    if not a_replacer:
        return list(emploi_du_temps), [], []

    nouveau, non_placees = generer_emploi_du_temps(
        liste_salles, a_replacer, disponibilites,
        nombre_etudiants_par_groupe, equipements_par_matiere,
        emploi_initial=conservees, reservations=reservations)
    return nouveau, a_replacer, non_placees
