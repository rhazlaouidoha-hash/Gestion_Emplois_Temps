"""Export de l'emploi du temps : CSV, Excel (openpyxl) et PDF (reportlab)."""

import csv

ENTETES = ["Jour", "Début", "Fin", "Matière", "Enseignant", "Salle", "Groupe", "Filière"]
ORDRE_JOURS = {"Lundi": 1, "Mardi": 2, "Mercredi": 3, "Jeudi": 4, "Vendredi": 5, "Samedi": 6}


def _lignes(seances):
    triees = sorted((s for s in seances if s.jour),
                    key=lambda s: (ORDRE_JOURS.get(s.jour, 9), s.heure_debut or ""))
    return [[s.jour, s.heure_debut, s.heure_fin, s.matiere, s.enseignant,
             s.salle, s.groupe, s.filiere] for s in triees]


def exporter_csv(seances, chemin):
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(ENTETES)
        w.writerows(_lignes(seances))
    return chemin


def exporter_excel(seances, chemin):
    try:
        from openpyxl import Workbook
    except ImportError:
        raise ImportError("Installez openpyxl : pip3 install openpyxl")
    wb = Workbook()
    ws = wb.active
    ws.title = "Emploi du temps"
    ws.append(ENTETES)
    for ligne in _lignes(seances):
        ws.append(ligne)
    wb.save(chemin)
    return chemin


def exporter_pdf(seances, chemin, titre="Emploi du temps"):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
    except ImportError:
        raise ImportError("Installez reportlab : pip3 install reportlab")
    doc = SimpleDocTemplate(chemin, pagesize=landscape(A4))
    table = Table([ENTETES] + _lignes(seances), repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    doc.build([Paragraph(titre, getSampleStyleSheet()["Title"]), table])
    return chemin
