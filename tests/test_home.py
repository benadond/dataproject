"""Tests de la page d'accueil src/pages/home.py."""

from collections.abc import Callable
from typing import Any

import pandas as pd
import pytest
from dash import Dash

import config
from src.components.filtres import VALEUR_EXCLURE
from src.pages.home import (
    creer_graphique,
    creer_page,
    enregistrer_callbacks,
    resumer,
)


def texte(composant: Any) -> str:
    """Le texte d'un composant Dash, sans les balises, espaces fines
    remplacées par des espaces ordinaires."""
    if isinstance(composant, str):
        return composant.replace("\u202f", " ")
    if isinstance(composant, list):
        return "".join(texte(enfant) for enfant in composant)
    return texte(composant.children)


def identifiants(composant: Any) -> list[str]:
    """Les identifiants de tous les composants, dans l'ordre de la page."""
    trouves = [composant.id] if getattr(composant, "id", None) else []
    enfants = getattr(composant, "children", None)
    if not isinstance(enfants, list):
        enfants = [enfants] if enfants is not None else []
    for enfant in enfants:
        if not isinstance(enfant, str):
            trouves += identifiants(enfant)
    return trouves


def test_resumer(communes: pd.DataFrame) -> None:
    """Le taux global est pondéré par la population."""
    phrase = texte(resumer(communes.iloc[[1, 3]]))
    # (1 350 + 20) morts pour (47 924 + 400) habitants
    assert phrase.startswith("Dans les 2 communes retenues, 1 370 Morts")
    assert "28,4 pour 1 000 habitants" in phrase


def test_resumer_vide(communes: pd.DataFrame) -> None:
    """Sans commune, le taux vaut zéro au lieu d'une division par zéro."""
    assert "0,0 pour 1 000" in texte(resumer(communes.iloc[0:0]))


def test_creer_page(communes: pd.DataFrame) -> None:
    """La page contient les filtres, le résumé et les quatre graphiques."""
    trouves = identifiants(creer_page(communes))
    assert [
        identifiant
        for identifiant in trouves
        if not identifiant.startswith("filtre-")
    ] == [
        "resume",
        "carte",
        "histogramme",
        "barres-tranches",
        "morts-par-annee",
    ]


def test_graphique_dans_un_cadre() -> None:
    """Dash 4 force la hauteur d'un graphique à 100 % de son parent et
    oublie sa classe : la hauteur vient donc d'un cadre autour de lui,
    sans quoi le graphique déborde sur les suivants."""
    cadre = creer_graphique("histogramme")
    assert cadre.to_plotly_json()["props"]["className"] == "graphique"
    assert cadre.children.id == "histogramme"
    assert cadre.children.style == {"height": "100%"}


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
    assert texte(resume).startswith("Dans les 3 communes retenues, 71 370")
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
    assert texte(resume).startswith("Dans les 1 communes retenues, 1 350")
    assert "center: [49.64, -1.62]" in carte
    assert "Paris" not in carte
    assert histogramme.layout.shapes[0].x0 == pytest.approx(24.3, abs=0.01)
    assert list(annees.data[0].y) == [0, 2, 0, 0, 0, 0]


def test_mettre_a_jour_tranche(mettre_a_jour: Callable[..., Any]) -> None:
    """Le filtre de taille s'applique à tout, sauf aux barres par taille."""
    resume, carte, _, barres, annees = mettre_a_jour(
        None, ["Moins de 500 hab."], EXCLURE
    )
    assert texte(resume).startswith("Dans les 1 communes retenues, 20 ")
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
    assert texte(resume).startswith("Dans les 0 communes retenues, 0 ")
    assert "Paris" not in carte
    assert sum(annees.data[0].y) == 0


def test_mettre_a_jour_avec_alsace(mettre_a_jour: Callable[..., Any]) -> None:
    """Sans exclusion, Strasbourg et son soldat de 1918 reviennent."""
    resume, carte, _, _, annees = mettre_a_jour(None, TOUTES, [])
    assert texte(resume).startswith("Dans les 4 communes retenues, 74 370")
    assert "Strasbourg" in carte
    assert list(annees.data[0].y) == [1, 2, 0, 0, 1, 0]
