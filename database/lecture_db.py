import sqlite3
try:
    from database.connexion import connexiondb
except ImportError:
    from connexion import connexiondb

class lecturedb:
    def __init__(self, nom_db=None):
        self.db=connexiondb(nom_db)

    def _connecter_dict(self):
        conn=self.db.connecter()
        conn.row_factory=sqlite3.Row
        return conn

    def _executer_select(self, query, params=(), fetch_one=False):
        conn=self._connecter_dict()
        cursor=conn.cursor()
        try:
            cursor.execute(query, params)
            if fetch_one:
                row=cursor.fetchone()
                return dict(row) if row else None
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    #authentification 
    def get_utilisateur_identifiant(self, identifiant):
        return self._executer_select("SELECT * FROM utilisateur WHERE identifiant = ?",
                                     (identifiant,),
                                     fetch_one=True)

    def get_tous_utilisateurs(self, role=None):
        cols = "id, nom, prenom, identifiant, role, specialite, groupe_nom, filiere_nom"
        if role:
            return self._executer_select(f"SELECT {cols} FROM utilisateur WHERE role =?",(role,))
        return self._executer_select(f"SELECT {cols} FROM utilisateur")

    def get_filieres(self):
        return self._executer_select("SELECT * FROM filiere")

    def get_groupes(self):
        return self._executer_select("SELECT * FROM groupe")

    def get_groupes_par_filiere(self, filiere_nom):
        return self._executer_select("SELECT * FROM groupe WHERE filiere_nom= ?",(filiere_nom,))

    def get_salles(self):
        return self._executer_select("SELECT * FROM salle")

    def get_equipements_par_salle(self, salle_numero):
        return self._executer_select("SELECT * FROM equipements WHERE salle_numero=?",(salle_numero,))

    def get_matieres(self):
        return self._executer_select("SELECT * FROM matiere")

    def get_disponibilites(self):
        return self._executer_select("SELECT * FROM disponibilite")
    
    def get_disponibilite_enseignant(self, enseignant_identifiant):
        return self._executer_select("SELECT * FROM disponibilite WHERE enseignant=?",(enseignant_identifiant,))

    def get_seances(self):
        return self._executer_select("SELECT * FROM seances")

    def get_emploi_du_temps_groupe(self, groupe_nom):
        return self._executer_select("SELECT * FROM seances WHERE groupe = ?",(groupe_nom,))

    def get_emploi_du_temps_enseignant(self, enseignant_identifiant):
        return self._executer_select("SELECT * FROM seances WHERE enseignant = ?",(enseignant_identifiant,))

    def get_emploi_du_temps_salle(self, salle_numero):
        return self._executer_select("SELECT * FROM seances WHERE salle = ?",(salle_numero,))

    def get_emploi_detaille(self, groupe_nom):
       req="""SELECT s.*,
                     u.nom AS enseignant_nom,
                     u.prenom AS enseignant_prenom,
                     m.type_seance,
                     m.volume_horaire FROM seances s
                     LEFT JOIN utilisateur u ON s.enseignant=u.identifiant
                     LEFT JOIN matiere m ON s.matiere=m.nom
                     WHERE s.groupe = ?""" 
       return self._executer_select(req, (groupe_nom,))

    def get_reservations(self, statut=None):
        if statut:
            return self._executer_select("SELECT * FROM reservation WHERE statut = ?",(statut,))
        return self._executer_select("SELECT * FROM reservation")

    def get_modifications(self, limite=20):
        return self._executer_select("SELECT * FROM modifications ORDER BY id DESC LIMIT ?",(limite,))
  
    



