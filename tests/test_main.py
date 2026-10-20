"""Tests de main.py et de src/utils/common_functions.py."""

from pathlib import Path

import pandas as pd
from dash import Dash

from main import creer_app
from src.utils.clean_data import enregistrer_tables
from src.utils.common_functions import lire_table


def test_creer_app(communes: pd.DataFrame, soldats: pd.DataFrame) -> None:
    """L'application Dash est créée avec une mise en page et un callback."""
    app = creer_app(communes, soldats)
    assert isinstance(app, Dash)
    assert app.layout is not None
    assert len(app.callback_map) == 1


def test_lire_table(tmp_path: Path) -> None:
    """Une table écrite dans la base est relue à l'identique."""
    url = f"sqlite:///{tmp_path / 'test.sqlite'}"
    table = pd.DataFrame({"code_insee": ["50129"], "taux": [28.2]})
    enregistrer_tables({"communes": table}, url)
    assert lire_table("communes", url).to_dict() == table.to_dict()
