# Gestion automatique des emplois du temps (Python POO + interface web HTML/CSS)

## Lancer le site (Mac)
```
cd Gestion_Emplois_Temps
pip3 install -r requirements.txt        # une seule fois
python3 run.py
```
Puis ouvrir **http://127.0.0.1:8000** dans le navigateur (Ctrl+C dans le terminal pour arrêter).
Au premier lancement, des données d'exemple sont créées (base `emploi.db`).
Pour repartir de zéro : supprimer `emploi.db` et relancer.

Comptes d'exemple : `admin / admin123` · `sara01 / 1234` · `ali02 / 5678` (enseignants) · `yass03 / abcd` (étudiant)

Autres commandes :
```
python3 main.py                                   # démo en console (sans site)
python3 -m unittest discover -s tests -t . -v     # 44 tests automatiques
```

## Structure
| Dossier / fichier | Rôle |
|---|---|
| `classes/` | Classes POO : Utilisateur, Administrateur, Enseignant, Etudiant, Salle, Equipement, Matiere, Filiere, Groupe, Seance, Disponibilite, Reservation |
| `database/` | SQLite : connexion, ajouter / lire / modifier / supprimer |
| `backend/` | Conflits, disponibilités, recherche de salles, génération, réajustement, statistiques, export |
| `integration.py` | Liaison base <-> objets <-> algorithmes (connexion, génération, réajustement, réservations, export) |
| `web/routes.py` | Les pages (Flask) : chaque route appelle `integration.py` / `backend/` |
| `web/templates/` | **HTML** (Jinja) : une page par écran + `base.html` + `_grille.html` |
| `web/static/style.css` | **CSS** |
| `run.py` | Lance le site |
| `main.py`, `tests/` | Démo console et tests |

## Pages par profil
- **Administrateur** : emploi du temps (grille, filtre par groupe, génération automatique, export PDF / Excel / CSV), **utilisateurs** (créer / supprimer des comptes, changer un mot de passe), **filières et groupes** (créer, modifier l'effectif, supprimer), **matières** (créer, supprimer), salles et séances à planifier, réservations (accepter / refuser), indisponibilités (réajustement automatique), recherche de salles, statistiques (taux d'occupation, créneaux surchargés, occupation en direct, rafraîchie toutes les 30 s).
- **Enseignant** : son emploi du temps, recherche de salle vacante (horaire, capacité, équipements), demande de réservation ponctuelle, signalement d'indisponibilité.
- **Étudiant** : emploi du temps de son groupe ou de sa filière (rafraîchi toutes les 30 s), dernières modifications, recherche de salle / créneau libre.

## Règles communes
- Heures au format `"HH:MM"`.
- Dans une séance : `enseignant` = identifiant, `salle` = numéro, `matiere` / `groupe` / `filiere` = nom.
- `Disponibilite.disponible = False` veut dire : enseignant **indisponible**.
- Imports depuis la racine du projet : `from classes.seance import Seance`.

## Sécurité (déjà en place)
Mots de passe hachés (bcrypt) · jeton CSRF sur tous les formulaires POST · pages protégées par rôle (403 sinon) ·
HTML échappé automatiquement (pas de XSS) · requêtes SQL paramétrées.
`python3 run.py` utilise le serveur de développement de Flask : suffisant pour la démonstration, pas pour une mise en ligne.

## Limites connues
- 4 créneaux fixes de 1h30 (pas de séance de 3h) ; chaque `Seance` est placée une seule fois (créer autant de séances que nécessaire).
- Un cours de toute la filière n'entre pas en conflit avec les TD de ses groupes (seul le même `groupe` est comparé).
- `ON DELETE CASCADE` : supprimer une filière supprime ses groupes et leurs séances.
- Pas de modification d'un compte existant (nom, groupe…) ni d'une matière : supprimer puis recréer. Supprimer une filière, un groupe, une matière ou un enseignant supprime aussi ses séances (une confirmation est demandée).
