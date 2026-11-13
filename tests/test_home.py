"""Tests de la nouvelle page d'accueil src/pages/home.py."""

from typing import Any

import pandas as pd
from dash import dcc

import config
from src.pages.comparaison.layout import resumer
from src.pages.home import creer_chiffres_cles, creer_page
from src.utils.common_functions import filtrer_communes, taux_global


def texte(composant: Any) -> str:
    """Extrait le texte d'un composant Dash en remplaçant les espaces fines.

    Args:
        composant (Any): Composant Dash ou chaîne.

    Returns:
        str: Texte concaténé nettoyé.
    """
    if isinstance(composant, str):
        return composant.replace(" ", " ")
    if isinstance(composant, list):
        return "".join(texte(enfant) for enfant in composant)
    return texte(getattr(composant, "children", ""))


def liens_page(composant: Any) -> list[str]:
    """Trouve toutes les destinations des liens dcc.Link de la page.

    Args:
        composant (Any): Composant racine à explorer.

    Returns:
        list[str]: Liste des cibles href des liens trouvés.
    """
    cibles = []
    if isinstance(composant, dcc.Link):
        cibles.append(getattr(composant, "href", ""))
    enfants = getattr(composant, "children", None)
    if isinstance(enfants, list):
        for enfant in enfants:
            cibles.extend(liens_page(enfant))
    elif enfants is not None:
        cibles.extend(liens_page(enfants))
    return cibles


def test_chiffres_cles_exacts(communes: pd.DataFrame) -> None:
    """Les 3 chiffres clés calculés excluent l'Alsace-Moselle.

    Args:
        communes (pd.DataFrame): Données des communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    chiffres = creer_chiffres_cles(communes)
    contenu = texte(chiffres)
    # 71 370 morts, 3 communes et 24,3 pour 1 000 habitants
    assert "71 370" in contenu
    assert "3" in contenu
    assert "24,3" in contenu


def test_page_accueil_liens(communes: pd.DataFrame) -> None:
    """La page d'accueil comporte des liens vers Comparaison et À propos.

    Args:
        communes (pd.DataFrame): Données des communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    page = creer_page(communes)
    cibles = liens_page(page)
    assert "/comparaison" in cibles
    assert "/about" in cibles


def test_accueil_identique_resume_comparaison(
    communes: pd.DataFrame,
) -> None:
    """Les 3 chiffres de l'accueil sont identiques au résumé par défaut.

    Args:
        communes (pd.DataFrame): Données des communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    toutes = list(config.TRANCHES_POPULATION)
    france = filtrer_communes(communes, [], toutes, True)
    texte_accueil = texte(creer_chiffres_cles(communes))
    texte_resume = texte(resumer(france))

    nb_communes = str(len(france))
    morts = f"{int(france['morts'].sum()):,}".replace(",", " ")
    taux = f"{taux_global(france):.1f}".replace(".", ",")

    assert nb_communes in texte_accueil
    assert nb_communes in texte_resume
    assert morts in texte_accueil
    assert morts in texte_resume
    assert taux in texte_accueil
    assert taux in texte_resume
