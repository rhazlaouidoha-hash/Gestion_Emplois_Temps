"""Tests de l'interface web (client de test Flask, sans navigateur)."""
import os
import re
import tempfile
import unittest

try:
    import flask  # noqa: F401
    FLASK = True
except ImportError:
    FLASK = False

if FLASK:
    from web import create_app
    from web.demo import preparer_base


@unittest.skipUnless(FLASK, "Flask n'est pas installé")
class TestWeb(unittest.TestCase):
    def setUp(self):
        self.db = os.path.join(tempfile.mkdtemp(), "web.db")
        aide = preparer_base(self.db)
        self.app = create_app(self.db, aide, cle_secrete="test")
        self.c = self.app.test_client()

    # ---- outils
    def token(self, client=None):
        client = client or self.c
        with client.session_transaction() as s:
            s.setdefault("csrf_token", "tok")
            return s["csrf_token"]

    def post(self, url, data=None, client=None, suivre=True):
        client = client or self.c
        data = dict(data or {})
        data["csrf_token"] = self.token(client)
        return client.post(url, data=data, follow_redirects=suivre)

    def connexion(self, ident, mdp, client=None):
        return self.post("/login", {"identifiant": ident, "mot_de_passe": mdp}, client)

    def texte(self, r):
        return r.get_data(as_text=True)

    # ---- connexion / sécurité
    def test_login_page(self):
        r = self.c.get("/login")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Se connecter", self.texte(r))

    def test_acces_sans_connexion_redirige(self):
        for url in ("/admin", "/enseignant", "/etudiant", "/salles"):
            r = self.c.get(url)
            self.assertEqual(r.status_code, 302)
            self.assertIn("/login", r.headers["Location"])

    def test_mauvais_mot_de_passe(self):
        r = self.connexion("sara.bennani", "faux")
        self.assertIn("incorrect", self.texte(r))
        self.assertEqual(self.c.get("/enseignant").status_code, 302)

    def test_csrf_obligatoire(self):
        self.c.get("/login")
        r = self.c.post("/login", data={"identifiant": "admin", "mot_de_passe": "admin123"})
        self.assertEqual(r.status_code, 400)

    def test_roles_cloisonnes(self):
        self.connexion("aya.tazi", "aya.tazi.12345")
        self.assertEqual(self.c.get("/admin").status_code, 403)
        self.assertEqual(self.c.get("/enseignant").status_code, 403)
        self.assertEqual(self.c.get("/etudiant").status_code, 200)

    def test_deconnexion(self):
        self.connexion("abdellah.alaoui", "abdellah.alaoui.12345")
        self.post("/logout")
        self.assertEqual(self.c.get("/admin").status_code, 302)

    def test_redirection_selon_role(self):
        r = self.connexion("sara.bennani", "sara.bennani.12345")
        self.assertIn("Mon emploi du temps", self.texte(r))

    # ---- administrateur
    def test_admin_toutes_les_pages(self):
        self.connexion("abdellah.alaoui", "abdellah.alaoui.12345")
        for url in ("/admin", "/admin/donnees", "/admin/reservations", "/admin/indisponibilites",
                    "/admin/statistiques", "/salles", "/admin?groupe=G1"):
            r = self.c.get(url)
            self.assertEqual(r.status_code, 200, url)
        self.assertEqual(self.c.get("/inexistant").status_code, 404)

    def test_admin_grille_contient_les_seances(self):
        self.connexion("abdellah.alaoui", "abdellah.alaoui.12345")
        html = self.texte(self.c.get("/admin"))
        self.assertEqual(html.count('class="seance"'), 6)
        self.assertEqual(self.texte(self.c.get("/admin?groupe=G1")).count('class="seance"'), 3)

    def test_admin_generer_et_export(self):
        self.connexion("abdellah.alaoui", "abdellah.alaoui.12345")
        self.assertIn("6 séance(s) placée(s)", self.texte(self.post("/admin/generer")))
        r = self.c.get("/admin/export?format=csv")
        self.assertEqual(r.status_code, 200)
        self.assertIn("attachment", r.headers["Content-Disposition"])
        self.assertIn("Matière", r.get_data(as_text=True))
        self.assertEqual(self.c.get("/admin/export?format=xlsx").status_code, 200)
        self.assertTrue(self.c.get("/admin/export?format=pdf").data.startswith(b"%PDF"))
        self.assertEqual(self.c.get("/admin/export?format=exe").status_code, 404)

    def test_admin_salles_et_seances(self):
        self.connexion("abdellah.alaoui", "abdellah.alaoui.12345")
        r = self.post("/admin/salles/ajouter", {"numero": "D4", "capacite": "50", "type_salle": "TP",
                                                "equipements": "Projecteur, PC"})
        self.assertIn("Salle D4 ajoutée", self.texte(r))
        self.assertIn("existe déjà", self.texte(self.post("/admin/salles/ajouter",
                      {"numero": "D4", "capacite": "50", "type_salle": "TP"})))
        self.assertIn("Numéro obligatoire", self.texte(self.post("/admin/salles/ajouter",
                      {"numero": "E5", "capacite": "abc", "type_salle": "TP"})))
        self.assertIn("Numéro obligatoire", self.texte(self.post("/admin/salles/ajouter",
                      {"numero": "E5", "capacite": "10", "type_salle": "Pirate"})))
        r = self.post("/admin/seances/ajouter", {"matiere": "Python", "enseignant": "sara.bennani", "groupe": "G1"})
        self.assertIn("Séance ajoutée", self.texte(r))
        self.assertIn("1 séance(s) non placée(s)", self.texte(self.c.get("/admin")))
        self.assertIn("7 séance(s) placée(s)", self.texte(self.post("/admin/generer")))
        self.assertIn("Salle D4 supprimée", self.texte(self.post("/admin/salles/supprimer", {"numero": "D4"})))

    def test_xss_echappe(self):
        self.connexion("abdellah.alaoui", "abdellah.alaoui.12345")
        self.post("/admin/salles/ajouter", {"numero": "<script>alert(1)</script>", "capacite": "10",
                                            "type_salle": "TD"})
        html = self.texte(self.c.get("/admin/donnees"))
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_admin_indisponibilite_reajuste(self):
        self.connexion("abdellah.alaoui", "abdellah.alaoui.12345")
        r = self.post("/admin/indisponibilites", {"enseignant": "mehdi.idrissi", "jour": "Mardi",
                                                  "debut": "09:00", "fin": "12:15"})
        self.assertIn("Indisponibilité enregistrée", self.texte(r))
        self.assertIn("mehdi.idrissi", self.texte(self.c.get("/admin/indisponibilites")))
        self.assertIn("Heure invalide", self.texte(self.post(
            "/admin/indisponibilites", {"enseignant": "mehdi.idrissi", "jour": "Mardi", "debut": "9h", "fin": "12:15"})))
        self.assertIn("Enseignant invalide", self.texte(self.post(
            "/admin/indisponibilites", {"enseignant": "aya.tazi", "jour": "Mardi", "debut": "09:00", "fin": "12:15"})))

    # ---- enseignant
    def test_enseignant_reservation_puis_decision_admin(self):
        prof = self.app.test_client()
        self.connexion("sara.bennani", "sara.bennani.12345", prof)
        self.assertEqual(prof.get("/enseignant").status_code, 200)
        r = self.post("/enseignant/reservations", {"salle": "B12", "jour": "Samedi", "date": "2026-12-19",
                                                    "debut": "09:00", "fin": "10:30", "motif": "Rattrapage"}, prof)
        self.assertIn("Demande envoyée", self.texte(r))
        self.assertIn("En attente", self.texte(prof.get("/enseignant/reservations")))
        for donnees, message in [({"salle": "B12", "jour": "Samedi", "debut": "10:00", "fin": "09:00"}, "début"),
                                 ({"salle": "ZZZ", "jour": "Samedi", "debut": "09:00", "fin": "10:00"}, "invalide"),
                                 ({"salle": "B12", "jour": "Samedi", "date": "pas-une-date",
                                   "debut": "09:00", "fin": "10:00"}, "Date invalide")]:
            self.assertIn(message, self.texte(self.post("/enseignant/reservations", donnees, prof)))
        # l'enseignant ne peut pas décider
        self.assertEqual(self.post("/admin/reservations/1/accepter", client=prof, suivre=False).status_code, 403)
        # l'admin accepte : la salle n'apparaît plus libre
        self.connexion("abdellah.alaoui", "abdellah.alaoui.12345")
        self.assertIn("Réservation acceptée", self.texte(self.post("/admin/reservations/1/accepter")))
        r = self.c.get("/salles?mode=salle&jour=Samedi&debut=09:00&fin=10:30&capacite=0&equipements=")
        self.assertNotIn("<td>B12</td>", self.texte(r))
        self.assertEqual(self.post("/admin/reservations/1/pirater", suivre=False).status_code, 404)

    def test_enseignant_indisponibilite(self):
        self.connexion("sara.bennani", "sara.bennani.12345")
        r = self.post("/enseignant/indisponibilite", {"jour": "Lundi", "debut": "09:00", "fin": "17:15"})
        self.assertIn("Indisponibilité enregistrée", self.texte(r))
        self.assertIn("Lundi", self.texte(self.c.get("/enseignant/indisponibilite")))

    # ---- étudiant
    def test_etudiant(self):
        self.connexion("aya.tazi", "aya.tazi.12345")
        html = self.texte(self.c.get("/etudiant"))
        self.assertIn("Mon groupe (G1)", html)
        self.assertEqual(html.count('class="seance"'), 3)
        self.assertGreater(self.texte(self.c.get("/etudiant?choix=filiere")).count('class="seance"'), 3)
        self.assertIn("généré automatiquement", self.texte(self.c.get("/etudiant/modifications")))

    # ---- recherche de salles
    def test_recherche_salles(self):
        self.connexion("aya.tazi", "aya.tazi.12345")
        r = self.texte(self.c.get("/salles?mode=salle&jour=Lundi&debut=09:00&fin=10:30&capacite=35&equipements="))
        self.assertIn("<td>A1</td>", r)
        self.assertNotIn("<td>C3</td>", r)
        tous = self.texte(self.c.get("/salles?mode=creneaux&capacite=0&equipements=&jour=Lundi&debut=09:00&fin=10:30"))
        self.assertIn("résultat(s)", tous)
        self.assertIn("Heure invalide", self.texte(self.c.get("/salles?mode=salle&debut=9h&fin=10:30&jour=Lundi&capacite=0")))
        self.assertIn("capacité", self.texte(self.c.get("/salles?mode=salle&debut=09:00&fin=10:30&jour=Lundi&capacite=abc")))


