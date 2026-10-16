"""Tests de src/utils/clean_data.py."""

from pathlib import Path

import pandas as pd

from src.utils.clean_data import (
    ajouter_cles,
    code_departement,
    completer_communes,
    filtrer_soldats,
    lire_dossier_mpf,
    normaliser_noms,
)


def test_lecture_sans_transformation(tmp_path: Path) -> None:
    """Les CSV sont lus en texte et mis bout à bout."""
    (tmp_path / "a.csv").write_text(
        "nom;naissance;lieu\nDUPONT;1881-00-00;Gobé\n", encoding="utf8"
    )
    (tmp_path / "b.csv").write_text(
        "nom;naissance;lieu\nMARTIN;1890-05-12;Paris\n", encoding="utf8"
    )
    donnees = lire_dossier_mpf(tmp_path, ["naissance", "lieu"])
    assert list(donnees.columns) == ["naissance", "lieu"]
    assert len(donnees) == 2
    assert donnees.loc[0, "naissance"] == "1881-00-00"


def test_filtrage_soldats() -> None:
    """Seuls les Morts pour la France nés en métropole sont gardés."""
    soldats = pd.DataFrame(
        {
            "id_mention_intitule": [
                "Mort pour la France",
                "Non mort pour la France",
                "Mort pour la France",
                "Mort pour la France",
                "Mort pour la France",
            ],
            "id_naissance_pays_intitule": [
                "France",
                "France",
                "Algérie",
                "France",
                "France",
            ],
            "id_naissance_departement_intitule": [
                "33 - Gironde",
                "33 - Gironde",
                None,
                "971 - Guadeloupe",
                "67 - Bas-Rhin",
            ],
        },
        dtype=pd.StringDtype(),
    )
    resultat = filtrer_soldats(soldats)
    assert resultat["id_naissance_departement_intitule"].tolist() == [
        "33 - Gironde",
        "67 - Bas-Rhin",
    ]


def test_completer_communes() -> None:
    """Les communes vides sont remplies par la saisie majoritaire."""
    soldats = pd.DataFrame(
        {
            "lien_ark_fiche": ["f1", "f2", "f3"],
            "id_naissance_lieu_intitule": ["Bordeaux", None, None],
        },
        dtype=pd.StringDtype(),
    )
    annotations = pd.DataFrame(
        {
            "lien_ark_fiche": ["f1", "f2", "f2", "f2"],
            "id_naissance_lieu_intitule": [
                "Talence",
                "Brest",
                "Brest",
                "Brestt",
            ],
        },
        dtype=pd.StringDtype(),
    )
    resultat = completer_communes(soldats, annotations)
    communes = resultat["id_naissance_lieu_intitule"]
    assert communes[0] == "Bordeaux"
    assert communes[1] == "Brest"
    assert pd.isna(communes[2])


def test_normaliser_noms() -> None:
    """Les noms sont mis sous une forme comparable."""
    noms = pd.Series(
        [
            "Havre (Le)",
            "Pau (64)",
            "Lampaul (sans précisions)",
            "Paris 18e arrondissement",
            "Lyon 1er arrondissement",
            "St Augustin",
            "Saint-Étienne",
        ],
        dtype=pd.StringDtype(),
    )
    assert normaliser_noms(noms).tolist() == [
        "le havre",
        "pau",
        "lampaul",
        "paris",
        "lyon",
        "saint augustin",
        "saint etienne",
    ]


def test_code_departement() -> None:
    """Le code est extrait, Corse comprise, sans zéro devant."""
    departements = pd.Series(
        [
            "33 - Gironde",
            "04 - Alpes-de-Haute-Provence",
            "20 - 2B - Haute-Corse",
        ],
        dtype=pd.StringDtype(),
    )
    assert code_departement(departements).tolist() == ["33", "4", "2B"]


def test_ajouter_cles() -> None:
    """Les deux colonnes de rattachement sont ajoutées."""
    soldats = pd.DataFrame(
        {
            "id_naissance_lieu_intitule": ["Rochelle (La)"],
            "id_naissance_departement_intitule": [
                "17 - Charente-Maritime (ex Charente-Inférieure)"
            ],
        },
        dtype=pd.StringDtype(),
    )
    resultat = ajouter_cles(soldats)
    assert resultat.loc[0, "commune"] == "la rochelle"
    assert resultat.loc[0, "departement"] == "17"