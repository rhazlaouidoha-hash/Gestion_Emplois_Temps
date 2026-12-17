"""Lancer :  python3 -m unittest discover -s tests -t . -v"""
import os
import tempfile
import unittest

from classes.utilisateur import Utilisateur
from classes.enseignant import Enseignant
from classes.salle import Salle
from classes.equipement import Equipement
from classes.seance import Seance
from classes.reservation import Reservation
from classes.disponibilite import Disponibilite
from classes.groupe import Groupe
from backend.controller import (verifier_seance, generer_planning,
                                reajuster_planning, statistiques)
from backend.verification_conflits import detecter_conflits
import integration
import main


class TestClasses(unittest.TestCase):
    def test_mot_de_passe(self):
        ens = Enseignant(1, "A", "B", "sara01", Utilisateur.hasher("1234"), "Python")
        self.assertTrue(ens.verifier_identifiants("sara01", "1234"))
        self.assertFalse(ens.verifier_identifiants("sara01", "autre"))

    def test_mot_de_passe_en_texte(self):
        ens = Enseignant(1, "A", "B", "s", Utilisateur.hasher("x").decode(), "P")
        self.assertTrue(ens.verifier_identifiants("s", "x"))

    def test_salle_adaptee(self):
        s = Salle(1, "B12", 30, "TP")
        s.ajouter_equipement(Equipement(1, "Projecteur", 1, ""))
        self.assertTrue(s.est_adaptee(25, ["Projecteur"]))
        self.assertFalse(s.est_adaptee(40))
        self.assertFalse(s.est_adaptee(10, ["PC"]))

    def test_chevauche(self):
        a = Seance(1, "M", "e", "G1", "F", "B12", "Lundi", "09:00", "10:30")
        b = Seance(2, "M", "e", "G1", "F", "B12", "Lundi", "10:00", "11:00")
        c = Seance(3, "M", "e", "G1", "F", "B12", "Lundi", "10:30", "12:00")
        self.assertTrue(a.chevauche(b))
        self.assertFalse(a.chevauche(c))
        self.assertFalse(a.chevauche(Seance(4, "M", "e", "G1", "F")))

    def test_recherche_salle_enseignant(self):
        ens = Enseignant(1, "A", "B", "sara01", b"x", "Python")
        s = Salle(1, "B12", 30, "TP")
        seances = [Seance(1, "Py", "sara01", "G1", "I", "B12", "Lundi", "09:00", "10:30")]
        self.assertEqual(len(ens.rechercher_salles_libres([s], seances, "Lundi", "09:00", "10:30")), 0)
        self.assertEqual(len(ens.rechercher_salles_libres([s], seances, "Lundi", "10:30", "12:00")), 1)
        self.assertEqual(len(ens.rechercher_salles_libres([s], [], "Lundi", "09:00", "10:30", effectif=40)), 0)

    def test_reservation_acceptee_bloque_salle(self):
        ens = Enseignant(1, "A", "B", "sara01", b"x", "Python")
        s = Salle(1, "B12", 30, "TP")
        r = Reservation(1, "sara01", "B12", "Samedi", "09:00", "10:30", "2026-12-19", "Rattrapage")
        self.assertEqual(len(ens.rechercher_salles_libres([s], [], "Samedi", "09:00", "10:30", reservations=[r])), 1)
        r.accepter()
        self.assertEqual(len(ens.rechercher_salles_libres([s], [], "Samedi", "09:00", "10:30", reservations=[r])), 0)

    def test_groupe_filiere_nom(self):
        self.assertEqual(Groupe(1, "G1", "L3", 30, filiere_nom="Info").filiere_nom, "Info")


