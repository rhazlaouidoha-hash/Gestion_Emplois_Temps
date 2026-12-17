class Reservation:

    def __init__(self, id, enseignant, salle, jour, heure_debut, heure_fin,
                 date=None, motif=""):

        self.id = id
        self.enseignant = enseignant        # identifiant
        self.salle = salle                  # numéro de salle
        self.jour = jour
        self.heure_debut = heure_debut
        self.heure_fin = heure_fin
        self.date = date                    # ex. "2026-12-15" (séance ponctuelle)
        self.motif = motif
        self.statut = "En attente"

    def afficher_infos(self):
        print("Enseignant :", self.enseignant)
        print("Salle :", self.salle)
        print("Jour :", self.jour)
        print("Date :", self.date)
        print("Début :", self.heure_debut)
        print("Fin :", self.heure_fin)
        print("Motif :", self.motif)
        print("Statut :", self.statut)

    def accepter(self):
        self.statut = "Acceptée"

    def refuser(self):
        self.statut = "Refusée"
