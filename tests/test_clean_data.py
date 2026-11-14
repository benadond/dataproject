"""Tests de src/utils/clean_data.py."""

from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

from src.utils.clean_data import (
    agreger_communes,
    ajouter_age,
    ajouter_cles,
    ajouter_lieu_deces,
    ajouter_mois_deces,
    code_actuel,
    code_departement,
    communes_1911,
    completer_codes,
    completer_soldats,
    convertir_positions,
    departement_du_code,
    enregistrer_tables,
    extraire_annee,
    filtrer_soldats,
    lire_dossier_mpf,
    nommer_communes,
    noms_uniques,
    normaliser_noms,
    population_1911,
    rattacher_anciens_departements,
    rattacher_cassini,
    rattacher_sans_article,
    sans_article,
    table_insee,
)


def test_lecture_sans_transformation(tmp_path: Path) -> None:
    """Les CSV sont lus en texte et mis bout à bout.

    Args:
        tmp_path (Path): Répertoire temporaire de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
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
    """Seuls les Morts pour la France nés en métropole sont gardés.

    Returns:
        None: Aucune valeur renvoyée.
    """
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
    """Les valeurs vides sont remplies par la saisie majoritaire.

    Returns:
        None: Aucune valeur renvoyée.
    """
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
    """Les noms sont mis sous une forme comparable.

    Returns:
        None: Aucune valeur renvoyée.
    """
    noms = pd.Series(
        [
            "Havre (Le)",
            "Pau (64)",
            "Lampaul (sans précisions)",
            "Paris 18e arrondissement",
            "Lyon 1er arrondissement",
            "St Augustin",
            "Villers-St-Paul",
            "Saint-Étienne",
            "Aÿ(51)",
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
        "villers saint paul",
        "saint etienne",
        "ay",
    ]


def test_sans_article() -> None:
    """L'article du début est retiré, pas celui du milieu.

    Returns:
        None: Aucune valeur renvoyée.
    """
    noms = pd.Series(["la ciotat", "le havre", "saint jean le blanc"])
    assert sans_article(noms.astype("string")).tolist() == [
        "ciotat",
        "havre",
        "saint jean le blanc",
    ]


def test_code_departement() -> None:
    """Le code est extrait, Corse comprise, sans zéro devant.

    Returns:
        None: Aucune valeur renvoyée.
    """
    departements = pd.Series(
        [
            "33 - Gironde",
            "04 - Alpes-de-Haute-Provence",
            "20 - 2B - Haute-Corse",
        ],
        dtype=pd.StringDtype(),
    )
    assert code_departement(departements).tolist() == ["33", "4", "2B"]


def test_departement_du_code() -> None:
    """Le département vient du code INSEE, outre-mer et Corse compris.

    Returns:
        None: Aucune valeur renvoyée.
    """
    codes = pd.Series(["01001", "2A004", "97209", "75056"], dtype="string")
    assert departement_du_code(codes).tolist() == ["1", "2A", "972", "75"]


def test_ajouter_cles() -> None:
    """Les deux colonnes de rattachement sont ajoutées.

    Returns:
        None: Aucune valeur renvoyée.
    """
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


def insee_exemple() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Petit extrait des fichiers communes et mouvements de l'INSEE.

    Returns:
        pd.DataFrame: Données de test.
    """
    communes = pd.DataFrame(
        {
            "TYPECOM": ["COM", "COMD", "COM"],
            "COM": ["88413", "50173", "50129"],
            "LIBELLE": [
                "Saint-Dié-des-Vosges",
                "Équeurdreville-Hainneville",
                "Cherbourg-en-Cotentin",
            ],
            "COMPARENT": [None, "50129", None],
        },
        dtype=pd.StringDtype(),
    )
    mouvements = pd.DataFrame(
        {
            "COM_AV": ["88413", "50129"],
            "LIBELLE_AV": ["Saint-Dié", "Cherbourg-Octeville"],
            "COM_AP": ["88413", "50129"],
            "LIBELLE_AP": ["Saint-Dié-des-Vosges", "Cherbourg-en-Cotentin"],
        },
        dtype=pd.StringDtype(),
    )
    return communes, mouvements


