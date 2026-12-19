import sqlite3

try:
    from database.connexion import connexiondb
except ImportError:
    from connexion import connexiondb

class ajoutdb:
    def __init__(self, nom_db=None):
        self.db = connexiondb(nom_db)

    def _inserer(self, query, params, message):
        conn=self.db.connecter()
        cursor=conn.cursor()
        try:
            cursor.execute(query,params)
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            conn.rollback()
            print(message, e)
            return False
        finally:
            conn.close()

    def ajouter_filiere(self, filiere):
        return self._inserer("INSERT INTO filiere(nom, description) VALUES(?, ?)",
                             (filiere.nom, filiere.description), "Erreur ajout filiere")

    def ajouter_salle(self,salle):
        conn=self.db.connecter()
        cursor=conn.cursor()
        try:
            cursor.execute("INSERT INTO salle(numero, capacite, type_salle) VALUES(?, ?, ?)",
                           (salle.numero, salle.capacite, salle.type_salle)) 
            id_salle=cursor.lastrowid
            for e in getattr(salle,"equipements",[]):
                cursor.execute("INSERT INTO equipements(nom, quantite, description, salle_numero) VALUES(?, ?, ?, ?)",
                               (getattr(e, "nom", e),getattr(e, "quantite", 1),getattr(e, "description", ""), salle.numero))
            conn.commit()
            return id_salle
        except sqlite3.Error as err:
            conn.rollback()
            print("Erreur ajout salle",err)
            return False
        finally:
            conn.close()
            
    def ajouter_matiere(self, matiere):
        eq=matiere.equipements_requis
        eq_requis=", ".join(eq)if isinstance(eq, list) else eq
        return self._inserer("INSERT INTO matiere(nom, volume_horaire, type_seance, equipements_requis) VALUES(?, ?, ?, ?) ",
                             (matiere.nom, matiere.volume_horaire, matiere.type_seance, eq_requis),"Erreur ajout matiere") 
            
    def ajouter_groupe(self, groupe, filiere=None):
        if hasattr(filiere, "nom"):
            filiere_nom=filiere.nom
        else:
            filiere_nom= filiere if filiere is not None else getattr(groupe, "filiere_nom",None)

        resultat=self._inserer("""INSERT INTO groupe(nom, niveau, nombre_etudiants, filiere_nom)
                               VALUES(?, ?, ?, ?) """,(groupe.nom, groupe.niveau, groupe.nombre_etudiants, filiere_nom ),
                               "Erreur ajout groupe")             

        if resultat and hasattr(filiere, "ajouter_groupe") and groupe not in filiere.liste_groupes:
                filiere.ajouter_groupe(groupe)
        return resultat

    def  ajouter_utilisateur(self, utilisateur):
        specialite=getattr(utilisateur, "specialite",None)
        groupe=getattr(utilisateur, "groupe",None)
        filiere=getattr(utilisateur, "filiere",None)

        if hasattr(groupe, "nom"):
            groupe=groupe.nom
        if hasattr(filiere, "nom"):
            filiere = filiere.nom
        return self._inserer("""INSERT INTO utilisateur(nom, prenom, identifiant, mot_de_passe_hash, role, specialite, groupe_nom, filiere_nom)
                             VALUES(?, ?, ?, ?, ?, ?, ?, ?) """,
                             (utilisateur.nom, utilisateur.prenom, utilisateur.identifiant, utilisateur.mot_de_passe, utilisateur.role, specialite, groupe, filiere),
                             "Erreur ajout utilisateur")
          

    def ajouter_equipement(self, equipement, salle_numero=None):
        return self._inserer("""INSERT INTO equipements (nom, quantite, description, salle_numero)
                                VALUES(?, ?, ?, ?) """,(equipement.nom, equipement.quantite, equipement.description, salle_numero),
                                "Erreur ajout equipement")
        
    def ajouter_disponibilite(self, disponibilite):
        return self._inserer("""INSERT INTO disponibilite(enseignant, jour, heure_debut, heure_fin, disponible) 
                               VALUES(?, ?, ?, ?, ?) """,(disponibilite.enseignant, disponibilite.jour, disponibilite.heure_debut, disponibilite.heure_fin, int(disponibilite.disponible)),
                               "Erreur ajout disponibilité")
        
    def ajouter_seance(self, seance):
        return self._inserer("""INSERT INTO seances(matiere, enseignant, salle, groupe, filiere, jour, heure_debut, heure_fin)
                                VALUES(?, ?, ?, ?, ?, ?, ?, ?) """,(seance.matiere, seance.enseignant, seance.salle, seance.groupe, seance.filiere, seance.jour, seance.heure_debut, seance.heure_fin),
                                "Erreur ajout seance")
            
    def ajouter_reservation(self, reservation):
       return self._inserer("""INSERT INTO reservation(enseignant, salle, jour, heure_debut, heure_fin, statut, date, motif)
                                VALUES(?, ?, ?, ?, ?, ?, ?, ?) """,(reservation.enseignant, reservation.salle, reservation.jour, reservation.heure_debut, reservation.heure_fin, reservation.statut,
                                                                    getattr(reservation,"date", None),getattr(reservation,"motif", "")),
                                                                    "Erreur ajout reservation")
    def ajouter_modification(self, description):
        return self._inserer("INSERT INTO modifications(description) VALUES(?)",
                             (description,),"Erreur ajout modification")
    
