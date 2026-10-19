"""Point d'entrée : prépare les données puis lance le dashboard."""

import logging

from dash import Dash, html

import config
from src.utils.clean_data import clean_data
from src.utils.get_data import get_data


def preparer_donnees() -> None:
    """Télécharge et nettoie les données si la base n'existe pas encore."""
    if not config.DB_PATH.exists():
        get_data()
        clean_data()


def creer_app() -> Dash:
    """Crée l'application Dash."""
    app = Dash(__name__)
    app.layout = html.Div([html.H1("Le tribut de la Grande Guerre")])
    return app


def main() -> None:
    """Prépare les données puis lance le serveur."""
    preparer_donnees()
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    creer_app().run(host=config.HOST, port=config.PORT, debug=config.DEBUG)


if __name__ == "__main__":
    main()