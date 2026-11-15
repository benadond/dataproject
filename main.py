"""Point d'entrée : prépare les données puis lance le dashboard."""

import logging
import os
import shutil
import subprocess
import threading
import webbrowser
from typing import Any

import pandas as pd
from dash import Dash, dcc, html
from dash.dependencies import Input, Output

import config
from src.components.footer import creer_footer
from src.components.navbar import creer_navbar
from src.pages.about import creer_page_about
from src.pages.comparaison.layout import (
    creer_page as creer_page_comparaison,
)
from src.pages.comparaison.layout import (
    enregistrer_callbacks as enregistrer_callbacks_comparaison,
)
from src.pages.home import creer_page
from src.utils.clean_data import clean_data
from src.utils.common_functions import (
    afficher_etape,
    base_est_intacte,
    colonnes_table,
    lire_contours,
    lire_contours_departements,
    lire_table,
    tables_base,
)
from src.utils.get_data import get_data, telecharger_fichier

LOGGER = logging.getLogger(__name__)

ID_URL = "url"
ID_NAVBAR = "navbar"
ID_CONTENU = "contenu-page"


def _base_est_a_jour() -> bool:
    """Vérifie si la base SQLite locale est complète et à jour.

    Returns:
        bool: True si toutes les tables et colonnes requises sont présentes.
    """
    if not config.DB_PATH.exists():
        return False
    colonnes_cleaned = colonnes_table(config.TABLE_CLEANED)
    tables_existantes = tables_base()
    tables_raw_presentes = all(
        table in tables_existantes for table in config.TABLES_RAW
    )
    return (
        config.TABLE_COMMUNES in tables_existantes
        and "mois_deces" in colonnes_cleaned
        and tables_raw_presentes
        and base_est_intacte()
    )


def _telecharger_contours_si_manquants() -> None:
    """Télécharge les fichiers GeoJSON de contours s'ils sont absents.

    Returns:
        None: Aucune valeur renvoyée.
    """
    if not config.CONTOURS_FILE.exists():
        telecharger_fichier(config.CONTOURS_URL, config.CONTOURS_FILE)
    if not config.CONTOURS_DEPARTEMENTS_FILE.exists():
        telecharger_fichier(
            config.CONTOURS_DEPARTEMENTS_URL,
            config.CONTOURS_DEPARTEMENTS_FILE,
        )


def preparer_donnees() -> None:
    """Télécharge et nettoie les données si la base n'existe pas encore.

    Returns:
        None: Aucune valeur renvoyée.
    """
    try:
        if not _base_est_a_jour():
            if config.DB_PATH.exists():
                # Une base incomplète ou corrompue (« database disk image is
                # malformed ») ferait échouer l'écriture des nouvelles
                # tables : on la supprime, elle est entièrement
                # reconstruite à partir des fichiers de data/raw/
                afficher_etape(
                    "Base de données incomplète ou corrompue : suppression "
                    "puis reconstruction"
                )
                config.DB_PATH.unlink()
            afficher_etape(
                "Base de données absente : téléchargement des sources "
                "(plusieurs minutes la première fois)"
            )
            if not get_data():
                return
            clean_data()
        else:
            afficher_etape(
                "Base de données trouvée : téléchargement et nettoyage "
                "inutiles"
            )
        _telecharger_contours_si_manquants()
    except Exception as erreur:
        afficher_etape(f"Erreur lors de la préparation des données : {erreur}")
        afficher_etape(
            "Relancez le programme après avoir vérifié les données et la "
            "connexion"
        )
        LOGGER.error("Erreur lors de la préparation des données : %s", erreur)
        raise


def creer_page_introuvable() -> html.Main:
    """Crée la page affichée pour les adresses inconnues.

    Returns:
        html.Main: Contenu de la page introuvable avec lien d'accueil.
    """
    return html.Main(
        [
            html.Header(
                html.H1("Page introuvable"),
                className="header",
            ),
            html.Section(
                [
                    html.P(
                        "L'adresse demandée n'existe pas ou a été déplacée."
                    ),
                    dcc.Link("← Retour à l'accueil", href="/"),
                ],
                className="bloc contenu",
            ),
        ],
        className="page page-introuvable",
    )


