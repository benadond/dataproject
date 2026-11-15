"""Tests de la barre de navigation src/components/navbar.py."""

from src.components.navbar import PAGES, creer_navbar


def test_navbar_trois_liens() -> None:
    """La barre comporte exactement 3 liens dans l'ordre.

    Returns:
        None: Aucune valeur renvoyée.
    """
    navbar = creer_navbar("/")
    liens = navbar.children[1].children
    assert [lien.href for lien in liens] == list(PAGES)
    assert [lien.children for lien in liens] == [
        "Accueil",
        "Comparaison",
        "À propos",
    ]


def test_navbar_lien_actif() -> None:
    """Seul le lien correspondant à la page affichée porte la classe active.

    Returns:
        None: Aucune valeur renvoyée.
    """
    for adresse in PAGES:
        liens = creer_navbar(adresse).children[1].children
        classes = [lien.className for lien in liens]
        attendues = ["lien-actif" if a == adresse else "" for a in PAGES]
        assert classes == attendues
