"""En-tête du dashboard."""

from dash import html


def creer_header() -> html.Header:
    """Crée l'en-tête avec le titre et une phrase d'introduction.

    Returns:
        html.Header: Composant Dash représentant l'en-tête de page.
    """
    return html.Header(
        [
            html.H1("Le tribut de la Grande Guerre, commune par commune"),
            html.P(
                "Part des « Morts pour la France » de 1914 à 1919 dans la "
                "population de 1911 de chaque commune : quels territoires ont "
                "payé le plus lourd tribut, et le monde rural a-t-il été plus "
                "touché que les villes ?",
                className="intro",
            ),
        ],
        className="header",
    )