def test_code_actuel() -> None:
    """Une commune déléguée ou disparue prend le code de 2021.

    Returns:
        None: Aucune valeur renvoyée.
    """
    communes, mouvements = insee_exemple()
    mouvements.loc[2] = ["69999", "Ancienne", "88413", "Saint-Dié"]
    codes = pd.Series(["88413", "50173", "69999", "12345"], dtype="string")
    resultat = code_actuel(codes, communes, mouvements)
    assert resultat.tolist()[:3] == ["88413", "50129", "88413"]
    assert pd.isna(resultat[3])


def test_table_insee() -> None:
    """Les noms récents et anciens mènent au code de 2021.

    Returns:
        None: Aucune valeur renvoyée.
    """
    insee = table_insee(*insee_exemple())
    codes = insee.set_index("commune")["code_insee"]
    assert codes.loc["saint die des vosges"] == "88413"
    assert codes.loc["cherbourg octeville"] == "50129"
    assert codes.loc["equeurdreville hainneville"] == "50129"


def test_completer_codes() -> None:
    """Un lieu de Cassini sans code reçoit celui de l'INSEE.

    Returns:
        None: Aucune valeur renvoyée.
    """
    cassini = pd.DataFrame(
        {
            "nom_1999": ["Saint-Dié", "Néhou"],
            "departement_1999": ["88", "50"],
            "commune_mars_2021": [None, "50370"],
        },
        dtype=pd.StringDtype(),
    )
    resultat = completer_codes(cassini, table_insee(*insee_exemple()))
    assert resultat["commune_mars_2021"].tolist() == ["88413", "50370"]


