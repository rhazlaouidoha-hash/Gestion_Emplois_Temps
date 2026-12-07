
import verification_conflits as vc
from vérification_conflits.recherche_salles import proposer_salle_adaptee


def generer_creneaux():
    return [
        ("09:00", "10:30"),
        ("10:45", "12:15"),
        ("12:30", "14:00"),
        ("14:15", "15:45"),
        ("16:00", "17:30")
    ]


def trier_seances(liste_seances):
    return sorted(
        liste_seances,
        key=lambda s: len(s.equipements_requis),
        reverse=True
    )


def chercher_salle_pour_seance(
    seance, jour, debut, fin,
    liste_salles, emploi_du_temps
):
    return proposer_salle_adaptee(
        jour,
        debut,
        fin,
        seance.nombre_etudiants,
        liste_salles,
        emploi_du_temps,
        seance.equipements_requis
    )


def generer_emploi_du_temps(liste_salles, liste_seances):

    jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi"]

    creneaux = generer_creneaux()

    liste_triee = trier_seances(liste_seances)

    emploi_du_temps = []
    seances_non_programmees = []

    # Parcourir les séances
    for seance in liste_triee:

        affectee = False

        # Parcourir les jours
        for jour in jours:

            for debut, fin in creneaux:

                # Chercher les salles adaptées
                salles = chercher_salle_pour_seance(
                    seance,
                    jour,
                    debut,
                    fin,
                    liste_salles,
                    emploi_du_temps
                )

                # Trier les salles selon leur capacité
                salles_triees = sorted(
                    salles,
                    key=lambda s: s.capacite
                )

                # Tester chaque salle
                for salle in salles_triees:

                    # Sauvegarder les anciennes valeurs
                    ancien_jour = getattr(seance, "jour", None)
                    ancien_debut = getattr(seance, "heure_debut", None)
                    ancienne_fin = getattr(seance, "heure_fin", None)
                    ancienne_salle = getattr(seance, "salle", None)

                    # Affectation provisoire
                    seance.jour = jour
                    seance.heure_debut = debut
                    seance.heure_fin = fin
                    seance.salle = salle.numero

                    # Vérifier les conflits
                    resultat, messages = vc.detecter_conflits(
                        seance,
                        emploi_du_temps
                    )

                    if resultat:
                        emploi_du_temps.append(seance)
                        affectee = True
                        break

                    # Restaurer les anciennes valeurs si conflit
                    seance.jour = ancien_jour
                    seance.heure_debut = ancien_debut
                    seance.heure_fin = ancienne_fin
                    seance.salle = ancienne_salle

                if affectee:
                    break

            if affectee:
                break

        if not affectee:
            seances_non_programmees.append(seance)
            print("Séance non programmée :", seance)

    return emploi_du_temps, seances_non_programmees
