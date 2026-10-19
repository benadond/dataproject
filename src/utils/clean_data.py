"""Nettoyage des données brutes et remplissage de la base SQLite."""

from pathlib import Path

import pandas as pd
from pyproj import Transformer
from sqlalchemy import create_engine

import config


def lire_dossier_mpf(dossier: Path, colonnes: list[str]) -> pd.DataFrame:
    """Lit tous les CSV d'un dossier en texte."""
    return pd.concat(
        [
            pd.read_csv(
                chemin,
                sep=config.MPF_SEPARATOR,
                usecols=colonnes,
                dtype=pd.StringDtype(),
            )
            for chemin in sorted(dossier.glob("*.csv"))
        ],
        ignore_index=True,
    )


def filtrer_soldats(soldats: pd.DataFrame) -> pd.DataFrame:
    """Garde les Morts pour la France nés en France métropolitaine."""
    departement = soldats["id_naissance_departement_intitule"].fillna("")
    masque = (
        (soldats["id_mention_intitule"] == "Mort pour la France")
        & (soldats["id_naissance_pays_intitule"] == "France")
        & ~departement.str.startswith("97")
        & ~departement.str.startswith("98")
    )
    return soldats[masque].reset_index(drop=True)


def valeur_par_fiche(annotations: pd.DataFrame, colonne: str) -> pd.Series:
    """Donne, pour chaque fiche, la valeur la plus souvent saisie."""
    comptage = annotations.value_counts(
        ["lien_ark_fiche", colonne]
    ).reset_index()
    comptage = comptage.drop_duplicates("lien_ark_fiche")
    return comptage.set_index("lien_ark_fiche")[colonne]


def completer_soldats(
    soldats: pd.DataFrame, annotations: pd.DataFrame
) -> pd.DataFrame:
    """Remplit les informations manquantes avec les annotations."""
    soldats = soldats.replace(config.DATE_INCONNUE, pd.NA)
    annotations = annotations.replace(config.DATE_INCONNUE, pd.NA)
    for colonne in config.COLONNES_A_COMPLETER:
        valeurs = soldats["lien_ark_fiche"].map(
            valeur_par_fiche(annotations, colonne)
        )
        soldats[colonne] = soldats[colonne].fillna(valeurs)
    return soldats


def normaliser_noms(noms: pd.Series) -> pd.Series:
    """Met les noms de communes sous une forme simple pour les comparer."""
    noms = noms.str.replace(r"^(.*) \((Le|La|Les|L')\)$", r"\2 \1", regex=True)
    noms = noms.str.replace(r" \(.*\)", "", regex=True)
    noms = noms.str.replace(r" \d+(er|e) arrondissement$", "", regex=True)
    noms = noms.str.lower().str.normalize("NFKD")
    noms = noms.str.encode("ascii", errors="ignore").str.decode("ascii")
    noms = noms.str.replace("-", " ").str.replace("'", " ")
    noms = noms.str.replace(r"^st ", "saint ", regex=True)
    noms = noms.str.replace(r"^ste ", "sainte ", regex=True)
    return noms.str.split().str.join(" ")


def code_departement(departements: pd.Series) -> pd.Series:
    """Extrait le code du département, sans zéro devant."""
    parties = departements.str.split(" - ")
    code = parties.str[0].where(parties.str[0] != "20", parties.str[1])
    return code.str.lstrip("0")


def ajouter_cles(soldats: pd.DataFrame) -> pd.DataFrame:
    """Ajoute le nom de commune normalisé et le code du département."""
    soldats = soldats.copy()
    soldats["commune"] = normaliser_noms(soldats["id_naissance_lieu_intitule"])
    soldats["departement"] = code_departement(
        soldats["id_naissance_departement_intitule"]
    )
    return soldats


def table_correspondance(cassini: pd.DataFrame) -> pd.DataFrame:
    """Associe chaque nom connu d'un lieu à son code INSEE actuel."""
    tables = [
        pd.DataFrame(
            {
                "commune": normaliser_noms(cassini[colonne]),
                "departement": cassini["departement_1999"],
                "code_insee": cassini["commune_mars_2021"],
            }
        )
        for colonne in ["nom_1999", "nom_1801", "nom_an3", "nom_cassini"]
    ]
    correspondance = pd.concat(tables, ignore_index=True).dropna()
    return correspondance.drop_duplicates(["commune", "departement"])


def noms_uniques(correspondance: pd.DataFrame) -> pd.Series:
    """Donne le code INSEE des noms qui n'existent qu'une fois en France."""
    codes = correspondance.drop_duplicates(["commune", "code_insee"])
    codes = codes.drop_duplicates("commune", keep=False)
    return codes.set_index("commune")["code_insee"]


def rattacher_cassini(
    soldats: pd.DataFrame, cassini: pd.DataFrame
) -> pd.DataFrame:
    """Ajoute à chaque soldat le code INSEE actuel de sa commune."""
    correspondance = table_correspondance(cassini)
    soldats = soldats.merge(
        correspondance, on=["commune", "departement"], how="left"
    )
    secours = soldats["commune"].map(noms_uniques(correspondance))
    soldats["code_insee"] = soldats["code_insee"].fillna(secours)
    codes = correspondance.drop_duplicates("code_insee")
    departements = codes.set_index("code_insee")["departement"]
    soldats["departement"] = (
        soldats["code_insee"].map(departements).fillna(soldats["departement"])
    )
    return soldats


