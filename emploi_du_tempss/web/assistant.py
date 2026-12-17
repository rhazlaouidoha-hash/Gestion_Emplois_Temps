"""Assistant du site : répond aux questions à partir des données de la base (sans IA externe)."""

import re
import unicodedata
from datetime import datetime

import integration
from backend.generation_optimisation import JOURS
from backend.recherche_salles import rechercher_salles_libres
from database.lecture_db import lecturedb

DUREE_MINUTES = 90


def _norm(texte):
    texte = unicodedata.normalize("NFD", (texte or "").lower())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def _rep(texte, url=None, libelle=None):
    rep = {"reponse": texte}
    if url:
        rep["lien"] = {"url": url, "texte": libelle or "Ouvrir"}
    return rep


def _nom_jour(indice):
    return JOURS[indice] if indice < len(JOURS) else None


def _jour_demande(q, maintenant):
    """Retourne (jour, hors_semaine). hors_semaine=True si la question vise le dimanche."""
    if "dimanche" in q:
        return None, True
    for jour in JOURS:
        if _norm(jour) in q:
            return jour, False
    if "demain" in q:
        indice = (maintenant.weekday() + 1) % 7
    elif "aujourd" in q:
        indice = maintenant.weekday()
    else:
        return None, False
    jour = _nom_jour(indice)
    return jour, jour is None


def _heure(q):
    m = re.search(r"\b(\d{1,2})\s*(?:h|:)\s*(\d{2})?", q)
    if not m:
        return None
    h, mn = int(m.group(1)), int(m.group(2) or 0)
    if h > 23 or mn > 59:
        return None
    return h * 60 + mn


