class Groupe:

    def __init__(self, id, nom, niveau, nombre_etudiants, filiere_nom=None):

        self.id = id
        self.nom = nom
        self.niveau = niveau
        self.nombre_etudiants = nombre_etudiants
        self.filiere_nom = filiere_nom      # même nom de champ que dans la base

    def afficher_infos(self):
        print("Nom :", self.nom)
        print("Niveau :", self.niveau)
        print("Nombre d'étudiants :", self.nombre_etudiants)
        print("Filière :", self.filiere_nom)

    def modifier_nombre_etudiants(self, nouveau_nombre):
        self.nombre_etudiants = nouveau_nombre
