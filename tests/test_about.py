"""Tests de la page « À propos » src/pages/about.py."""

from src.pages.about import creer_page_about


def test_creer_page_about() -> None:
    """La page a trois parties : la mesure, les sources et les limites.

    Returns:
        None: Aucune valeur renvoyée.
    """
    page = creer_page_about()
    titres = [section.children[0].children for section in page.children]
    assert titres == [
        "Ce que mesure le dashboard",
        "D'où viennent les données",
        "Ce qu'il faut garder en tête",
    ]
