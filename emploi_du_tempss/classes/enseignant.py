from .utilisateur import Utilisateur
from .disponibilite import Disponibilite
from .reservation import Reservation
from backend.recherche_salles import proposer_salle_adaptee


class Enseignant(Utilisateur):

    def __init__(self, id, nom, prenom, identifiant, mot_de_passe_hache, specialite=None):

        super().__init__(
            id, nom, prenom, identifiant,
            mot_de_passe_hache, role="Enseignant"
        )

        self.specialite = specialite

    def consulter_emploi_du_temps(self, liste_seances):
        return [s for s in liste_seances if s.enseignant == self.identifiant]

    def signaler_indisponibilite(self, liste_disponibilites, jour, heure_debut, heure_fin):
        d = Disponibilite(
            len(liste_disponibilites) + 1,
            self.identifiant,
            jour,
            heure_debut,
            heure_fin,
            False
        )
        liste_disponibilites.append(d)
        return d

    def rechercher_salles_libres(self, liste_salles, liste_seances, jour,
                                 heure_debut, heure_fin, effectif=0,
                                 equipements=(), reservations=None):
        """Salles libres, assez grandes et équipées (les plus petites d'abord)."""
        return proposer_salle_adaptee(
            jour, heure_debut, heure_fin, effectif,
            liste_salles, liste_seances, list(equipements), reservations
        )

    def demander_reservation(self, liste_reservations, salle, jour,
                             heure_debut, heure_fin, date=None, motif=""):
        r = Reservation(
            len(liste_reservations) + 1,
            self.identifiant,
            salle,
            jour,
            heure_debut,
            heure_fin,
            date,
            motif
        )
        liste_reservations.append(r)
        return r
