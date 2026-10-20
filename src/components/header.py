"""En-tête du dashboard."""

from dash import html


def creer_header() -> html.Div:
    """Crée l'en-tête avec le titre et une phrase d'introduction."""
    return html.Div(
        [
            html.H1("Le tribut de la Grande Guerre, commune par commune"),
            html.P(
                "Part des « Morts pour la France » de 1914-1919 dans la "
                "population de 1911 de chaque commune : quels territoires "
                "ont payé le plus lourd tribut ?"
            ),
        ],
        className="header",
    )