def creer_app(
    communes: pd.DataFrame,
    soldats: pd.DataFrame,
    contours: dict[str, dict[str, Any]],
    contours_departements: dict[str, dict[str, Any]] | None = None,
) -> Dash:
    """Crée l'application Dash avec ses données et ses contours.

    Args:
        communes (pd.DataFrame): Données agrégées par commune.
        soldats (pd.DataFrame): Données individuelles des soldats.
        contours (dict[str, dict[str, Any]]): Contours géographiques des
            communes.
        contours_departements (dict[str, dict[str, Any]] | None): Contours
            des départements pour l'affichage rapide.

    Returns:
        Dash: Instance de l'application Dash configurée.
    """
    # Les composants des autres pages n'existent pas lors du premier
    # affichage : Dash ne doit pas lever d'exception de callback manquant
    app = Dash(
        __name__,
        title="Le tribut de la Grande Guerre",
        suppress_callback_exceptions=True,
    )
    app.layout = html.Div(
        [
            dcc.Location(id=ID_URL),
            html.Div(creer_navbar(), id=ID_NAVBAR),
            html.Div(id=ID_CONTENU),
            creer_footer(),
        ]
    )

    @app.callback(
        [
            Output(component_id=ID_NAVBAR, component_property="children"),
            Output(component_id=ID_CONTENU, component_property="children"),
        ],
        [
            Input(component_id=ID_URL, component_property="pathname"),
        ],
    )
    def afficher_page(
        adresse: str | None,
    ) -> list[html.Nav | html.Div | html.Main]:
        """Affiche la page demandée selon l'adresse de navigation.

        Args:
            adresse (str | None): Chemin de l'URL demandée.

        Returns:
            list[html.Nav | html.Div | html.Main]: Barre de navigation et
                contenu de la page.
        """
        # Le header principal est inclus dans la page d'accueil
        if adresse == "/":
            return [
                creer_navbar("/"),
                creer_page(communes),
            ]
        if adresse == "/comparaison":
            return [
                creer_navbar("/comparaison"),
                creer_page_comparaison(communes, contours_departements),
            ]
        if adresse == "/about":
            return [
                creer_navbar("/about"),
                html.Div(
                    [
                        html.Header(
                            html.H1("À propos"),
                            className="header",
                        ),
                        creer_page_about(),
                    ],
                    className="page",
                ),
            ]
        return [creer_navbar(""), creer_page_introuvable()]

    enregistrer_callbacks_comparaison(
        app, communes, soldats, contours, contours_departements
    )
    return app


def ouvrir_navigateur(url: str) -> None:
    """Ouvre l'URL dans le navigateur. Sous WSL, le module webbrowser
    échoue (gio) : on passe alors par explorer.exe, côté Windows.

    Args:
        url (str): Adresse locale du serveur.

    Returns:
        None: Aucune valeur renvoyée.
    """
    try:
        explorer = shutil.which("explorer.exe")
        if explorer:
            subprocess.run([explorer, url], check=False)
        else:
            webbrowser.open(url)
    except OSError as erreur:
        LOGGER.warning("Impossible d'ouvrir le navigateur : %s", erreur)


def main() -> None:
    """Prépare les données puis lance le serveur.

    Returns:
        None: Aucune valeur renvoyée.
    """
    afficher_etape('Lancement du dashboard "Le tribut de la Grande Guerre"')
    preparer_donnees()
    if not config.DB_PATH.exists():
        afficher_etape(
            "Arrêt du programme : base de données absente et connexion "
            "impossible"
        )
        return
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    afficher_etape("Chargement des données du dashboard")
    communes = lire_table(config.TABLE_COMMUNES)
    soldats = lire_table(config.TABLE_CLEANED)
    contours = lire_contours()
    contours_departements = (
        lire_contours_departements()
        if config.CONTOURS_DEPARTEMENTS_FILE.exists()
        else {}
    )
    app = creer_app(communes, soldats, contours, contours_departements)
    url = f"http://{config.HOST}:{config.PORT}/"
    afficher_etape(f"Dashboard prêt : {url}")
    # En mode debug, le rechargeur relance le script : on n'ouvre
    # le navigateur qu'une fois, depuis le processus parent
    if not os.environ.get("WERKZEUG_RUN_MAIN"):
        afficher_etape("Ouverture du navigateur")
        threading.Timer(1, ouvrir_navigateur, args=[url]).start()
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)


if __name__ == "__main__":
    main()
