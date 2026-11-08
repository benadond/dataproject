"""Barre de navigation entre les pages du dashboard."""

from dash import dcc, html

# Adresse et libellé de chaque page, dans l'ordre de la barre
PAGES: dict[str, str] = {
    "/": "Accueil",
    "/comparaison": "Comparaison",
    "/about": "À propos",
}


def creer_navbar(page_active: str = "/") -> html.Nav:
    """Crée la barre de navigation avec mise en valeur du lien actif.

    Args:
        page_active (str): Adresse de la page affichée.

    Returns:
        html.Nav: Composant de navigation contenant les liens.
    """
    liens = [
        dcc.Link(
            libelle,
            href=adresse,
            className="lien-actif" if adresse == page_active else "",
        )
        for adresse, libelle in PAGES.items()
    ]
    return html.Nav(
        [html.Span("1914-1918", className="marque"), html.Div(liens)],
        className="navbar",
    )
