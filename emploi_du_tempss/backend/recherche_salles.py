"""Recherche des salles libres et adaptées."""


def _minutes(heure):
    """Transformer HH:MM en minutes pour comparer correctement les horaires."""
    try:
        heures, minutes = str(heure).split(":")
        heures, minutes = int(heures), int(minutes)
        if not (0 <= heures <= 23 and 0 <= minutes <= 59):
            raise ValueError
        return heures * 60 + minutes
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Heure invalide. Utilisez le format HH:MM, par exemple 09:30.")


def se_chevauchent(debut1, fin1, debut2, fin2):
    """Retourner True si deux créneaux se croisent."""
    d1, f1 = _minutes(debut1), _minutes(fin1)
    d2, f2 = _minutes(debut2), _minutes(fin2)
    if d1 >= f1 or d2 >= f2:
        raise ValueError("L'heure de début doit être avant l'heure de fin.")
    return d1 < f2 and d2 < f1


def _numero_salle(salle):
    return getattr(salle, "numero", salle)


def _equipements_salle(salle):
    """Accepter une liste de noms ou une liste d'objets Equipement."""
    return [getattr(e, "nom", e) for e in getattr(salle, "equipements", [])]


def rechercher_salles_libres(jour, heure_debut, heure_fin, liste_salles,
                             liste_seances, reservations=None):
    """Salles sans séance ni réservation acceptée sur ce créneau."""
    salles_occupees = set()
    for seance in liste_seances:
        if (getattr(seance, "jour", None) == jour
                and getattr(seance, "salle", None) is not None
                and getattr(seance, "heure_debut", None)
                and getattr(seance, "heure_fin", None)):
            if se_chevauchent(heure_debut, heure_fin,
                              seance.heure_debut, seance.heure_fin):
                salles_occupees.add(_numero_salle(seance.salle))

    for r in (reservations or []):
        if (getattr(r, "statut", None) == "Acceptée"
                and getattr(r, "jour", None) == jour
                and se_chevauchent(heure_debut, heure_fin,
                                   r.heure_debut, r.heure_fin)):
            salles_occupees.add(_numero_salle(r.salle))

    return [salle for salle in liste_salles
            if _numero_salle(salle) not in salles_occupees]


def filtrer_salles_par_capacite(salles_libres, nombre_etudiants):
    return [salle for salle in salles_libres
            if getattr(salle, "capacite", 0) >= nombre_etudiants]


def filtrer_salles_par_equipements(salles_libres, equipements_requis):
    resultat = []
    for salle in salles_libres:
        noms = _equipements_salle(salle)
        if all(nom in noms for nom in (equipements_requis or [])):
            resultat.append(salle)
    return resultat


def proposer_salle_adaptee(jour, heure_debut, heure_fin, nombre_etudiants,
                           liste_salles, liste_seances, equipements_requis=None,
                           reservations=None):
    salles = rechercher_salles_libres(
        jour, heure_debut, heure_fin, liste_salles, liste_seances, reservations
    )
    salles = filtrer_salles_par_capacite(salles, nombre_etudiants)
    salles = filtrer_salles_par_equipements(salles, equipements_requis or [])
    # La salle avec la plus petite capacité suffisante est proposée en premier.
    return sorted(salles, key=lambda salle: salle.capacite)
