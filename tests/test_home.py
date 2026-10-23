"""Tests de la page d'accueil src/pages/home.py."""

from collections.abc import Callable
from typing import Any

import pandas as pd
import pytest
from dash import Dash

import config
from src.components.filtres import VALEUR_EXCLURE
from src.pages.home import creer_page, enregistrer_callbacks, resumer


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


TOUTES = list(config.TRANCHES_POPULATION)
EXCLURE = [VALEUR_EXCLURE]


@pytest.fixture(name="mettre_a_jour")
def fixture_mettre_a_jour(
    communes: pd.DataFrame,
    soldats: pd.DataFrame,
    contours: dict[str, dict],
) -> Callable[..., tuple[Any, ...]]:
    """Le callback de la page, appelé sans lancer le serveur."""
    app = Dash(__name__)
    enregistrer_callbacks(app, communes, soldats, contours)
    callback = next(iter(app.callback_map.values()))["callback"]
    # Dash enveloppe la fonction : __wrapped__ est celle qu'on a écrite
    return callback.__wrapped__


def test_mettre_a_jour_par_defaut(mettre_a_jour: Callable[..., Any]) -> None:
    """Au départ : toute la France sauf l'Alsace-Moselle, carte centrée."""
    resume, carte, histogramme, barres, annees = mettre_a_jour(
        None, TOUTES, EXCLURE
    )
    assert resume.startswith("3 communes · 71 370 morts")
    assert "Paris" in carte
    assert "Strasbourg" not in carte
    assert "center: [46.6, 2.4]" in carte
    # 71 370 morts pour 2 936 434 habitants
    assert histogramme.layout.shapes[0].x0 == pytest.approx(24.3, abs=0.01)
    assert len(barres.data[0].x) == 4
    # Paris en 1914, Cherbourg deux fois en 1915 ; L'Abergement sans année
    assert list(annees.data[0].y) == [1, 2, 0, 0, 0, 0]


def test_mettre_a_jour_departement(mettre_a_jour: Callable[..., Any]) -> None:
    """Un département : tout se restreint à lui et la carte se recentre,
    mais la ligne de l'histogramme reste le taux de toute la France."""
    resume, carte, histogramme, _, annees = mettre_a_jour(
        ["50"], TOUTES, EXCLURE
    )
    assert resume.startswith("1 communes · 1 350 morts")
    assert "center: [49.64, -1.62]" in carte
    assert "Paris" not in carte
    assert histogramme.layout.shapes[0].x0 == pytest.approx(24.3, abs=0.01)
    assert list(annees.data[0].y) == [0, 2, 0, 0, 0, 0]


def test_mettre_a_jour_tranche(mettre_a_jour: Callable[..., Any]) -> None:
    """Le filtre de taille s'applique à tout, sauf aux barres par taille."""
    resume, carte, _, barres, annees = mettre_a_jour(
        None, ["Moins de 500 hab."], EXCLURE
    )
    assert resume.startswith("1 communes · 20 morts")
    assert "Abergement" in carte
    assert "Paris" not in carte
    assert (barres.data[0].y > 0).sum() == 2
    # Le seul soldat de L'Abergement n'a pas d'année de décès
    assert list(annees.data[0].y) == [0, 0, 0, 0, 0, 0]


def test_mettre_a_jour_aucune_tranche(
    mettre_a_jour: Callable[..., Any],
) -> None:
    """Aucune taille cochée : aucune commune, et rien ne plante."""
    resume, carte, _, _, annees = mettre_a_jour(None, [], EXCLURE)
    assert resume.startswith("0 communes · 0 morts")
    assert "Paris" not in carte
    assert sum(annees.data[0].y) == 0


def test_mettre_a_jour_avec_alsace(mettre_a_jour: Callable[..., Any]) -> None:
    """Sans exclusion, Strasbourg et son soldat de 1918 reviennent."""
    resume, carte, _, _, annees = mettre_a_jour(None, TOUTES, [])
    assert resume.startswith("4 communes · 74 370 morts")
    assert "Strasbourg" in carte
    assert list(annees.data[0].y) == [1, 2, 0, 0, 1, 0]
