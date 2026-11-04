"""Tests de main.py et de src/utils/common_functions.py."""

import gzip
import json
from pathlib import Path

import pandas as pd
from dash import Dash

from main import creer_app
from src.utils.clean_data import enregistrer_tables
from src.utils.common_functions import (
    colonnes_table,
    lire_contours,
    lire_table,
)


def test_creer_app(
    communes: pd.DataFrame,
    soldats: pd.DataFrame,
    contours: dict[str, dict],
) -> None:
    """L'application Dash est créée avec une mise en page et deux
    callbacks : celui des pages et celui des filtres."""
    app = creer_app(communes, soldats, contours)
    assert isinstance(app, Dash)
    assert app.layout is not None
    assert len(app.callback_map) == 2


def test_lire_table(tmp_path: Path) -> None:
    """Une table écrite dans la base est relue à l'identique."""
    url = f"sqlite:///{tmp_path / 'test.sqlite'}"
    table = pd.DataFrame({"code_insee": ["50129"], "taux": [28.2]})
    enregistrer_tables({"communes": table}, url)
    assert lire_table("communes", url).to_dict() == table.to_dict()


def test_lire_contours(tmp_path: Path) -> None:
    """Les contours compressés sont rangés par code INSEE."""
    geometrie = {"type": "Point", "coordinates": [-1.62, 49.64]}
    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": geometrie,
                "properties": {"code": "50129", "nom": "Cherbourg"},
            }
        ],
    }
    chemin = tmp_path / "communes.geojson.gz"
    with gzip.open(chemin, "wt", encoding="utf8") as fichier:
        json.dump(geojson, fichier)
    assert lire_contours(chemin) == {"50129": geometrie}


def test_colonnes_table(tmp_path: Path) -> None:
    """Les colonnes d'une table, aucune si elle n'existe pas."""
    url = f"sqlite:///{tmp_path / 'test.sqlite'}"
    table = pd.DataFrame({"code_insee": ["50129"], "mois_deces": [3.0]})
    enregistrer_tables({"cleaned": table}, url)
    assert colonnes_table("cleaned", url) == ["code_insee", "mois_deces"]
    assert colonnes_table("absente", url) == []
