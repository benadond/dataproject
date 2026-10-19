"""Tests de src/utils/clean_data.py."""

from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

from src.utils.clean_data import (
    agreger_communes,
    ajouter_age,
    ajouter_cles,
    ajouter_lieu_deces,
    code_departement,
    communes_1911,
    completer_soldats,
    convertir_positions,
    enregistrer_tables,
    extraire_annee,
    filtrer_soldats,
    lire_dossier_mpf,
    noms_uniques,
    normaliser_noms,
    rattacher_cassini,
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


def test_completer_soldats() -> None:
    """Les valeurs vides sont remplies par la saisie majoritaire."""
    soldats = pd.DataFrame(
        {
            "lien_ark_fiche": ["f1", "f2", "f3"],
            "naissance_jour_mois_annee": ["1890-01-01", None, None],
            "id_naissance_lieu_intitule": ["Bordeaux", None, None],
            "deces_jour_mois_annee": ["1915-03-02", "0000-00-00", None],
            "id_deces_departement_intitule": [None, None, None],
            "id_deces_pays_intitule": [None, None, None],
            "id_grade_intitule": ["soldat", None, None],
        },
        dtype=pd.StringDtype(),
    )
    annotations = pd.DataFrame(
        {
            "lien_ark_fiche": ["f1", "f2", "f2", "f2"],
            "naissance_jour_mois_annee": [None, None, None, None],
            "id_naissance_lieu_intitule": [
                "Talence",
                "Brest",
                "Brest",
                "Brestt",
            ],
            "deces_jour_mois_annee": [
                "1916-01-01",
                "1917-05-04",
                "1917-05-04",
                "0000-00-00",
            ],
            "id_deces_departement_intitule": [None, None, None, None],
            "id_deces_pays_intitule": [None, None, None, None],
            "id_grade_intitule": ["caporal", "sergent", None, None],
        },
        dtype=pd.StringDtype(),
    )
    resultat = completer_soldats(soldats, annotations)
    assert resultat["id_naissance_lieu_intitule"].tolist()[:2] == [
        "Bordeaux",
        "Brest",
    ]
    assert resultat["deces_jour_mois_annee"].tolist()[:2] == [
        "1915-03-02",
        "1917-05-04",
    ]
    assert resultat["id_grade_intitule"].tolist()[:2] == ["soldat", "sergent"]
    assert resultat.iloc[2, 1:].isna().all()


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


def cassini_exemple() -> pd.DataFrame:
    """Petite base Cassini : Cherbourg et Octeville forment une commune."""
    return pd.DataFrame(
        {
            "nom_cassini": ["Cherbourg", "Octeville", "la Tache"],
            "nom_an3": ["Cherbourg", "Octeville", "Latache"],
            "nom_1801": ["Cherbourg", "Octeville", "La Tache"],
            "nom_1999": ["Cherbourg", "Octeville", "La Tâche"],
            "departement_1999": ["50", "50", "16"],
            "commune_mars_2021": ["50129", "50129", "16378"],
            "pop_1911_val": ["43731", "4193", None],
            "position_1999": [
                "POINT(366587.2 6958589.0)",
                None,
                "POINT(470000.0 6540000.0)",
            ],
            "position_cassini": [
                "POINT(366101.1 6958280.3)",
                "POINT(364664.8 6956881.5)",
                None,
            ],
        },
        dtype=pd.StringDtype(),
    )


def test_rattacher_cassini() -> None:
    """Les soldats reçoivent le code INSEE, même avec un ancien nom."""
    soldats = pd.DataFrame(
        {
            "commune": ["octeville", "latache", "inconnue", "cherbourg"],
            "departement": ["50", "16", "50", "14"],
        },
        dtype=pd.StringDtype(),
    )
    resultat = rattacher_cassini(soldats, cassini_exemple())
    assert len(resultat) == 4
    assert resultat.loc[0, "code_insee"] == "50129"
    assert resultat.loc[1, "code_insee"] == "16378"
    assert pd.isna(resultat.loc[2, "code_insee"])
    assert resultat.loc[3, "code_insee"] == "50129"
    assert resultat["departement"].tolist() == ["50", "16", "50", "50"]


def test_noms_uniques() -> None:
    """Un nom présent dans deux communes différentes est écarté."""
    correspondance = pd.DataFrame(
        {
            "commune": ["octeville", "octeville", "cherbourg"],
            "departement": ["50", "76", "50"],
            "code_insee": ["50129", "76481", "50129"],
        }
    )
    assert noms_uniques(correspondance).to_dict() == {"cherbourg": "50129"}


def test_convertir_positions() -> None:
    """Un point Lambert 93 de Paris est bien placé en latitude/longitude."""
    positions = pd.Series(["POINT(652469 6862035)"], dtype=pd.StringDtype())
    resultat = convertir_positions(positions)
    assert resultat["lat"].round(1).tolist() == [48.9]
    assert resultat["lon"].round(1).tolist() == [2.4]


def test_communes_1911() -> None:
    """Les populations s'additionnent et les lieux sans population partent."""
    communes = communes_1911(cassini_exemple())
    assert communes["code_insee"].tolist() == ["50129"]
    assert communes.loc[0, "nom"] == "Cherbourg"
    assert communes.loc[0, "pop_1911"] == 43731 + 4193


def test_extraire_annee() -> None:
    """L'année est extraite, même d'une date incomplète."""
    dates = pd.Series(
        ["1888-05-31", "1881-00-00", "0000-00-00"], dtype=pd.StringDtype()
    )
    annees = extraire_annee(dates)
    assert annees[0] == 1888
    assert annees[1] == 1881
    assert pd.isna(annees[2])


def test_ajouter_age() -> None:
    """L'âge est calculé et vidé s'il est incohérent ou inconnu."""
    soldats = pd.DataFrame(
        {
            "naissance_jour_mois_annee": [
                "1890-05-13",
                "1884-12-26",
                "1700-01-01",
            ],
            "deces_jour_mois_annee": [
                "1916-10-09",
                "0000-00-00",
                "1915-03-02",
            ],
        },
        dtype=pd.StringDtype(),
    )
    resultat = ajouter_age(soldats)
    assert resultat.loc[0, "age"] == 26
    assert pd.isna(resultat.loc[1, "age"])
    assert pd.isna(resultat.loc[2, "age"])
    assert resultat.loc[2, "annee_deces"] == 1915


def test_ajouter_lieu_deces() -> None:
    """Le département de décès est codé et un mort en France le reste."""
    soldats = pd.DataFrame(
        {
            "id_deces_departement_intitule": ["55 - Meuse", None, None],
            "id_deces_pays_intitule": [None, "Belgique", None],
        },
        dtype=pd.StringDtype(),
    )
    resultat = ajouter_lieu_deces(soldats)
    assert resultat.loc[0, "departement_deces"] == "55"
    assert resultat["pays_deces"].tolist()[:2] == ["France", "Belgique"]
    assert pd.isna(resultat.loc[1, "departement_deces"])
    assert pd.isna(resultat.loc[2, "pays_deces"])


def test_agreger_communes() -> None:
    """Les morts sont comptés et rapportés à la population de 1911."""
    soldats = pd.DataFrame(
        {"code_insee": ["50129", "50129", "67482", None]},
        dtype=pd.StringDtype(),
    )
    communes = pd.DataFrame(
        {
            "code_insee": ["50129", "67482", "16378", "05001"],
            "departement": ["50", "67", "16", "5"],
            "pop_1911": [1000, 2000, 500, 10],
        }
    )
    resultat = agreger_communes(soldats, communes)
    assert resultat["code_insee"].tolist() == ["50129", "67482", "16378"]
    assert resultat["morts"].tolist() == [2, 1, 0]
    assert resultat["taux"].tolist() == [2.0, 0.5, 0.0]
    assert resultat["annexee_1914"].tolist() == [False, True, False]


def test_enregistrer_tables(tmp_path: Path) -> None:
    """Les tables écrites dans SQLite peuvent être relues."""
    url = f"sqlite:///{tmp_path / 'test.sqlite'}"
    table = pd.DataFrame({"code_insee": ["50129"], "morts": [2]})
    enregistrer_tables({"communes": table}, url)
    engine = create_engine(url)
    relue = pd.read_sql("communes", engine)
    engine.dispose()
    assert relue.to_dict() == table.to_dict()