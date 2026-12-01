import sqlite3

try:
    from database.connexion import connexiondb
except ImportError:
    from connexion import connexiondb

class ajoutdb:
    def __init__(self):
        self.db = connexiondb()

    def ajouter_filiere(self,filiere):
        conn = self.db.connecter()
        cursor=conn.cursor()
        try:
            cursor.execute("INSERT INTO filiere(nom, description) VALUES(?, ?)",(filiere.nom, filiere.description))
            conn.commit()
            return True
        except sqlite3.IntegrityError as e:
            print("Erreur ajout filiere ",e)
            return False
        finally:
            conn.close()

    def ajouter_salle(self,salle):
        conn=self.db.connecter()
        cursor=conn.cursor()
        try:
            cursor.execute("INSERT INTO salle(numero, capacite, type_salle) VALUES(?, ?, ?)",(salle.numero, salle.capacite, salle.type_salle))  
            conn.commit()
            return True
        except sqlite3.IntegrityError as e:
            print("Erreur ajout salle",e)
            return False
        finally:
            conn.close()
            
    def ajouter_matiere(self, matiere):
        conn=self.db.connecter()
        cursor=conn.cursor()
        eq_requis=", ".join(matiere.equipements_requis)if isinstance(matiere.equipements_requis, list) else matiere.equipements_requis
        try:
            cursor.execute("INSERT INTO matiere(nom, volume_horaire, type_seance, equipements_requis) VALUES(?, ?, ?, ?) ",(matiere.nom, matiere.volume_horaire, matiere.type_seance, eq_requis)) 
            conn.commit()
            return True
        except sqlite3.IntegrityError as e:
            print("Erreur ajout matiere",e)
            return False
        finally:
            conn.close()

    def ajouter_groupe(self, groupe, filiere=None):
        conn=self.db.connecter()
        cursor=conn.cursor()

        if hasattr(filiere, "nom"):
            filiere_nom=filiere.nom
        else:
            filiere_nom= filiere if filiere is not None else getattr(groupe, "filiere_nom",None)

        try:
            cursor.execute("""INSERT INTO groupe(nom, niveau, nombre_etudiants, filiere_nom)
                               VALUES(?, ?, ?, ?) """,(groupe.nom, groupe.niveau, groupe.nombre_etudiants, filiere_nom ))             
            conn.commit()
            if hasattr(filiere, "ajouter_groupe")and groupe not in filiere.liste_groupes:
                filiere.ajouter_groupe(groupe)
            return True
        except sqlite3.IntegrityError as e:
            print("Erreur ajout groupe",e)
            return False
        finally:
            conn.close()

    def  ajouter_utilisateur(self, utilisateur):
        conn=self.db.connecter()
        cursor=conn.cursor()
        specialite=getattr(utilisateur, "specialite",None)
        groupe=getattr(utilisateur, "groupe",None)
        filiere=getattr(utilisateur, "filiere",None)

        if hasattr(groupe, "nom"):
            groupe=groupe.nom
        if hasattr(filiere, "nom"):
            filiere = filiere.nom
        try:
            cursor.execute("""INSERT INTO utilisateur(nom, prenom, identifiant, mot_de_passe_hash, role, specialite, groupe_nom, filiere_nom)
                             VALUES(?, ?, ?, ?, ?, ?, ?, ?) """,(utilisateur.nom, utilisateur.prenom, utilisateur.identifiant, utilisateur.mot_de_passe, utilisateur.role, specialite, groupe, filiere))
            conn.commit()
            return True
        except sqlite3.IntegrityError as e:
            print("Erreur ajout utilisateur",e)
            return False
        finally:
            conn.close()

    def ajouter_equipement(self, equipement, salle_numero=None):
        conn=self.db.connecter()
        cursor=conn.cursor()
        try:
            cursor.execute("""INSERT INTO equipements (nom, quantite, description, salle_numero)
                                VALUES(?, ?, ?, ?) """,(equipement.nom, equipement.quantite, equipement.description, salle_numero))
            conn.commit()
            return True
        except sqlite3.IntegrityError as e:
            print("Erreur ajout equipement",e)
            return False
        finally:
            conn.close()

    def ajouter_disponibilite(self, disponibilite):
        conn=self.db.connecter()
        cursor=conn.cursor()
        try:
            cursor.execute("""INSERT INTO disponibilite(enseignant, jour, heure_debut, heure_fin, disponible) 
                               VALUES(?, ?, ?, ?, ?) """,(disponibilite.enseignant, disponibilite.jour, disponibilite.heure_debut, disponibilite.heure_fin, int(disponibilite.disponible)))
            conn.commit()
            return True
        except sqlite3.IntegrityError as e:
            print("Erreur ajout disponibilité",e)
            return False
        finally:
            conn.close()

    def ajouter_seance(self, seance):
        conn=self.db.connecter()
        cursor=conn.cursor()
        try:
            cursor.execute("""INSERT INTO seances(matiere, enseignant, salle, groupe, filiere, jour, heure_debut, heure_fin)
                                VALUES(?, ?, ?, ?, ?, ?, ?, ?) """,(seance.matiere, seance.enseignant, seance.salle, seance.groupe, seance.filiere, seance.jour, seance.heure_debut, seance.heure_fin))
            conn.commit()
            return True
        except sqlite3.IntegrityError as e:
            print("Erreur ajout seance", e)
            return False
        finally:
            conn.close()

    def ajouter_reservation(self, reservation):
        conn=self.db.connecter()
        cursor=conn.cursor()
        try:
            cursor.execute("""INSERT INTO reservation(enseignant, salle, jour, heure_debut, heure_fin, statut)
                                VALUES(?, ?, ?, ?, ?, ?) """,(reservation.enseignant, reservation.salle, reservation.jour, reservation.heure_debut, reservation.heure_fin, reservation.statut))
            conn.commit()
            return True
        except sqlite3.IntegrityError as e:
            print("Erreur ajout reservation", e)
            return False
        finally:
            conn.close()