class TestBackend(unittest.TestCase):
    def setUp(self):
        self.salle = Salle(1, "B12", 30, "TP")
        self.salle.ajouter_equipement(Equipement(1, "PC", 1, ""))

    def test_pas_de_conflit_avec_soi_meme(self):
        s = Seance(1, "Py", "e", "G1", "I", "B12", "Lundi", "09:00", "10:30")
        ok, msgs = detecter_conflits(s, [s])
        self.assertTrue(ok)
        self.assertEqual(msgs, [])

    def test_seance_non_planifiee_ne_plante_pas(self):
        a = Seance(1, "Py", "e", "G1", "I", "B12", "Lundi", "09:00", "10:30")
        pas_placee = Seance(2, "SQL", "e2", "G2", "I")
        ok, _ = detecter_conflits(a, [pas_placee])
        self.assertTrue(ok)

    def test_conflits_detectes(self):
        a = Seance(1, "Py", "e", "G1", "I", "B12", "Lundi", "09:00", "10:30")
        b = Seance(2, "SQL", "e", "G1", "I", "B12", "Lundi", "10:00", "11:00")
        ok, msgs = detecter_conflits(b, [a])
        self.assertFalse(ok)
        self.assertEqual(len(msgs), 3)  # salle + enseignant + groupe

    def test_verifier_seance_capacite_equipement(self):
        s = Seance(1, "Py", "e", "G1", "I", "B12", "Lundi", "09:00", "10:30")
        self.assertTrue(verifier_seance(s, [], salles=[self.salle], effectif=25, equipements=["PC"])[0])
        self.assertFalse(verifier_seance(s, [], salles=[self.salle], effectif=50, equipements=["PC"])[0])
        self.assertFalse(verifier_seance(s, [], salles=[self.salle], effectif=10, equipements=["Projecteur"])[0])

    def test_generation_sans_conflit_et_tri(self):
        seances = [Seance(i, "Py", "e", f"G{i}", "I") for i in range(1, 4)]
        planning, non = generer_planning([self.salle], seances, [], {"G1": 20, "G2": 20, "G3": 20}, {"Py": ["PC"]})
        self.assertEqual(len(planning), 3)
        self.assertEqual(non, [])
        for s in planning:
            self.assertTrue(verifier_seance(s, planning)[0])

    def test_effectif_trop_grand_non_place(self):
        seances = [Seance(1, "Py", "e", "G1", "I")]
        planning, non = generer_planning([self.salle], seances, [], {"G1": 100}, {})
        self.assertEqual(len(non), 1)
        self.assertIsNone(non[0].salle)

    def test_indisponibilite_respectee_et_reajustement(self):
        seances = [Seance(1, "Py", "e", "G1", "I")]
        planning, _ = generer_planning([self.salle], seances, [], {"G1": 10}, {})
        premier = (planning[0].jour, planning[0].heure_debut)
        dispo = Disponibilite(1, "e", planning[0].jour, "08:00", "18:00", False)
        nouveau, deplacees, non = reajuster_planning(planning, [dispo], [self.salle], {"G1": 10}, {})
        self.assertEqual(len(deplacees), 1)
        self.assertEqual(non, [])
        self.assertNotEqual((nouveau[0].jour, nouveau[0].heure_debut), premier)

    def test_statistiques(self):
        s = Seance(1, "Py", "e", "G1", "I", "B12", "Lundi", "09:00", "10:30")
        stats = statistiques([self.salle], [s])
        self.assertEqual(stats["taux_occupation"]["B12"], 5.0)  # 1 créneau sur 20


class TestBaseDeDonnees(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp()
        self.db = os.path.join(self.dossier, "test.db")
        main.remplir_donnees(self.db)

    def test_equipements_salle_charges(self):
        salles = integration.charger_salles(integration.lecturedb(self.db))
        b12 = [s for s in salles if s.numero == "B12"][0]
        self.assertEqual(sorted(e.nom for e in b12.equipements), ["PC", "Projecteur"])

    def test_dicos(self):
        effectifs, equipements = integration.charger_dicos(integration.lecturedb(self.db))
        self.assertEqual(effectifs["G1"], 30)
        self.assertEqual(equipements["Python"], ["PC"])

    def test_connexion(self):
        lecture = integration.lecturedb(self.db)
        self.assertIsNotNone(integration.connecter(lecture, "sara01", "1234"))
        self.assertIsNone(integration.connecter(lecture, "sara01", "faux"))
        self.assertIsNone(integration.connecter(lecture, "inconnu", "1234"))
        etu = integration.connecter(lecture, "yass03", "abcd")
        self.assertEqual((etu.role, etu.groupe), ("Etudiant", "G1"))

    def test_generation_complete_et_reajustement(self):
        planning, non = integration.generer_et_sauvegarder(self.db)
        self.assertEqual(len(planning), 6)
        self.assertEqual(non, [])
        en_base = integration.charger_seances(integration.lecturedb(self.db))
        self.assertTrue(all(s.est_planifiee() for s in en_base))
        for s in en_base:
            self.assertTrue(verifier_seance(s, en_base)[0])

        deplacees, non = integration.signaler_indisponibilite_et_reajuster(
            self.db, "ali02", "Mardi", "09:00", "12:15")
        apres = integration.charger_seances(integration.lecturedb(self.db))
        for s in apres:
            if s.enseignant == "ali02" and s.jour == "Mardi":
                self.assertTrue(s.heure_debut >= "14:00")
        self.assertTrue(integration.lecturedb(self.db).get_modifications())

    def test_reservation_date_motif(self):
        r = Reservation(None, "sara01", "B12", "Samedi", "09:00", "10:30", "2026-12-19", "Rattrapage")
        integration.ajoutdb(self.db).ajouter_reservation(r)
        lue = integration.charger_reservations(integration.lecturedb(self.db))[0]
        self.assertEqual((lue.date, lue.motif, lue.statut), ("2026-12-19", "Rattrapage", "En attente"))


if __name__ == "__main__":
    unittest.main()
