from .utilisateur import Utilisateur


class Administrateur(Utilisateur):
    """Les listes sont des copies de travail en mémoire.
    La sauvegarde durable se fait via le dossier database/ (voir integration.py)."""

    def __init__(self, id, nom, prenom, identifiant, mot_de_passe_hache):

        super().__init__(
            id, nom, prenom, identifiant,
            mot_de_passe_hache, role="Administrateur"
        )

        self.liste_utilisateurs = []
        self.liste_salles = []
        self.liste_matieres = []
        self.liste_filieres = []
        self.liste_disponibilites = []
        self.liste_reservations = []
        self.liste_emploi_du_temps = []

    # ---------- utilisateurs ----------
    def ajouter_utilisateur(self, utilisateur1):
        self.liste_utilisateurs.append(utilisateur1)
        return True

    def afficher_utilisateurs(self):
        for u in self.liste_utilisateurs:
            u.afficher_infos()

    def modifier_utilisateur(self, id, nouveau_nom, nouveau_prenom):
        for u in self.liste_utilisateurs:
            if u.id == id:
                u.modifier_infos(nouveau_nom, nouveau_prenom)
                return True
        return False

    def supprimer_utilisateur(self, id):
        return self._supprimer(self.liste_utilisateurs, id)

    # ---------- salles ----------
    def ajouter_salle(self, salle1):
        self.liste_salles.append(salle1)
        return True

    def afficher_salles(self):
        for s in self.liste_salles:
            s.afficher_infos()

    def supprimer_salle(self, id):
        return self._supprimer(self.liste_salles, id)

    # ---------- matières ----------
    def ajouter_matiere(self, matiere1):
        self.liste_matieres.append(matiere1)
        return True

    def afficher_matieres(self):
        for m in self.liste_matieres:
            m.afficher_infos()

    def supprimer_matiere(self, id):
        return self._supprimer(self.liste_matieres, id)

    # ---------- filières ----------
    def ajouter_filiere(self, filiere1):
        self.liste_filieres.append(filiere1)
        return True

    def supprimer_filiere(self, id):
        return self._supprimer(self.liste_filieres, id)

    # ---------- disponibilités des enseignants ----------
    def ajouter_disponibilite(self, disponibilite1):
        self.liste_disponibilites.append(disponibilite1)
        return True

    def supprimer_disponibilite(self, id):
        return self._supprimer(self.liste_disponibilites, id)

    # ---------- emploi du temps ----------
    def generer_emploi_du_temps(self, seances1):
        self.liste_emploi_du_temps = seances1
        return True

    def afficher_emploi_du_temps(self):
        for s in self.liste_emploi_du_temps:
            s.afficher_infos()

    # ---------- réservations ----------
    def ajouter_reservation(self, reservation1):
        self.liste_reservations.append(reservation1)
        return True

    def consulter_reservations(self, statut=None):
        if statut is None:
            return list(self.liste_reservations)
        return [r for r in self.liste_reservations if r.statut == statut]

    def accepter_reservation(self, id):
        return self._changer_statut(id, "accepter")

    def refuser_reservation(self, id):
        return self._changer_statut(id, "refuser")

    # ---------- outils internes ----------
    @staticmethod
    def _supprimer(liste, id):
        for element in liste:
            if element.id == id:
                liste.remove(element)
                return True
        return False

    def _changer_statut(self, id, action):
        for r in self.liste_reservations:
            if r.id == id:
                getattr(r, action)()
                return True
        return False
