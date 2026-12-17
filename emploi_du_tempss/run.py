"""Lance le site :  python3 run.py   puis ouvrir  http://127.0.0.1:8000

Premier lancement : des données d'exemple sont créées si la base est vide.
Pour repartir de zéro, supprimez le fichier emploi.db."""

from database.connexion import CHEMIN_PAR_DEFAUT
from web import create_app
from web.demo import preparer_base

if __name__ == "__main__":
    aide = preparer_base(CHEMIN_PAR_DEFAUT)
    application = create_app(CHEMIN_PAR_DEFAUT, aide)
    print("\n  Site disponible sur  http://127.0.0.1:8000   (Ctrl+C pour arrêter)\n")
    # Port 8000 : le port 5000 est déjà pris par AirPlay sur les Mac récents.
    application.run(host="127.0.0.1", port=8000, debug=True)