@unittest.skipUnless(FLASK, "Flask n'est pas installé")
class TestGestionDepuisLeSite(unittest.TestCase):
    """Tout se fait depuis le site : on part d'une base avec un seul administrateur."""

    def setUp(self):
        from classes.administrateur import Administrateur
        from classes.utilisateur import Utilisateur
        from database.ajouter_db import ajoutdb
        self.db = os.path.join(tempfile.mkdtemp(), "vide.db")
        ajoutdb(self.db).ajouter_utilisateur(
            Administrateur(None, "Root", "Admin", "admin", Utilisateur.hasher("admin123")))
        self.app = create_app(self.db, "", cle_secrete="test")
        self.c = self.app.test_client()
        self.post("/login", {"identifiant": "admin", "mot_de_passe": "admin123"})

    def token(self, client):
        with client.session_transaction() as s:
            s.setdefault("csrf_token", "tok")
            return s["csrf_token"]

    def post(self, url, data=None, client=None):
        client = client or self.c
        d = dict(data or {})
        d["csrf_token"] = self.token(client)
        return client.post(url, data=d, follow_redirects=True).get_data(as_text=True)

    def test_scenario_complet_sans_terminal(self):
        # filière, groupe, matière, salle
        self.assertIn("Filière « Info » créée", self.post("/admin/filieres/ajouter", {"nom": "Info", "description": "Licence"}))
        self.assertIn("existe déjà", self.post("/admin/filieres/ajouter", {"nom": "Info"}))
        self.assertIn("Groupe « G1 » créé", self.post("/admin/groupes/ajouter",
                      {"nom": "G1", "niveau": "L3", "nombre_etudiants": "25", "filiere": "Info"}))
        self.assertIn("Matière « Python » ajoutée", self.post("/admin/matieres/ajouter",
                      {"nom": "Python", "volume_horaire": "30", "type_seance": "TP", "equipements": "PC"}))
        self.assertIn("Salle B12 ajoutée", self.post("/admin/salles/ajouter",
                      {"numero": "B12", "capacite": "30", "type_salle": "TP", "equipements": "PC"}))
        # comptes
        self.assertIn("créé (Enseignant)", self.post("/admin/utilisateurs/ajouter", {
            "role": "Enseignant", "nom": "Alami", "prenom": "Sara", "identifiant": "sara.alami",
            "mot_de_passe": "secret1", "specialite": "Python"}))
        self.assertIn("créé (Etudiant)", self.post("/admin/utilisateurs/ajouter", {
            "role": "Etudiant", "nom": "Idrissi", "prenom": "Yassine", "identifiant": "yassine",
            "mot_de_passe": "secret2", "groupe": "G1"}))
        # séance + génération
        self.assertIn("Séance ajoutée", self.post("/admin/seances/ajouter",
                      {"matiere": "Python", "enseignant": "sara.alami", "groupe": "G1"}))
        self.assertIn("1 séance(s) placée(s)", self.post("/admin/generer"))
        # les nouveaux comptes fonctionnent
        etu = self.app.test_client()
        self.post("/login", {"identifiant": "yassine", "mot_de_passe": "secret2"}, etu)
        html = etu.get("/etudiant").get_data(as_text=True)
        self.assertIn("Python", html)
        self.assertIn("Mon groupe (G1)", html)
        prof = self.app.test_client()
        self.post("/login", {"identifiant": "sara.alami", "mot_de_passe": "secret1"}, prof)
        self.assertIn("Python", prof.get("/enseignant").get_data(as_text=True))

    def test_validations_utilisateur(self):
        base = {"role": "Enseignant", "nom": "A", "prenom": "B", "identifiant": "abc", "mot_de_passe": "123456"}
        for changement, message in [({"nom": ""}, "obligatoires"), ({"identifiant": "a b"}, "Identifiant"),
                                    ({"identifiant": "ab"}, "Identifiant"), ({"mot_de_passe": "123"}, "au moins"),
                                    ({"role": "Pirate"}, "Rôle invalide"),
                                    ({"role": "Etudiant", "groupe": "inconnu"}, "Choisissez un groupe")]:
            self.assertIn(message, self.post("/admin/utilisateurs/ajouter", dict(base, **changement)))
        self.assertIn("créé", self.post("/admin/utilisateurs/ajouter", base))
        self.assertIn("existe déjà", self.post("/admin/utilisateurs/ajouter", base))

    def test_suppression_protegee(self):
        html = self.c.get("/admin/utilisateurs").get_data(as_text=True)
        self.assertIn("(vous)", html)
        self.assertIn("propre compte", self.post("/admin/utilisateurs/1/supprimer"))
        self.post("/admin/utilisateurs/ajouter", {"role": "Administrateur", "nom": "B", "prenom": "C",
                                                  "identifiant": "admin2", "mot_de_passe": "123456"})
        autre = self.app.test_client()
        self.post("/login", {"identifiant": "admin2", "mot_de_passe": "123456"}, autre)
        self.assertIn("supprimé", self.post("/admin/utilisateurs/1/supprimer", client=autre))   # 2 admins : ok
        self.assertIn("propre compte", self.post("/admin/utilisateurs/2/supprimer", client=autre))
        self.assertEqual(len(__import__("database.lecture_db", fromlist=["x"]).lecturedb(self.db)
                             .get_tous_utilisateurs("Administrateur")), 1)   # il reste toujours un admin
        self.assertIn("introuvable", self.post("/admin/utilisateurs/99/supprimer", client=autre))

    def test_changer_mot_de_passe(self):
        self.post("/admin/utilisateurs/ajouter", {"role": "Enseignant", "nom": "A", "prenom": "B",
                                                  "identifiant": "prof1", "mot_de_passe": "ancien1"})
        self.assertIn("au moins", self.post("/admin/utilisateurs/2/mot-de-passe", {"mot_de_passe": "12"}))
        self.assertIn("Mot de passe modifié", self.post("/admin/utilisateurs/2/mot-de-passe", {"mot_de_passe": "nouveau1"}))
        client = self.app.test_client()
        self.assertIn("incorrect", self.post("/login", {"identifiant": "prof1", "mot_de_passe": "ancien1"}, client))
        self.assertIn("Mon emploi du temps", self.post("/login", {"identifiant": "prof1", "mot_de_passe": "nouveau1"}, client))

    def test_filieres_groupes_matieres_validations(self):
        self.post("/admin/filieres/ajouter", {"nom": "Info"})
        self.assertIn("obligatoires", self.post("/admin/groupes/ajouter",
                      {"nom": "G1", "niveau": "L3", "nombre_etudiants": "0", "filiere": "Info"}))
        self.assertIn("filière existante", self.post("/admin/groupes/ajouter",
                      {"nom": "G1", "niveau": "L3", "nombre_etudiants": "20", "filiere": "Zzz"}))
        self.post("/admin/groupes/ajouter", {"nom": "G1", "niveau": "L3", "nombre_etudiants": "20", "filiere": "Info"})
        self.assertIn("existe déjà", self.post("/admin/groupes/ajouter",
                      {"nom": "G1", "niveau": "L3", "nombre_etudiants": "20", "filiere": "Info"}))
        self.assertIn("Effectif modifié", self.post("/admin/groupes/1/modifier", {"nombre_etudiants": "35"}))
        self.assertIn("35", self.c.get("/admin/filieres").get_data(as_text=True))
        self.assertIn("entre 1 et 1000", self.post("/admin/groupes/1/modifier", {"nombre_etudiants": "abc"}))
        self.assertIn("obligatoires", self.post("/admin/matieres/ajouter",
                      {"nom": "X", "volume_horaire": "10", "type_seance": "Pirate"}))
        self.post("/admin/matieres/ajouter", {"nom": "SQL", "volume_horaire": "10", "type_seance": "TD"})
        self.assertIn("existe déjà", self.post("/admin/matieres/ajouter",
                      {"nom": "SQL", "volume_horaire": "10", "type_seance": "TD"}))
        self.assertIn("Matière « SQL » supprimée", self.post("/admin/matieres/1/supprimer"))
        self.assertIn("Groupe « G1 » supprimé", self.post("/admin/groupes/1/supprimer"))
        self.assertIn("Filière « Info » supprimée", self.post("/admin/filieres/1/supprimer"))
        self.assertIn("introuvable", self.post("/admin/filieres/1/supprimer"))

    def test_pages_reservees_a_ladmin(self):
        prof = self.app.test_client()
        self.post("/admin/utilisateurs/ajouter", {"role": "Enseignant", "nom": "A", "prenom": "B",
                                                  "identifiant": "prof1", "mot_de_passe": "123456"})
        self.post("/login", {"identifiant": "prof1", "mot_de_passe": "123456"}, prof)
        for url in ("/admin/utilisateurs", "/admin/filieres", "/admin/matieres"):
            self.assertEqual(prof.get(url).status_code, 403, url)
        r = prof.post("/admin/utilisateurs/ajouter", data={"csrf_token": self.token(prof), "role": "Administrateur",
                      "nom": "Hack", "prenom": "Er", "identifiant": "hacker", "mot_de_passe": "123456"})
        self.assertEqual(r.status_code, 403)

    def test_pages_s_affichent(self):
        for url in ("/admin/utilisateurs", "/admin/filieres", "/admin/matieres", "/admin/donnees"):
            self.assertEqual(self.c.get(url).status_code, 200, url)
    def test_import_excel(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            self.skipTest("openpyxl n'est pas installé")
        import io
        self.post("/admin/filieres/ajouter", {"nom": "Info"})
        self.post("/admin/groupes/ajouter", {"nom": "G1", "niveau": "L3", "nombre_etudiants": "25", "filiere": "Info"})
        classeur = Workbook()
        feuille = classeur.active
        feuille.append(["role", "nom", "prenom", "identifiant", "mot_de_passe", "groupe", "specialite"])
        feuille.append(["Etudiant", "Tazi", "Aya", "aya.tazi", "aya.tazi.12345", "G1", None])
        feuille.append(["Enseignant", "Bennani", "Sara", "sara.bennani", "sara.bennani.12345", None, "Python"])
        feuille.append(["Etudiant", "Lahlou", "Rayane", "ab", "123", "G9", None])   # refusée
        flux = io.BytesIO()
        classeur.save(flux)
        flux.seek(0)
        html = self.post("/admin/utilisateurs/importer", {"fichier": (flux, "comptes.xlsx")})
        self.assertIn("2 compte(s) créé(s)", html)
        self.assertIn("1 ligne(s) refusée(s)", html)
        client = self.app.test_client()
        self.assertIn("Mon emploi du temps", self.post(
            "/login", {"identifiant": "sara.bennani", "mot_de_passe": "sara.bennani.12345"}, client))

if __name__ == "__main__":
    unittest.main()
