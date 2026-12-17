from .utilisateur import Utilisateur
from backend.recherche_salles import proposer_salle_adaptee


class Etudiant(Utilisateur):

    def __init__(self, id, nom, prenom, identifiant, mot_de_passe_hache,
                 groupe=None, filiere=None):

        super().__init__(id, nom, prenom, identifiant, mot_de_passe_hache, role="Etudiant")

        self.groupe = groupe        # nom du groupe
        self.filiere = filiere      # nom de la filière

    def consulter_emploi_du_temps(self, liste_seances, choix="groupe"):
        resultat = []
        for s in liste_seances:
            if choix == "groupe" and s.groupe == self.groupe:
                resultat.append(s)
            elif choix == "filiere" and s.filiere == self.filiere:
                resultat.append(s)
        return resultat

    def consulter_modifications(self, liste_modifications=None):
        """Retourne les dernières modifications de l'emploi du temps
        (liste lue dans la base par main.py / l'interface)."""
        return list(liste_modifications or [])

    def rechercher_salles_libres(self, liste_salles, liste_seances, jour,
                                 heure_debut, heure_fin, effectif=0,
                                 equipements=(), reservations=None):
        return proposer_salle_adaptee(
            jour, heure_debut, heure_fin, effectif,
            liste_salles, liste_seances, list(equipements), reservations
        )
