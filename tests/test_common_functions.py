"""Tests du filtrage des communes de src/utils/common_functions.py."""

import pandas as pd

from src.utils.common_functions import filtrer_communes


def test_filtrer_sans_filtre(communes: pd.DataFrame) -> None:
    """Sans filtre, toutes les communes sont gardées."""
    assert len(filtrer_communes(communes, [], [], False)) == 4


def test_filtrer_departements(communes: pd.DataFrame) -> None:
    """Seuls les départements choisis sont gardés."""
    resultat = filtrer_communes(communes, ["50", "1"], [], False)
    assert resultat["nom"].tolist() == ["Cherbourg", "L'Abergement"]


def test_filtrer_tranches(communes: pd.DataFrame) -> None:
    """Les tranches choisies s'additionnent."""
    resultat = filtrer_communes(
        communes, [], ["Moins de 500 hab.", "Plus de 10 000 hab."], False
    )
    assert resultat["nom"].tolist() == [
        "Paris",
        "Cherbourg",
        "Strasbourg",
        "L'Abergement",
    ]
    resultat = filtrer_communes(communes, [], ["Moins de 500 hab."], False)
    assert resultat["nom"].tolist() == ["L'Abergement"]


def test_filtrer_borne_de_tranche() -> None:
    """Une commune de 500 habitants est dans la tranche du dessus."""
    commune = pd.DataFrame({"pop_1911": [500], "annexee_1914": [False]})
    assert filtrer_communes(commune, [], ["Moins de 500 hab."], False).empty
    assert len(filtrer_communes(commune, [], ["500 à 2 000 hab."], False)) == 1


def test_filtrer_annexees(communes: pd.DataFrame) -> None:
    """L'Alsace-Moselle est retirée quand on le demande."""
    resultat = filtrer_communes(communes, [], [], True)
    assert "Strasbourg" not in resultat["nom"].tolist()
    assert len(resultat) == 3
