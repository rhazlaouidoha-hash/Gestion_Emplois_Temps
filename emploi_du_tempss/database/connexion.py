import os
import sqlite3

# La base est toujours créée à la racine du projet, quel que soit le dossier de lancement.
CHEMIN_PAR_DEFAUT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "emploi.db")


class connexiondb:
    def __init__(self, nom_db=None):
        self.nom_db = nom_db or CHEMIN_PAR_DEFAUT
        self.create_tables()

    def connecter(self):
        conn = sqlite3.connect(self.nom_db)
        conn.execute("PRAGMA FOREIGN_KEYS = ON")
        return conn

    def create_tables(self):
        conn = self.connecter()
        cursor = conn.cursor()

        cursor.execute("""CREATE TABLE IF NOT EXISTS filiere(id INTEGER PRIMARY KEY AUTOINCREMENT,
                           nom TEXT NOT NULL UNIQUE,
                           description TEXT)""")

        cursor.execute("""CREATE TABLE IF NOT EXISTS salle(id INTEGER PRIMARY KEY AUTOINCREMENT,
                         numero TEXT NOT NULL UNIQUE,
                         capacite INTEGER NOT NULL,
                         type_salle TEXT NOT NULL)""")

        cursor.execute("""CREATE TABLE IF NOT EXISTS matiere(id INTEGER PRIMARY KEY AUTOINCREMENT,
                            nom TEXT NOT NULL UNIQUE,
                            volume_horaire INTEGER NOT NULL,
                            type_seance TEXT NOT NULL,
                            equipements_requis TEXT) """)

        cursor.execute("""CREATE TABLE IF NOT EXISTS groupe(id INTEGER PRIMARY KEY AUTOINCREMENT,
                             nom TEXT NOT NULL UNIQUE,
                             niveau TEXT NOT NULL,
                             nombre_etudiants INTEGER NOT NULL,
                             filiere_nom TEXT,
                             FOREIGN KEY (filiere_nom) REFERENCES filiere(nom) ON DELETE CASCADE ON UPDATE CASCADE) """)

        cursor.execute("""CREATE TABLE IF NOT EXISTS utilisateur(id INTEGER PRIMARY KEY AUTOINCREMENT,
                            nom TEXT NOT NULL,
                            prenom TEXT NOT NULL,
                            identifiant TEXT NOT NULL UNIQUE,
                            mot_de_passe_hash BLOB NOT NULL,
                            role TEXT NOT NULL CHECK(role IN('Administrateur', 'Enseignant', 'Etudiant')),
                            specialite TEXT,
                            groupe_nom TEXT,
                            filiere_nom TEXT,
                            FOREIGN KEY (groupe_nom) REFERENCES groupe(nom) ON DELETE SET NULL ON UPDATE CASCADE,
                            FOREIGN KEY (filiere_nom) REFERENCES filiere(nom) ON DELETE SET NULL ON UPDATE CASCADE ) """)

        cursor.execute("""CREATE TABLE IF NOT EXISTS equipements(id INTEGER PRIMARY KEY AUTOINCREMENT,
                            nom TEXT NOT NULL,
                            quantite INTEGER NOT NULL,
                            description TEXT,
                            salle_numero TEXT,
                            FOREIGN KEY (salle_numero) REFERENCES salle(numero) ON DELETE CASCADE ON UPDATE CASCADE) """)

        cursor.execute("""CREATE TABLE IF NOT EXISTS disponibilite(id INTEGER PRIMARY KEY AUTOINCREMENT,
                            enseignant TEXT NOT NULL,
                            jour TEXT NOT NULL ,
                            heure_debut TEXT NOT NULL,
                            heure_fin TEXT NOT NULL,
                            disponible INTEGER NOT NULL,
                            FOREIGN KEY (enseignant) REFERENCES utilisateur(identifiant) ON DELETE CASCADE ON UPDATE CASCADE) """)

        cursor.execute("""CREATE TABLE IF NOT EXISTS seances(id INTEGER PRIMARY KEY AUTOINCREMENT,
                            matiere TEXT NOT NULL,
                            enseignant TEXT NOT NULL,
                            salle TEXT,
                            groupe TEXT NOT NULL,
                            filiere TEXT NOT NULL,
                            jour TEXT,
                            heure_debut TEXT,
                            heure_fin TEXT,
                            FOREIGN KEY (matiere) REFERENCES matiere(nom) ON DELETE CASCADE ON UPDATE CASCADE,
                            FOREIGN KEY (enseignant) REFERENCES utilisateur(identifiant) ON DELETE CASCADE ON UPDATE CASCADE,
                            FOREIGN KEY (salle) REFERENCES salle(numero) ON DELETE SET NULL ON UPDATE CASCADE,
                            FOREIGN KEY (groupe) REFERENCES groupe(nom) ON DELETE CASCADE ON UPDATE CASCADE,
                            FOREIGN KEY (filiere) REFERENCES filiere(nom) ON DELETE CASCADE ON UPDATE CASCADE) """)

        cursor.execute("""CREATE TABLE IF NOT EXISTS reservation(id INTEGER PRIMARY KEY AUTOINCREMENT,
                            enseignant TEXT NOT NULL,
                            salle TEXT NOT NULL,
                            jour TEXT NOT NULL,
                            heure_debut TEXT NOT NULL,
                            heure_fin TEXT NOT NULL,
                            statut TEXT NOT NULL,
                            date TEXT,
                            motif TEXT,
                            FOREIGN KEY (enseignant) REFERENCES utilisateur(identifiant) ON DELETE CASCADE ON UPDATE CASCADE,
                            FOREIGN KEY (salle) REFERENCES salle(numero) ON DELETE CASCADE ON UPDATE CASCADE ) """)

        # Journal des changements d'emploi du temps (étudiants : mises à jour en direct)
        cursor.execute("""CREATE TABLE IF NOT EXISTS modifications(id INTEGER PRIMARY KEY AUTOINCREMENT,
                            date_heure TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                            description TEXT NOT NULL) """)

        # Ancienne base sans date/motif : on ajoute les colonnes sans rien perdre
        cursor.execute("PRAGMA table_info(reservation)")
        colonnes = [ligne[1] for ligne in cursor.fetchall()]
        if "date" not in colonnes:
            cursor.execute("ALTER TABLE reservation ADD COLUMN date TEXT")
        if "motif" not in colonnes:
            cursor.execute("ALTER TABLE reservation ADD COLUMN motif TEXT")

        conn.commit()
        conn.close()


if __name__ == "__main__":
    connexiondb()
