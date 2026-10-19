"""Tests des composants de src/components/."""

import pandas as pd
from dash import dcc

from src.components.barres_tranches import creer_barres_tranches
from src.components.carte import creer_carte
from src.components.filtres import creer_filtres, libelle_departement
from src.components.histogramme import creer_histogramme


def test_carte(communes: pd.DataFrame) -> None:
    """La carte a un point par commune et un titre."""
    figure = creer_carte(communes)
    assert len(figure.data[0].lat) == 4
    assert figure.layout.title.text


def test_histogramme(communes: pd.DataFrame) -> None:
    """L'histogramme a un titre et des axes nommés."""
    figure = creer_histogramme(communes)
    assert figure.layout.title.text
    assert figure.layout.xaxis.title.text == "Morts pour 1 000 habitants"
    assert figure.layout.yaxis.title.text == "Nombre de communes"


def test_graphiques_vides(communes: pd.DataFrame) -> None:
    """Un filtre qui ne garde aucune commune ne fait pas planter."""
    creer_carte(communes.iloc[0:0])
    creer_histogramme(communes.iloc[0:0])
    creer_barres_tranches(communes.iloc[0:0])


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
