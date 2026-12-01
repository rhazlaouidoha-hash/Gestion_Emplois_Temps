import sqlite3

try:
    from database.connexion import connexiondb
except ImportError:
    from connexion import connexiondb

class supprimerdb:
    def __init__(self):
        self.db=connexiondb()

    def _executer_suppression(self, query, params=()):
        conn=self.db.connecter()
        cursor=conn.cursor()
        try:
            cursor.execute(query,params)
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e :
            print("Erreur suppression", e)
            return False
        finally:
            conn.close()

    def supprimer_utilisateur(self, id):
        return self._executer_suppression("DELETE FROM utilisateur WHERE id = ?",(id,))

    def supprimer_filiere(self, id):
            return self._executer_suppression("DELETE FROM filiere WHERE id = ?",(id,))

    def supprimer_groupe(self, id):
            return self._executer_suppression("DELETE FROM groupe WHERE id = ?",(id,))

    def supprimer_salle(self, id):
            return self._executer_suppression("DELETE FROM salle WHERE id = ?",(id,))

    def supprimer_equipement(self, id):
            return self._executer_suppression("DELETE FROM equipements WHERE id = ?",(id,))

    def supprimer_matiere(self, id):
            return self._executer_suppression("DELETE FROM matiere WHERE id = ?",(id,))

    def supprimer_disponibilite(self, id):
            return self._executer_suppression("DELETE FROM disponibilite WHERE id = ?",(id,))

    def supprimer_seance(self, id):
            return self._executer_suppression("DELETE FROM seances WHERE id = ?",(id,))

    def vider_seances(self):
            return self._executer_suppression("DELETE FROM seances")

    def supprimer_reservation(self, id):
            return self._executer_suppression("DELETE FROM reservation WHERE id = ?",(id,))