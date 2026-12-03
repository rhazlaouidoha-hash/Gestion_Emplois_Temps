
from vérification_conflits.recherche_salles import proposer_salle_adaptee

import verification_conflits as vc

def generer_creneaux():
   creneaux = [
  ("09:00", "10:30"),  
  ("10:45", "12:15"), 
    ("12:30", "14:00"), 
    ("14:15", "15:45"), 
    ("16:00", "17:30")  
]

   return creneaux


def trier_seances(liste_seances):
    liste_seances.sort(key=lambda s: len(s.equipements_requis), reverse=True)
    return liste_seances


def chercher_salle_pour_seance(
    seance,
    jour,
    heure_debut,
    heure_fin,
    liste_salles,
    liste_seances
):
    return proposer_salle_adaptee(
        jour,
        heure_debut,
        heure_fin,
        seance.nombre_etudiants,
        liste_salles,
        liste_seances,
        seance.equipements_requis
    )



def verifier_affectation_possible(nouvelle_seance, liste_seances):

    resultat, messages = vc.detecter_conflits(
        nouvelle_seance, liste_seances
    )

    if not resultat:
        return False, messages

    return True, "La séance peut être programmée."



def affecter_seance(seance, jour, heure_debut, heure_fin, salle):
    seance.jour = jour
    seance.heure_debut = heure_debut
    seance.heure_fin = heure_fin
    seance.salle = salle.numero

    return seance


def generer_emploi_du_temps(seance,
    jour,
    heure_debut,
    heure_fin,
    liste_salles,
    liste_seances):

  liste_trier= trier_seances(liste_seances)
  creneaux= generer_creneaux()
  emploi_du_temps=[]


    