def _fmt(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _cle(s):
    return (JOURS.index(s.jour) if s.jour in JOURS else 99, s.heure_debut or "")


def _ligne(s, role):
    morceaux = [f"{s.heure_debut}-{s.heure_fin}", s.matiere, f"salle {s.salle}"]
    if role != "Etudiant":
        morceaux.append(f"groupe {s.groupe}")
    if role != "Enseignant":
        morceaux.append(str(s.enseignant))
    return "• " + " · ".join(morceaux)


def _mes_seances(lect, ligne):
    seances = [s for s in integration.charger_seances(lect) if s.est_planifiee()]
    if ligne["role"] == "Enseignant":
        return [s for s in seances if s.enseignant == ligne["identifiant"]]
    if ligne["role"] == "Etudiant":
        return [s for s in seances if s.groupe == ligne["groupe_nom"]]
    return seances


def _prochain(seances, maintenant):
    heure = maintenant.strftime("%H:%M")
    for decalage in range(0, 8):
        jour = _nom_jour((maintenant.weekday() + decalage) % 7)
        if jour is None:
            continue
        du_jour = sorted((s for s in seances if s.jour == jour
                          and (decalage > 0 or (s.heure_debut or "") > heure)),
                         key=lambda s: s.heure_debut or "")
        if du_jour:
            return du_jour[0], decalage
    return None, None


AIDE = {
    "Administrateur": ["Combien de séances sont placées ?", "Salles libres lundi à 9h",
                       "Demandes de réservation en attente", "Comment exporter l'emploi du temps ?"],
    "Enseignant": ["Quel est mon prochain cours ?", "Mon emploi du temps demain",
                   "Salles libres jeudi à 14h pour 30 étudiants", "Mes demandes de réservation",
                   "Comment signaler une indisponibilité ?"],
    "Etudiant": ["Quel est mon prochain cours ?", "Mon emploi du temps lundi",
                 "Salles libres mardi à 10h45"],
}


def repondre(question, nom_db, identifiant, maintenant=None):
    maintenant = maintenant or datetime.now()
    q = _norm(question)
    lect = lecturedb(nom_db)
    ligne = lect.get_utilisateur_identifiant(identifiant) if identifiant else None
    if not ligne:
        return _rep("Veuillez vous reconnecter.")
    role = ligne["role"]

    # ---- indisponibilités
    if "indispon" in q:
        if role == "Enseignant":
            return _rep("Vous pouvez signaler une indisponibilité (jour et plage horaire) : "
                        "l'emploi du temps est réajusté automatiquement.",
                        "/enseignant/indisponibilite", "Signaler une indisponibilité")
        if role == "Administrateur":
            return _rep("Vous pouvez enregistrer l'indisponibilité d'un enseignant : "
                        "les séances concernées sont déplacées automatiquement.",
                        "/admin/indisponibilites", "Gérer les indisponibilités")
        return _rep("Les indisponibilités sont signalées par les enseignants ou l'administration. "
                    "Les changements apparaissent dans l'historique des modifications.",
                    "/etudiant/modifications", "Voir les modifications")

    # ---- salles libres
    if "salle" in q and any(m in q for m in ("libre", "dispo", "vacant", "vide")):
        jour, hors = _jour_demande(q, maintenant)
        if hors:
            return _rep("Il n'y a pas de créneaux le dimanche.")
        debut = _heure(q)
        if jour is None or debut is None:
            return _rep("Précisez le jour et l'heure, par exemple : « salles libres lundi à 9h ».",
                        "/salles", "Recherche avancée")
        fin = debut + DUREE_MINUTES
        if fin > 23 * 60 + 59:
            return _rep("Cet horaire est trop tardif.")
        try:
            libres = rechercher_salles_libres(
                jour, _fmt(debut), _fmt(fin), integration.charger_salles(lect),
                integration.charger_seances(lect), integration.charger_reservations(lect, "Acceptée"))
        except ValueError:
            return _rep("Horaire invalide.")
        m = re.search(r"(\d+)\s*(?:etudiants?|personnes?|places?|eleves?)", q)
        if m:
            minimum = int(m.group(1))
            libres = [s for s in libres if getattr(s, "capacite", 0) >= minimum]
        entete = f"Salles libres le {jour.lower()} de {_fmt(debut)} à {_fmt(fin)}"
        if not libres:
            return _rep(entete + " : aucune salle ne correspond.", "/salles", "Recherche avancée")
        lignes = [f"• {s.numero} ({getattr(s, 'capacite', '?')} places)" for s in libres]
        return _rep(entete + " :\n" + "\n".join(lignes), "/salles", "Recherche avancée")

    # ---- réservations
    if "reserv" in q:
        reservations = integration.charger_reservations(lect)
        if role == "Enseignant":
            mes = [r for r in reservations if r.enseignant == ligne["identifiant"]]
            if not mes:
                return _rep("Vous n'avez aucune demande de réservation.",
                            "/enseignant/reservations", "Faire une demande")
            lignes = [f"• Salle {r.salle} · {r.jour} {r.heure_debut}-{r.heure_fin}"
                      f"{' · ' + str(r.date) if r.date else ''} : {r.statut}" for r in mes]
            return _rep("Vos demandes :\n" + "\n".join(lignes),
                        "/enseignant/reservations", "Voir mes demandes")
        if role == "Administrateur":
            attente = [r for r in reservations if "attente" in _norm(r.statut)]
            return _rep(f"{len(attente)} demande(s) de réservation en attente de décision.",
                        "/admin/reservations", "Traiter les demandes")
        return _rep("Les réservations ponctuelles sont faites par les enseignants. "
                    "Vous pouvez chercher une salle libre pour vos révisions.", "/salles", "Chercher une salle")

    # ---- export / génération (administrateur)
    if any(m in q for m in ("export", "pdf", "excel", "csv", "telecharger")):
        if role == "Administrateur":
            return _rep("Depuis la page Emploi du temps, les boutons PDF, XLSX et CSV exportent "
                        "ce qui est affiché (filière et groupe choisis).", "/admin", "Ouvrir l'emploi du temps")
        return _rep("L'export est réservé à l'administrateur.")
    if "generer" in q or "generation" in q:
        if role == "Administrateur":
            return _rep("Le bouton « Générer l'emploi du temps » place automatiquement les séances.",
                        "/admin", "Ouvrir l'emploi du temps")
        return _rep("La génération est réservée à l'administrateur.")

    # ---- prochain cours
    if "prochain" in q or "suivant" in q:
        seance, decalage = _prochain(_mes_seances(lect, ligne), maintenant)
        if seance is None:
            return _rep("Aucune séance planifiée pour le moment.")
        quand = "aujourd'hui" if decalage == 0 else "demain" if decalage == 1 else seance.jour.lower()
        return _rep(f"Prochaine séance ({quand}) :\n{_ligne(seance, role)}")

    # ---- emploi du temps
    jour, hors = _jour_demande(q, maintenant)
    if hors:
        return _rep("Il n'y a pas de séances le dimanche.")
    if jour or any(m in q for m in ("emploi", "cours", "seance", "planning", "semaine")):
        seances = _mes_seances(lect, ligne)
        if role == "Administrateur" and not jour:
            total = integration.charger_seances(lect)
            placees = sum(1 for s in total if s.est_planifiee())
            return _rep(f"{placees} séance(s) placée(s), {len(total) - placees} non placée(s).",
                        "/admin", "Ouvrir l'emploi du temps")
        if jour:
            du_jour = sorted((s for s in seances if s.jour == jour), key=_cle)
            if not du_jour:
                return _rep(f"Aucune séance le {jour.lower()}.")
            return _rep(f"Séances du {jour.lower()} :\n" + "\n".join(_ligne(s, role) for s in du_jour))
        triees = sorted(seances, key=_cle)
        if not triees:
            return _rep("Aucune séance planifiée pour le moment.")
        lignes = [f"• {s.jour} " + _ligne(s, role)[2:] for s in triees[:12]]
        suite = f"\n… et {len(triees) - 12} autre(s)." if len(triees) > 12 else ""
        return _rep("Vos séances :\n" + "\n".join(lignes) + suite)

    # ---- modifications (étudiant)
    if any(m in q for m in ("modification", "changement", "mise a jour")):
        return _rep("L'historique des modifications de l'emploi du temps est disponible ici.",
                    "/etudiant/modifications", "Voir les modifications")

    # ---- aide
    exemples = "\n".join("• " + x for x in AIDE.get(role, []))
    if any(m in q for m in ("bonjour", "salut", "bonsoir", "hello", "aide", "help", "merci")) or not q:
        return _rep("Je peux vous renseigner sur votre emploi du temps, les salles libres et les "
                    "réservations. Exemples :\n" + exemples)
    return _rep("Je n'ai pas compris la question. Exemples :\n" + exemples)