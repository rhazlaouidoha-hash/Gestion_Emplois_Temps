import sqlite3

try:
    from database.connexion import connexiondb
except ImportError:
    from connexion import connexiondb

class modifierdb:
    def __init__(self, nom_db=None):
        self.db=connexiondb(nom_db)

    def _executer_modification(self, query, params=()):
        conn=self.db.connecter()
        cursor=conn.cursor()
        try:
            cursor.execute(query, params)
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            conn.rollback()
            print("Erreur modification",e)
            return False
        finally:
            conn.close()

    def modifier_utilisateur(self, id,  identifiant=None, nom=None, prenom=None, specialite=None, groupe_nom=None, filiere_nom=None):
        return self._executer_modification("""UPDATE utilisateur 
                                              SET identifiant = COALESCE(?, identifiant) , nom =COALESCE(?, nom) , prenom = COALESCE(?, prenom), specialite = COALESCE(?, specialite),
                                                groupe_nom = COALESCE(?, groupe_nom), filiere_nom = COALESCE(?, filiere_nom)
                                              WHERE id = ?""",(identifiant, nom, prenom, specialite, groupe_nom, filiere_nom, id))

    def modifier_mot_de_passe(self, id, mot_de_passe_hash):
        return self._executer_modification("UPDATE utilisateur SET mot_de_passe_hash = ? WHERE id = ?",
                                           (mot_de_passe_hash, id))

    def modifier_filiere(self, id, nom=None, description=None):
        return self._executer_modification("UPDATE filiere SET nom = COALESCE(?, nom), description = COALESCE(?, description) WHERE id = ?",
                                           (nom, description, id))

    def modifier_groupe(self, id, nom=None, niveau=None, nombre_etudiants=None,filiere_nom=None):
        return self._executer_modification("""UPDATE groupe SET nom = COALESCE(?, nom), niveau = COALESCE(?, niveau),
                                                            nombre_etudiants = COALESCE(?, nombre_etudiants), filiere_nom = COALESCE(?, filiere_nom)
                                                            WHERE id = ?""",(nom, niveau, nombre_etudiants, filiere_nom, id))

    def modifier_salle(self, id, numero=None, capacite=None, type_salle=None):
        return self._executer_modification("""UPDATE salle SET numero = COALESCE(?, numero), capacite = COALESCE(?, capacite), type_salle = COALESCE(?, type_salle)
                                            WHERE id = ?""",
                                           (numero, capacite, type_salle, id))

    def modifier_equipement(self, id, nom=None, quantite=None, description=None):
        return self._executer_modification("""UPDATE equipements SET nom = COALESCE(?, nom), quantite = COALESCE(?,
                                                                 quantite), description = COALESCE(?, description)
                                                                 WHERE id = ?""",
                                           (nom, quantite, description, id))

    def modifier_matiere(self, id, nom=None, type_seance=None, volume_horaire=None, equipements_requis=None):
        eq_requis=", ".join(equipements_requis) if isinstance(equipements_requis, list) else equipements_requis 
        return self._executer_modification("""UPDATE matiere
                                              SET nom = COALESCE(?, nom), type_seance = COALESCE(?, type_seance), volume_horaire= COALESCE(?, volume_horaire), 
                                                equipements_requis = COALESCE(?, equipements_requis) 
                                                WHERE id = ?""",(nom, type_seance, volume_horaire, eq_requis, id))

    def modifier_disponibilite(self, id, jour=None, heure_debut=None, heure_fin=None, disponible=None):
        disponible = int(disponible) if disponible is not None else None
        return self._executer_modification("""UPDATE disponibilite 
                                                SET jour = COALESCE(?, jour), heure_debut = COALESCE(?, heure_debut),
                                                  heure_fin = COALESCE(?, heure_fin), disponible = COALESCE(?, disponible) 
                                                  WHERE id = ? """,
                                                (jour, heure_debut, heure_fin, disponible, id))

    def modifier_seance(self, id, matiere=None, enseignant=None, salle=None, jour=None, heure_debut=None, heure_fin=None, groupe=None, filiere=None):
        return self._executer_modification("""UPDATE seances SET matiere = COALESCE(?, matiere), enseignant = COALESCE(?, enseignant), salle = COALESCE(?, salle),
                                                 jour = COALESCE(?, jour), heure_debut = COALESCE(?, heure_debut), heure_fin = COALESCE(?, heure_fin), groupe = COALESCE(?, groupe), filiere = COALESCE(?, filiere)
                                                 WHERE id = ? """,(matiere, enseignant, salle, jour, heure_debut, heure_fin, groupe, filiere, id))

    def modifier_reservation(self, id, salle=None, jour=None, heure_debut=None, heure_fin=None, statut=None, date=None, motif=None):
        return self._executer_modification("""UPDATE reservation SET salle = COALESCE(?, salle),
                                                       jour = COALESCE(?, jour), heure_debut = COALESCE(?, heure_debut), heure_fin = COALESCE(?, heure_fin),
                                                       statut = COALESCE(?, statut), date = COALESCE(?, date), motif = COALESCE(?, motif)
                                                  WHERE id = ? """,
                                                (salle, jour, heure_debut, heure_fin, statut, date, motif, id))

   