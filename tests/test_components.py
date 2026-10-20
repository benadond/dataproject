"""Tests des composants de src/components/."""

import pandas as pd
import pytest
from dash import dcc

from src.components.barres_tranches import creer_barres_tranches
from src.components.carte import (
    CENTRE_FRANCE,
    ZOOM_DEPARTEMENT,
    ZOOM_FRANCE,
    creer_carte,
)
from src.components.filtres import creer_filtres, libelle_departement
from src.components.histogramme import creer_histogramme
from src.components.morts_par_annee import creer_morts_par_annee


def test_carte(communes: pd.DataFrame) -> None:
    """La carte a un point par commune et un titre, et vise la France."""
    figure = creer_carte(communes)
    assert len(figure.data[0].lat) == 4
    assert figure.layout.title.text
    assert figure.layout.map.center.lon == CENTRE_FRANCE["lon"]
    assert figure.layout.map.zoom == ZOOM_FRANCE


def test_carte_survol(communes: pd.DataFrame) -> None:
    """Le survol affiche « Département : 75 » et non « departement=75 »."""
    survol = creer_carte(communes).data[0].hovertemplate
    assert "Département : " in survol
    assert "Population en 1911 : " in survol
    assert "=" not in survol


def test_carte_recentree(communes: pd.DataFrame) -> None:
    """Recentrée, la carte vise le milieu des communes affichées."""
    figure = creer_carte(communes.iloc[[1, 3]], recentrer=True)
    # Milieu de Cherbourg (49.64, -1.62) et de L'Abergement (46.15, 4.93)
    assert figure.layout.map.center.lat == pytest.approx(47.895)
    assert figure.layout.map.center.lon == pytest.approx(1.655)
    assert figure.layout.map.zoom == ZOOM_DEPARTEMENT


def test_histogramme(communes: pd.DataFrame) -> None:
    """L'histogramme a un titre et des axes nommés."""
    figure = creer_histogramme(communes)
    assert figure.layout.title.text
    assert figure.layout.xaxis.title.text == "Morts pour 1 000 habitants"
    assert figure.layout.yaxis.title.text == "Nombre de communes"
    # Sans taux national, aucune ligne n'est tracée
    assert not figure.layout.shapes


def test_histogramme_taux_national(communes: pd.DataFrame) -> None:
    """Le taux national est marqué par une ligne verticale."""
    figure = creer_histogramme(communes, 30.3)
    assert figure.layout.shapes[0].x0 == 30.3


def test_morts_par_annee(soldats: pd.DataFrame) -> None:
    """Une barre par année de la guerre."""
    figure = creer_morts_par_annee(soldats)
    assert list(figure.data[0].x) == [1914, 1915, 1916, 1917, 1918, 1919]
    assert figure.layout.title.text


def test_graphiques_vides(
    communes: pd.DataFrame, soldats: pd.DataFrame
) -> None:
    """Un filtre qui ne garde aucune commune ne fait pas planter."""
    aucune = communes.iloc[0:0]
    assert len(creer_carte(aucune).data[0].lat) == 0
    # Sans commune, la carte recentrée reste sur toute la France
    assert creer_carte(aucune, recentrer=True).layout.map.zoom == ZOOM_FRANCE
    assert len(creer_histogramme(aucune).data[0].x) == 0
    assert list(creer_barres_tranches(aucune).data[0].y) == [0, 0, 0, 0]
    annees = creer_morts_par_annee(soldats.iloc[0:0])
    assert list(annees.data[0].y) == [0, 0, 0, 0, 0, 0]


def test_barres_tranches(communes: pd.DataFrame) -> None:
    """Une barre par taille de commune, de la plus petite à la plus grande."""
    figure = creer_barres_tranches(communes)
    assert list(figure.data[0].x) == [
        "Moins de 500 hab.",
        "500 à 2 000 hab.",
        "2 000 à 10 000 hab.",
        "Plus de 10 000 hab.",
    ]
    assert figure.layout.title.text
    assert figure.layout.yaxis.title.text == "Morts pour 1 000 habitants"


def test_libelle_departement() -> None:
    """Le zéro est remis devant les codes à un chiffre seulement."""
    assert libelle_departement("1") == "01"
    assert libelle_departement("75") == "75"
    assert libelle_departement("2A") == "2A"


def test_filtres_tries() -> None:
    """Les départements sont triés comme on les lit : 01, 02, 10."""
    filtres = creer_filtres(["10", "2", "1"])
    menu = next(
        enfant
        for enfant in filtres.children
        if isinstance(enfant, dcc.Dropdown)
    )
    options = menu.to_plotly_json()["props"]["options"]
    assert [option["label"] for option in options] == ["01", "02", "10"]
