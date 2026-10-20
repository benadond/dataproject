"""Point d'entrée : prépare les données puis lance le dashboard."""

import logging

import pandas as pd
from dash import Dash, html

import config
from src.components.footer import creer_footer
from src.components.header import creer_header
from src.pages.home import creer_page, enregistrer_callbacks
from src.utils.clean_data import clean_data
from src.utils.common_functions import lire_table
from src.utils.get_data import get_data


def preparer_donnees() -> None:
    """Télécharge et nettoie les données si la base n'existe pas encore."""
    if not config.DB_PATH.exists():
        get_data()
        clean_data()


def creer_app(communes: pd.DataFrame, soldats: pd.DataFrame) -> Dash:
    """Crée l'application Dash à partir des communes et des soldats."""
    app = Dash(__name__)
    app.layout = html.Div(
        [creer_header(), creer_page(communes), creer_footer()]
    )
    enregistrer_callbacks(app, communes, soldats)
    return app


def main() -> None:
    """Prépare les données puis lance le serveur."""
    preparer_donnees()
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    communes = lire_table(config.TABLE_COMMUNES)
    soldats = lire_table(config.TABLE_CLEANED)
    creer_app(communes, soldats).run(host=config.HOST, port=config.PORT, debug=config.DEBUG)


if __name__ == "__main__":
    main()
