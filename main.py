"""Point d'entrée : prépare les données puis lance le dashboard."""

import logging
import os
import shutil
import subprocess
import threading
import webbrowser

import pandas as pd
from dash import Dash, Input, Output, dcc, html

import config
from src.components.footer import creer_footer
from src.components.header import creer_header
from src.components.navbar import creer_navbar
from src.pages.about import creer_page_about
from src.pages.home import creer_page, enregistrer_callbacks
from src.utils.clean_data import clean_data
from src.utils.common_functions import (
    colonnes_table,
    lire_contours,
    lire_table,
)
from src.utils.get_data import get_data, telecharger_fichier

ID_URL = "url"
ID_NAVBAR = "navbar"
ID_CONTENU = "contenu-page"


def preparer_donnees() -> None:
    """Télécharge et nettoie les données si la base n'existe pas encore."""
    # Une base d'avant la carte animée n'a pas le mois de décès : on la
    # reconstruit
    base_a_jour = "mois_deces" in colonnes_table(config.TABLE_CLEANED)
    if not config.DB_PATH.exists() or not base_a_jour:
        get_data()
        clean_data()
    # Les contours sont arrivés après la base : on les télécharge aussi
    # quand la base existe déjà
    telecharger_fichier(config.CONTOURS_URL, config.CONTOURS_FILE)


def creer_app(
    communes: pd.DataFrame,
    soldats: pd.DataFrame,
    contours: dict[str, dict],
) -> Dash:
    """Crée l'application Dash à partir des communes, des soldats et des
    contours des communes."""
    # Les composants de la page d'accueil n'existent pas quand on affiche
    # « À propos » : Dash ne doit pas s'en plaindre
    app = Dash(
        __name__,
        title="Le tribut de la Grande Guerre",
        suppress_callback_exceptions=True,
    )
    app.layout = html.Div(
        [
            dcc.Location(id=ID_URL),
            html.Div(creer_navbar(), id=ID_NAVBAR),
            creer_header(),
            html.Div(id=ID_CONTENU),
            creer_footer(),
        ]
    )

    @app.callback(
        Output(ID_NAVBAR, "children"),
        Output(ID_CONTENU, "children"),
        Input(ID_URL, "pathname"),
    )
    def afficher_page(
        adresse: str | None,
    ) -> tuple[html.Nav, html.Div | html.Main]:
        if adresse == "/about":
            return creer_navbar(adresse), creer_page_about()
        # Toute autre adresse mène à la page d'accueil
        return creer_navbar("/"), creer_page(communes)

    enregistrer_callbacks(app, communes, soldats, contours)
    return app


def ouvrir_navigateur(url: str) -> None:
    """Ouvre l'URL dans le navigateur. Sous WSL, le module webbrowser
    échoue (gio) : on passe alors par explorer.exe, côté Windows."""
    explorer = shutil.which("explorer.exe")
    if explorer:
        subprocess.run([explorer, url], check=False)
    else:
        webbrowser.open(url)


def main() -> None:
    """Prépare les données puis lance le serveur."""
    preparer_donnees()
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    communes = lire_table(config.TABLE_COMMUNES)
    soldats = lire_table(config.TABLE_CLEANED)
    contours = lire_contours()
    url = f"http://{config.HOST}:{config.PORT}"
    print(f"Dashboard disponible sur {url} (Ctrl+C pour arrêter)")
    # En mode debug, le rechargeur relance le script : on n'ouvre
    # le navigateur qu'une fois, depuis le processus parent
    if not os.environ.get("WERKZEUG_RUN_MAIN"):
        threading.Timer(1, ouvrir_navigateur, args=[url]).start()
    creer_app(communes, soldats, contours).run(
        host=config.HOST, port=config.PORT, debug=config.DEBUG
    )


if __name__ == "__main__":
    main()
