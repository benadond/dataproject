"""Tests de main.py et de src/utils/common_functions.py."""

import gzip
import json
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
import requests
from dash import Dash

import config
import main
from main import creer_app, preparer_donnees
from src.utils.clean_data import enregistrer_tables
from src.utils.common_functions import (
    base_est_intacte,
    colonnes_table,
    lire_contours,
    lire_table,
    tables_base,
)


def test_creer_app(
    communes: pd.DataFrame,
    soldats: pd.DataFrame,
    contours: dict[str, dict[str, Any]],
) -> None:
    """L'application Dash est créée avec une mise en page et trois callbacks.

    Args:
        communes (pd.DataFrame): Communes de test.
        soldats (pd.DataFrame): Soldats de test.
        contours (dict[str, dict[str, Any]]): Contours de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    app = creer_app(communes, soldats, contours)
    assert isinstance(app, Dash)
    assert app.layout is not None
    assert len(app.callback_map) == 3


def test_lire_table(tmp_path: Path) -> None:
    """Une table écrite dans la base est relue à l'identique.

    Args:
        tmp_path (Path): Répertoire temporaire de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    url = f"sqlite:///{tmp_path / 'test.sqlite'}"
    table = pd.DataFrame({"code_insee": ["50129"], "taux": [28.2]})
    enregistrer_tables({"communes": table}, url)
    relue = lire_table("communes", url)
    assert len(relue) == len(table)
    assert relue["code_insee"].values[0] == table["code_insee"].values[0]
    assert relue["taux"].values[0] == table["taux"].values[0]


def test_lire_contours(tmp_path: Path) -> None:
    """Les contours compressés sont rangés par code INSEE.

    Args:
        tmp_path (Path): Répertoire temporaire de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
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
    """Les colonnes d'une table, aucune si elle n'existe pas.

    Args:
        tmp_path (Path): Répertoire temporaire de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    url = f"sqlite:///{tmp_path / 'test.sqlite'}"
    table = pd.DataFrame({"code_insee": ["50129"], "mois_deces": [3.0]})
    enregistrer_tables({"cleaned": table}, url)
    assert colonnes_table("cleaned", url) == ["code_insee", "mois_deces"]
    assert not colonnes_table("absente", url)


def test_tables_base(tmp_path: Path) -> None:
    """Liste les tables existantes dans la base SQLite.

    Args:
        tmp_path (Path): Répertoire temporaire de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    url = f"sqlite:///{tmp_path / 'test.sqlite'}"
    table1 = pd.DataFrame({"a": [1]})
    table2 = pd.DataFrame({"b": [2]})
    enregistrer_tables({"t1": table1, "t2": table2}, url)
    assert sorted(tables_base(url)) == ["t1", "t2"]


def test_base_est_intacte(tmp_path: Path) -> None:
    """Détecte une base SQLite tronquée (« disk image is malformed »).

    Args:
        tmp_path (Path): Répertoire temporaire de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    chemin = tmp_path / "test.sqlite"
    url = f"sqlite:///{chemin}"
    grande = pd.DataFrame({"a": range(20_000), "b": ["x" * 50] * 20_000})
    enregistrer_tables({"t1": grande, "t2": grande}, url)
    assert base_est_intacte(url)
    tronquee = tmp_path / "tronquee.sqlite"
    tronquee.write_bytes(chemin.read_bytes()[: chemin.stat().st_size // 2])
    assert not base_est_intacte(f"sqlite:///{tronquee}")


def test_base_corrompue_supprimee(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Une base incomplète ou corrompue est supprimée avant reconstruction.

    Args:
        tmp_path (Path): Répertoire temporaire de test.
        monkeypatch (pytest.MonkeyPatch): Outil de substitution pytest.

    Returns:
        None: Aucune valeur renvoyée.
    """
    base = tmp_path / "db.sqlite"
    base.write_bytes(b"pas une base sqlite")
    monkeypatch.setattr(config, "DB_PATH", base)
    monkeypatch.setattr(main, "_base_est_a_jour", lambda: False)
    # Sans connexion, le téléchargement échoue : la reconstruction s'arrête
    monkeypatch.setattr(main, "get_data", lambda: False)
    preparer_donnees()
    assert not base.exists()


@pytest.mark.parametrize(
    "cas",
    [
        ("/", "/", "Comment on a mesuré"),
        ("/comparaison", "/comparaison", "Le tribut de chaque département"),
        ("/about", "/about", "Ce que mesure le dashboard"),
        ("/adresse-inconnue", "", "Page introuvable"),
    ],
)
def test_routage(
    communes: pd.DataFrame,
    soldats: pd.DataFrame,
    contours: dict[str, dict[str, Any]],
    cas: tuple[str, str, str],
) -> None:
    """Le routage affiche la bonne page ou l'erreur 404 selon l'URL.

    Args:
        communes (pd.DataFrame): Communes de test.
        soldats (pd.DataFrame): Soldats de test.
        contours (dict[str, dict[str, Any]]): Contours de test.
        cas (tuple[str, str, str]): Triplet (url, lien_attendu, texte_attendu).

    Returns:
        None: Aucune valeur renvoyée.
    """
    adresse, lien_attendu, texte_attendu = cas
    app = creer_app(communes, soldats, contours)
    callback_routage = next(
        cb["callback"].__wrapped__
        for cle, cb in app.callback_map.items()
        if "navbar" in cle
    )
    navbar, page = callback_routage(adresse)
    liens_actifs = [
        lien.href
        for lien in navbar.children[1].children
        if "lien-actif" in lien.className
    ]
    if lien_attendu:
        assert liens_actifs == [lien_attendu]
    else:
        assert not liens_actifs

    def texte_composant(composant: object) -> str:
        """Extrait récursivement le texte d'un composant Dash.

        Args:
            composant (object): Composant Dash ou sous-arbre.

        Returns:
            str: Texte cumulé.
        """
        if isinstance(composant, str):
            return composant
        if isinstance(composant, list):
            return "".join(texte_composant(c) for c in composant)
        return texte_composant(getattr(composant, "children", ""))

    assert texte_attendu in texte_composant(page)


def test_demarrage_hors_ligne(monkeypatch: pytest.MonkeyPatch) -> None:
    """Le démarrage hors ligne fonctionne sans aucun appel réseau.

    Args:
        monkeypatch (pytest.MonkeyPatch): Outil de substitution pytest.

    Returns:
        None: Aucune valeur renvoyée.
    """

    def interdire_reseau(*_args: object, **_kwargs: object) -> None:
        """Interdit formellement les requêtes sortantes.

        Returns:
            None: Déclenche toujours une exception RuntimeError.
        """
        raise RuntimeError("Aucun appel réseau autorisé en mode hors ligne")

    monkeypatch.setattr(requests, "get", interdire_reseau)
    # Quand la base est présente, aucun appel réseau n'est effectué
    preparer_donnees()