def cassini_exemple() -> pd.DataFrame:
    """Petite base Cassini : Cherbourg et Octeville forment une commune.

    Returns:
        pd.DataFrame: Données de test.
    """
    return pd.DataFrame(
        {
            "nom_cassini": ["Cherbourg", "Octeville", "la Tache"],
            "nom_an3": ["Cherbourg", "Octeville", "Latache"],
            "nom_1801": ["Cherbourg", "Octeville", "La Tache"],
            "nom_1999": ["Cherbourg", "Octeville", "La Tâche"],
            "departement_1999": ["50", "50", "16"],
            "commune_mars_2021": ["50129", "50129", "16378"],
            "pop_1906_val": ["43000", "4000", None],
            "pop_1911_val": ["43731", "4193", None],
            "pop_1921_val": ["44000", "4300", None],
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
    """Les soldats reçoivent le code INSEE, même avec un ancien nom.

    Returns:
        None: Aucune valeur renvoyée.
    """
    soldats = pd.DataFrame(
        {
            "commune": ["octeville", "latache", "inconnue", "cherbourg"],
            "departement": ["50", "16", "50", "14"],
        },
        dtype=pd.StringDtype(),
    )
    insee = table_insee(*insee_exemple())
    resultat = rattacher_cassini(soldats, cassini_exemple(), insee)
    assert len(resultat) == 4
    assert resultat.loc[0, "code_insee"] == "50129"
    assert resultat.loc[1, "code_insee"] == "16378"
    assert pd.isna(resultat.loc[2, "code_insee"])
    assert resultat.loc[3, "code_insee"] == "50129"
    assert resultat["departement"].tolist() == ["50", "16", "50", "50"]


def test_priorite_aux_communes_peuplees() -> None:
    """Un nom en double est rattaché au lieu qui avait des habitants.

    Returns:
        None: Aucune valeur renvoyée.
    """
    cassini = pd.DataFrame(
        {
            "nom_cassini": ["la Bruyere", "Bruguiere", "le Breuil"],
            "nom_an3": ["Labruguiere", "Labruguiere", "Le Breuil"],
            "nom_1801": ["Labruguière", "Labruguière", "Le Breuil"],
            "nom_1999": ["Labruguière", "Labruguière", "Le Breuil"],
            "departement_1999": ["81", "81", "3"],
            "commune_mars_2021": ["81059", "81120", "03002"],
            "pop_1911_val": [None, "5000", None],
        },
        dtype=pd.StringDtype(),
    )
    peuplee = pd.DataFrame(
        {
            "nom_cassini": ["Breuil"],
            "nom_an3": ["Breuil"],
            "nom_1801": ["Le Breuil"],
            "nom_1999": ["Le Breuil-sur-Couze"],
            "departement_1999": ["3"],
            "commune_mars_2021": ["03043"],
            "pop_1911_val": ["800"],
        },
        dtype=pd.StringDtype(),
    )
    soldats = pd.DataFrame(
        {"commune": ["labruguiere", "le breuil"], "departement": ["81", "3"]},
        dtype=pd.StringDtype(),
    )
    insee = table_insee(*insee_exemple())
    resultat = rattacher_cassini(soldats, pd.concat([cassini, peuplee]), insee)
    assert resultat["code_insee"].tolist() == ["81120", "03043"]


def correspondance_exemple() -> pd.DataFrame:
    """Petite table nom, département, code INSEE.

    Returns:
        pd.DataFrame: Données de test.
    """
    return pd.DataFrame(
        {
            "commune": ["belfort", "la ciotat", "longeville", "la longeville"],
            "departement": ["90", "13", "25", "25"],
            "code_insee": ["90010", "13028", "25343", "25344"],
        },
        dtype=pd.StringDtype(),
    )


def test_rattacher_anciens_departements() -> None:
    """Un soldat noté dans le Haut-Rhin est cherché dans le Territoire.

    Returns:
        None: Aucune valeur renvoyée.
    """
    soldats = pd.DataFrame(
        {
            "commune": ["belfort"],
            "departement": ["68"],
            "code_insee": [None],
        },
        dtype=pd.StringDtype(),
    )
    resultat = rattacher_anciens_departements(
        soldats, correspondance_exemple()
    )
    assert resultat.loc[0, "code_insee"] == "90010"


def test_rattacher_sans_article() -> None:
    """Sans article, seuls les noms sans ambiguïté sont rattachés.

    Returns:
        None: Aucune valeur renvoyée.
    """
    soldats = pd.DataFrame(
        {
            "commune": ["ciotat", "longeville"],
            "departement": ["13", "25"],
            "code_insee": [None, None],
        },
        dtype=pd.StringDtype(),
    )
    resultat = rattacher_sans_article(soldats, correspondance_exemple())
    assert resultat.loc[0, "code_insee"] == "13028"
    assert pd.isna(resultat.loc[1, "code_insee"])


def test_noms_uniques() -> None:
    """Un nom présent dans deux communes différentes est écarté.

    Returns:
        None: Aucune valeur renvoyée.
    """
    correspondance = pd.DataFrame(
        {
            "commune": ["octeville", "octeville", "cherbourg"],
            "departement": ["50", "76", "50"],
            "code_insee": ["50129", "76481", "50129"],
        }
    )
    uniques = noms_uniques(correspondance)
    assert len(uniques) == 1
    assert uniques.loc["cherbourg"] == "50129"


def test_convertir_positions() -> None:
    """Un point Lambert 93 de Paris est bien placé en latitude/longitude.

    Returns:
        None: Aucune valeur renvoyée.
    """
    positions = pd.Series(["POINT(652469 6862035)"], dtype=pd.StringDtype())
    resultat = convertir_positions(positions)
    assert resultat["lat"].round(1).tolist() == [48.9]
    assert resultat["lon"].round(1).tolist() == [2.4]


def test_population_1911() -> None:
    """Une population de 1911 incohérente est remplacée par la moyenne.

    Returns:
        None: Aucune valeur renvoyée.
    """
    cassini = pd.DataFrame(
        {
            "pop_1906_val": ["4994", "1190", "300", None],
            "pop_1911_val": ["1175", "4764", "320", "250"],
            "pop_1921_val": ["4680", "1112", "280", None],
        },
        dtype=pd.StringDtype(),
    )
    assert population_1911(cassini).tolist() == [4837, 1151, 320, 250]


def test_communes_1911() -> None:
    """Les populations s'additionnent et les lieux sans population partent.

    Returns:
        None: Aucune valeur renvoyée.
    """
    communes = communes_1911(cassini_exemple())
    assert communes["code_insee"].tolist() == ["50129"]
    assert communes.loc[0, "nom"] == "Cherbourg"
    assert communes.loc[0, "pop_1911"] == 43731 + 4193
    assert communes.loc[0, "departement"] == "50"


def test_nommer_communes() -> None:
    """Le nom affiché est celui de la commune en 2021.

    Returns:
        None: Aucune valeur renvoyée.
    """
    communes = pd.DataFrame(
        {"code_insee": ["50129", "16378"], "nom": ["Cherbourg", "La Tâche"]},
        dtype=pd.StringDtype(),
    )
    insee_communes, _ = insee_exemple()
    resultat = nommer_communes(communes, insee_communes)
    assert resultat["nom"].tolist() == ["Cherbourg-en-Cotentin", "La Tâche"]


def test_extraire_annee() -> None:
    """L'année est extraite, même d'une date incomplète.

    Returns:
        None: Aucune valeur renvoyée.
    """
    dates = pd.Series(
        ["1888-05-31", "1881-00-00", "0000-00-00"], dtype=pd.StringDtype()
    )
    annees = extraire_annee(dates)
    assert annees[0] == 1888
    assert annees[1] == 1881
    assert pd.isna(annees[2])


def test_ajouter_age() -> None:
    """L'âge est calculé et vidé s'il est incohérent ou inconnu.

    Returns:
        None: Aucune valeur renvoyée.
    """
    soldats = pd.DataFrame(
        {
            "naissance_jour_mois_annee": [
                "1890-05-13",
                "1884-12-26",
                "1700-01-01",
                "1895-02-01",
                "4015-01-01",
            ],
            "deces_jour_mois_annee": [
                "1916-10-09",
                "0000-00-00",
                "1915-03-02",
                "1955-06-30",
                "1916-01-01",
            ],
        },
        dtype=pd.StringDtype(),
    )
    resultat = ajouter_age(soldats)
    assert resultat.loc[0, "age"] == 26
    assert pd.isna(resultat.loc[1, "age"])
    assert pd.isna(resultat.loc[2, "age"])
    assert resultat.loc[2, "annee_deces"] == 1915
    assert pd.isna(resultat.loc[3, "annee_deces"])
    assert pd.isna(resultat.loc[2, "annee_naissance"])
    assert pd.isna(resultat.loc[4, "annee_naissance"])


def test_ajouter_mois_deces() -> None:
    """Le mois est gardé si la date est complète et pendant la guerre.

    Returns:
        None: Aucune valeur renvoyée.
    """
    soldats = pd.DataFrame(
        {
            "deces_jour_mois_annee": [
                "1916-10-09",
                "1916-00-00",
                "1955-06-30",
                pd.NA,
            ],
            "annee_deces": [1916, 1916, pd.NA, pd.NA],
        },
    )
    soldats["deces_jour_mois_annee"] = soldats["deces_jour_mois_annee"].astype(
        pd.StringDtype()
    )
    resultat = ajouter_mois_deces(soldats)
    assert resultat.loc[0, "mois_deces"] == 10
    assert pd.isna(resultat.loc[1, "mois_deces"])
    assert pd.isna(resultat.loc[2, "mois_deces"])
    assert pd.isna(resultat.loc[3, "mois_deces"])


def test_ajouter_lieu_deces() -> None:
    """Le département de décès est codé et un mort en France le reste.

    Returns:
        None: Aucune valeur renvoyée.
    """
    soldats = pd.DataFrame(
        {
            "id_deces_departement_intitule": [
                "55 - Meuse",
                None,
                None,
                "Maroc",
            ],
            "id_deces_pays_intitule": [None, "Belgique", None, "Maroc"],
        },
        dtype=pd.StringDtype(),
    )
    resultat = ajouter_lieu_deces(soldats)
    assert resultat.loc[0, "departement_deces"] == "55"
    assert resultat["pays_deces"].tolist()[:2] == ["France", "Belgique"]
    assert pd.isna(resultat.loc[1, "departement_deces"])
    assert pd.isna(resultat.loc[2, "pays_deces"])
    assert pd.isna(resultat.loc[3, "departement_deces"])
    assert resultat.loc[3, "pays_deces"] == "Maroc"


def test_agreger_communes() -> None:
    """Les morts sont comptés et rapportés à la population de 1911.

    Returns:
        None: Aucune valeur renvoyée.
    """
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
    """Les tables écrites dans SQLite peuvent être relues.

    Args:
        tmp_path (Path): Répertoire temporaire de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    url = f"sqlite:///{tmp_path / 'test.sqlite'}"
    table = pd.DataFrame({"code_insee": ["50129"], "morts": [2]})
    enregistrer_tables({"communes": table}, url)
    engine = create_engine(url)
    relue = pd.read_sql("communes", engine)
    engine.dispose()
    assert len(relue) == len(table)
    assert relue["code_insee"].values[0] == table["code_insee"].values[0]
    assert relue["morts"].values[0] == table["morts"].values[0]
