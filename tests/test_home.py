"""Tests de la page d'accueil src/pages/home.py."""

import pandas as pd

from src.pages.home import creer_page, resumer


def test_resumer(communes: pd.DataFrame) -> None:
    """Le taux global est pondéré par la population."""
    texte = resumer(communes.iloc[[1, 3]])
    # (1 350 + 20) morts pour (47 924 + 400) habitants
    assert texte.startswith("2 communes · 1 370 morts")
    assert "28.4 morts pour 1 000 habitants" in texte


def test_resumer_vide(communes: pd.DataFrame) -> None:
    """Sans commune, le taux vaut zéro au lieu d'une division par zéro."""
    assert "0.0 morts" in resumer(communes.iloc[0:0])


def test_creer_page(communes: pd.DataFrame) -> None:
    """La page contient les filtres, le résumé et les quatre graphiques."""
    page = creer_page(communes)
    identifiants = [getattr(enfant, "id", None) for enfant in page.children]
    assert identifiants[1:] == [
        "resume",
        "carte",
        "histogramme",
        "barres-tranches",
        "morts-par-annee",
    ]