def convertir_positions(positions: pd.Series) -> pd.DataFrame:
    """Convertit des points Lambert 93 en latitude et longitude."""
    coordonnees = (
        positions.str.removeprefix("POINT(")
        .str.removesuffix(")")
        .str.split(" ", expand=True)
        .astype(float)
    )
    transformateur = Transformer.from_crs(2154, 4326, always_xy=True)
    lon, lat = transformateur.transform(coordonnees[0], coordonnees[1])
    return pd.DataFrame({"lat": lat, "lon": lon}, index=positions.index)


def communes_1911(cassini: pd.DataFrame) -> pd.DataFrame:
    """Donne la population de 1911 et la position de chaque commune."""
    lieux = cassini.copy()
    lieux["pop_1911"] = pd.to_numeric(lieux["pop_1911_val"]).fillna(0)
    lieux["position"] = lieux["position_1999"].fillna(
        lieux["position_cassini"]
    )
    lieux = lieux.dropna(subset=["commune_mars_2021"])
    lieux = lieux.sort_values("pop_1911", ascending=False)
    communes = lieux.groupby("commune_mars_2021").agg(
        nom=("nom_1999", "first"),
        departement=("departement_1999", "first"),
        pop_1911=("pop_1911", "sum"),
        position=("position", "first"),
    )
    communes = communes[communes["pop_1911"] > 0].dropna()
    communes = communes.join(convertir_positions(communes["position"]))
    communes = communes.drop(columns="position").reset_index()
    return communes.rename(columns={"commune_mars_2021": "code_insee"})


def extraire_annee(dates: pd.Series) -> pd.Series:
    """Extrait l'année d'une date AAAA-MM-JJ, vide si elle est inconnue."""
    annees = pd.to_numeric(dates.str[:4])
    return annees.where(annees > 0)


def ajouter_lieu_deces(soldats: pd.DataFrame) -> pd.DataFrame:
    """Ajoute le département et le pays de décès."""
    soldats = soldats.copy()
    soldats["departement_deces"] = code_departement(
        soldats["id_deces_departement_intitule"]
    )
    pays = soldats["id_deces_pays_intitule"]
    soldats["pays_deces"] = pays.where(
        soldats["departement_deces"].isna(), "France"
    )
    return soldats


def ajouter_age(soldats: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les années de naissance et de décès, et l'âge au décès."""
    soldats = soldats.copy()
    soldats["annee_naissance"] = extraire_annee(
        soldats["naissance_jour_mois_annee"]
    )
    soldats["annee_deces"] = extraire_annee(soldats["deces_jour_mois_annee"])
    age = soldats["annee_deces"] - soldats["annee_naissance"]
    soldats["age"] = age.where(age.between(config.AGE_MIN, config.AGE_MAX))
    return soldats


def agreger_communes(
    soldats: pd.DataFrame, communes: pd.DataFrame
) -> pd.DataFrame:
    """Compte les morts par commune et calcule le taux pour 1000 habitants."""
    communes = communes[communes["pop_1911"] >= config.POP_MIN].copy()
    morts = soldats["code_insee"].value_counts()
    communes["morts"] = communes["code_insee"].map(morts).fillna(0).astype(int)
    taux = communes["morts"] / communes["pop_1911"] * 1000
    communes["taux"] = taux.round(1)
    communes["annexee_1914"] = communes["departement"].isin(
        config.ALSACE_MOSELLE
    )
    return communes.reset_index(drop=True)


def enregistrer_tables(tables: dict[str, pd.DataFrame], url: str) -> None:
    """Écrit chaque DataFrame dans une table de la base SQLite."""
    engine = create_engine(url)
    with engine.begin() as connexion:
        for nom, table in tables.items():
            table.to_sql(nom, connexion, if_exists="replace", index=False)
    engine.dispose()


def clean_data() -> None:
    """Nettoie les données brutes et remplit la base SQLite."""
    soldats = filtrer_soldats(
        lire_dossier_mpf(config.MPF_DIR, config.MPF_COLUMNS)
    )
    annotations = lire_dossier_mpf(
        config.ANNOTATIONS_DIR, config.ANNOTATIONS_COLUMNS
    )
    cassini = pd.read_csv(
        config.CASSINI_FILE,
        usecols=config.CASSINI_COLUMNS,
        dtype=pd.StringDtype(),
    )
    soldats = ajouter_cles(completer_soldats(soldats, annotations))
    soldats = ajouter_age(rattacher_cassini(soldats, cassini))
    soldats = ajouter_lieu_deces(soldats)
    soldats = soldats.rename(columns={"id_grade_intitule": "grade"})
    colonnes = [
        "code_insee",
        "departement",
        "annee_naissance",
        "annee_deces",
        "age",
        "grade",
        "departement_deces",
        "pays_deces",
    ]
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    enregistrer_tables(
        {
            config.TABLE_CLEANED: soldats[colonnes],
            config.TABLE_COMMUNES: agreger_communes(
                soldats, communes_1911(cassini)
            ),
        },
        config.DB_URL,
    )


if __name__ == "__main__":
    clean_data()