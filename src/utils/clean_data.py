"""Nettoyage des données brutes et remplissage de la base SQLite."""

from pathlib import Path
from time import perf_counter

import pandas as pd
from pyproj import Transformer
from sqlalchemy import create_engine

import config
from src.schemas import valider_communes
from src.utils.common_functions import (
    afficher_etape,
    filtrer_communes,
    formater_duree,
    separer_milliers,
)


def lire_dossier_mpf(dossier: Path, colonnes: list[str]) -> pd.DataFrame:
    """Lit tous les CSV d'un dossier en texte.

    Args:
        dossier (Path): Dossier contenant les fichiers CSV.
        colonnes (list[str]): Liste des colonnes à charger.

    Returns:
        pd.DataFrame: Données concaténées sous forme de DataFrame.
    """
    try:
        fichiers = sorted(dossier.glob("*.csv"))
        if not fichiers:
            return pd.DataFrame(columns=colonnes)
        morceaux = [
            pd.read_csv(
                chemin,
                sep=config.MPF_SEPARATOR,
                usecols=colonnes,
                dtype=pd.StringDtype(),
            )
            for chemin in fichiers
        ]
        return pd.concat(morceaux, ignore_index=True)
    except Exception as erreur:
        afficher_etape(
            f"Erreur lors de la lecture de {dossier.name} : {erreur}"
        )
        raise


def filtrer_soldats(soldats: pd.DataFrame) -> pd.DataFrame:
    """Garde les Morts pour la France nés en France métropolitaine.

    Args:
        soldats (pd.DataFrame): Fiches brutes du ministère des Armées.

    Returns:
        pd.DataFrame: Fiches filtrées avec mention valide en métropole.
    """
    departement = soldats["id_naissance_departement_intitule"].fillna("")
    # Exclusion de l'outre-mer (97/98) non recensé dans la base 1911
    masque = (
        (soldats["id_mention_intitule"] == "Mort pour la France")
        & (soldats["id_naissance_pays_intitule"] == "France")
        & ~departement.str.startswith("97")
        & ~departement.str.startswith("98")
    )
    return soldats[masque].reset_index(drop=True)


def valeur_par_fiche(annotations: pd.DataFrame, colonne: str) -> pd.Series:
    """Donne, pour chaque fiche, la valeur la plus souvent saisie.

    Args:
        annotations (pd.DataFrame): Annotations collaboratives citoyennes.
        colonne (str): Nom de la colonne dont extraire le consensus.

    Returns:
        pd.Series: Série indexée par l'identifiant de la fiche.
    """
    comptage = annotations.value_counts(
        ["lien_ark_fiche", colonne]
    ).reset_index()
    comptage = comptage.drop_duplicates("lien_ark_fiche")
    return comptage.set_index("lien_ark_fiche")[colonne]


def completer_soldats(
    soldats: pd.DataFrame, annotations: pd.DataFrame
) -> pd.DataFrame:
    """Remplit les informations manquantes avec les annotations.

    Args:
        soldats (pd.DataFrame): Fiches militaires brutes.
        annotations (pd.DataFrame): Données d'indexation collaborative.

    Returns:
        pd.DataFrame: Fiches enrichies des consensus citoyens.
    """
    soldats = soldats.replace(config.DATE_INCONNUE, pd.NA)
    annotations = annotations.replace(config.DATE_INCONNUE, pd.NA)
    for colonne in config.COLONNES_A_COMPLETER:
        valeurs = soldats["lien_ark_fiche"].map(
            valeur_par_fiche(annotations, colonne)
        )
        soldats[colonne] = soldats[colonne].fillna(valeurs)
    return soldats


def normaliser_noms(noms: pd.Series) -> pd.Series:
    """Met les noms de communes sous une forme simple pour les comparer.

    Supprime accents, articles rejetés et tirets pour réconcilier
    l'orthographe de 1914 avec la nomenclature INSEE contemporaine.

    Args:
        noms (pd.Series): Série des toponymes bruts.

    Returns:
        pd.Series: Toponymes normalisés en minuscules sans diacritiques.
    """
    # Remise des articles en tête (ex. « Havre (Le) » -> « Le Havre »)
    noms = noms.str.replace(r"^(.*) \((Le|La|Les|L')\)$", r"\2 \1", regex=True)
    noms = noms.str.replace(r"\s*\(.*\)", "", regex=True)
    noms = noms.str.replace(r" \d+(er|e) arrondissement$", "", regex=True)
    noms = noms.str.lower().str.normalize("NFKD")
    noms = noms.str.encode("ascii", errors="ignore").str.decode("ascii")
    noms = noms.str.replace("-", " ").str.replace("'", " ")
    noms = noms.str.replace(r"\bst\b", "saint", regex=True)
    noms = noms.str.replace(r"\bste\b", "sainte", regex=True)
    return noms.str.split().str.join(" ")


def sans_article(noms: pd.Series) -> pd.Series:
    """Retire l'article au début d'un nom déjà normalisé.

    Args:
        noms (pd.Series): Noms normalisés.

    Returns:
        pd.Series: Noms épurés de leur article initial.
    """
    return noms.str.replace(r"^(le|la|les|l) ", "", regex=True)


def code_departement(departements: pd.Series) -> pd.Series:
    """Extrait le code du département, sans zéro devant.

    Args:
        departements (pd.Series): Libellés de départements (ex. 75 - Paris).

    Returns:
        pd.Series: Code département textuel sans zéro initial.
    """
    parties = departements.str.split(" - ")
    code = parties.str[0].where(parties.str[0] != "20", parties.str[1])
    return code.str.lstrip("0")


def departement_du_code(codes: pd.Series) -> pd.Series:
    """Déduit le département d'un code INSEE, sans zéro devant.

    Args:
        codes (pd.Series): Codes INSEE communaux.

    Returns:
        pd.Series: Code département sans zéro initial.
    """
    outre_mer = codes.str.startswith("97")
    departement = codes.str[:2].where(~outre_mer, codes.str[:3])
    return departement.str.lstrip("0")


def ajouter_cles(soldats: pd.DataFrame) -> pd.DataFrame:
    """Ajoute le nom de commune normalisé et le code du département.

    Args:
        soldats (pd.DataFrame): Fiches soldats.

    Returns:
        pd.DataFrame: Fiches avec colonnes 'commune' et 'departement'.
    """
    soldats = soldats.copy()
    soldats["commune"] = normaliser_noms(soldats["id_naissance_lieu_intitule"])
    soldats["departement"] = code_departement(
        soldats["id_naissance_departement_intitule"]
    )
    return soldats


def table_correspondance(cassini: pd.DataFrame) -> pd.DataFrame:
    """Associe chaque nom connu d'un lieu à son code INSEE actuel.

    Args:
        cassini (pd.DataFrame): Table historique de la base Cassini.

    Returns:
        pd.DataFrame: Table de passage [commune, departement, code_insee].
    """
    lieux = cassini.copy()
    lieux["pop"] = pd.to_numeric(lieux["pop_1911_val"]).fillna(0)
    lieux = lieux.sort_values("pop", ascending=False)
    tables = [
        pd.DataFrame(
            {
                "commune": normaliser_noms(groupe[colonne]),
                "departement": groupe["departement_1999"],
                "code_insee": groupe["commune_mars_2021"],
            }
        )
        for groupe in [lieux[lieux["pop"] > 0], lieux[lieux["pop"] == 0]]
        for colonne in ["nom_1999", "nom_1801", "nom_an3", "nom_cassini"]
    ]
    correspondance = pd.concat(tables, ignore_index=True).dropna()
    return correspondance.drop_duplicates(["commune", "departement"])


def code_actuel(
    codes: pd.Series, communes: pd.DataFrame, mouvements: pd.DataFrame
) -> pd.Series:
    """Remplace un ancien code INSEE par celui de la commune de 2021.

    Args:
        codes (pd.Series): Série des codes INSEE historiques.
        communes (pd.DataFrame): Table des communes du COG 2021.
        mouvements (pd.DataFrame): Historique des modifications du COG.

    Returns:
        pd.Series: Codes INSEE mis à jour selon la géographie 2021.
    """
    actuels = communes.loc[communes["TYPECOM"] == "COM", "COM"]
    avec_parent = communes.dropna(subset=["COMPARENT"])
    parents = avec_parent.set_index("COM")["COMPARENT"]
    changements = mouvements[mouvements["COM_AV"] != mouvements["COM_AP"]]
    changements = changements.drop_duplicates("COM_AV")
    fusions = changements.set_index("COM_AV")["COM_AP"]
    for _ in range(3):
        suivant = codes.map(parents).fillna(codes.map(fusions))
        codes = codes.where(codes.isin(actuels), suivant)
    return codes.where(codes.isin(actuels))


def table_insee(
    communes: pd.DataFrame, mouvements: pd.DataFrame
) -> pd.DataFrame:
    """Associe les noms récents ou anciens des communes à leur code 2021.

    Args:
        communes (pd.DataFrame): Communes du Code officiel géographique.
        mouvements (pd.DataFrame): Table des mouvements et fusions de communes.

    Returns:
        pd.DataFrame: Table de passage [commune, departement, code_insee].
    """
    noms = pd.concat(
        [
            communes[["LIBELLE", "COM"]],
            mouvements[["LIBELLE_AV", "COM_AV"]].rename(
                columns={"LIBELLE_AV": "LIBELLE", "COM_AV": "COM"}
            ),
            mouvements[["LIBELLE_AP", "COM_AP"]].rename(
                columns={"LIBELLE_AP": "LIBELLE", "COM_AP": "COM"}
            ),
        ],
        ignore_index=True,
    )
    insee = pd.DataFrame(
        {
            "commune": normaliser_noms(noms["LIBELLE"]),
            "departement": departement_du_code(noms["COM"]),
            "code_insee": code_actuel(noms["COM"], communes, mouvements),
        }
    )
    insee = insee.dropna()
    insee = insee[~insee["code_insee"].str.startswith("97")]
    return insee.drop_duplicates(["commune", "departement"])


def completer_codes(
    cassini: pd.DataFrame, insee: pd.DataFrame
) -> pd.DataFrame:
    """Ajoute le code INSEE aux lieux de Cassini qui n'en ont pas.

    Args:
        cassini (pd.DataFrame): Table des paroisses et communes Cassini.
        insee (pd.DataFrame): Table de correspondance INSEE.

    Returns:
        pd.DataFrame: Table Cassini enrichie des codes INSEE 2021.
    """
    cles = pd.DataFrame(
        {
            "commune": normaliser_noms(cassini["nom_1999"]),
            "departement": cassini["departement_1999"],
        }
    )
    codes = cles.merge(insee, on=["commune", "departement"], how="left")
    lieux = cassini.copy()
    lieux["commune_mars_2021"] = lieux["commune_mars_2021"].fillna(
        pd.Series(codes["code_insee"].values, index=lieux.index)
    )
    return lieux


def noms_uniques(correspondance: pd.DataFrame) -> pd.Series:
    """Donne le code INSEE des noms qui n'existent qu'une fois en France.

    Args:
        correspondance (pd.DataFrame): Table de correspondance toponymique.

    Returns:
        pd.Series: Série indexée par toponyme avec code INSEE garanti unique.
    """
    codes = correspondance.drop_duplicates(["commune", "code_insee"])
    codes = codes.drop_duplicates("commune", keep=False)
    return codes.set_index("commune")["code_insee"]


def rattacher_anciens_departements(
    soldats: pd.DataFrame, correspondance: pd.DataFrame
) -> pd.DataFrame:
    """Cherche les soldats non trouvés dans les départements récents.

    La Seine (75) et la Seine-et-Oise (78) ont été scindées dans les
    années 1960 en plusieurs départements (75, 91, 92, 93, 94, 95).

    Args:
        soldats (pd.DataFrame): Fiches soldats non encore appariées.
        correspondance (pd.DataFrame): Table de correspondance toponymique.

    Returns:
        pd.DataFrame: Fiches soldats avec codes INSEE rattachés.
    """
    soldats = soldats.copy()
    for ancien, nouveaux in config.ANCIENS_DEPARTEMENTS.items():
        for nouveau in nouveaux:
            manquants = soldats["code_insee"].isna() & (
                soldats["departement"] == ancien
            )
            lignes = correspondance[correspondance["departement"] == nouveau]
            dico = dict(zip(lignes["commune"], lignes["code_insee"]))
            communes = soldats["commune"].apply(
                lambda v, d=dico: d.get(v)
            )
            soldats["code_insee"] = soldats["code_insee"].where(
                ~manquants, communes
            )
    return soldats


def rattacher_sans_article(
    soldats: pd.DataFrame, correspondance: pd.DataFrame
) -> pd.DataFrame:
    """Réessaie sans article les soldats non trouvés, sans ambiguïté.

    Args:
        soldats (pd.DataFrame): Fiches avec codes manquants.
        correspondance (pd.DataFrame): Table de passage des communes.

    Returns:
        pd.DataFrame: Fiches avec codes rattachés après retrait d'article.
    """
    secondaire = correspondance.copy()
    secondaire["commune"] = sans_article(secondaire["commune"])
    secondaire = secondaire.drop_duplicates(
        ["commune", "departement", "code_insee"]
    )
    secondaire = secondaire.drop_duplicates(
        ["commune", "departement"], keep=False
    )
    soldats = soldats.copy()
    manquants = soldats["code_insee"].isna()
    restants = soldats.loc[manquants, ["commune", "departement"]].copy()
    restants["commune"] = sans_article(restants["commune"])
    trouves = restants.merge(
        secondaire, on=["commune", "departement"], how="left"
    )
    soldats.loc[manquants, "code_insee"] = trouves["code_insee"].values
    return soldats


def rattacher_cassini(
    soldats: pd.DataFrame, cassini: pd.DataFrame, insee: pd.DataFrame
) -> pd.DataFrame:
    """Ajoute à chaque soldat le code INSEE actuel de sa commune.

    Args:
        soldats (pd.DataFrame): Fiches soldats à géolocaliser.
        cassini (pd.DataFrame): Table des toponymes historiques Cassini.
        insee (pd.DataFrame): Table de référence INSEE 2021.

    Returns:
        pd.DataFrame: Fiches soldats enrichies du code INSEE 2021.
    """
    correspondance = pd.concat([table_correspondance(cassini), insee])
    correspondance = correspondance.drop_duplicates(["commune", "departement"])
    soldats = soldats.merge(
        correspondance, on=["commune", "departement"], how="left"
    )
    soldats = rattacher_anciens_departements(soldats, correspondance)
    soldats = rattacher_sans_article(soldats, correspondance)
    secours = soldats["commune"].map(noms_uniques(correspondance))
    soldats["code_insee"] = soldats["code_insee"].fillna(secours)
    soldats["departement"] = departement_du_code(soldats["code_insee"]).fillna(
        soldats["departement"]
    )
    return soldats


def convertir_positions(positions: pd.Series) -> pd.DataFrame:
    """Convertit des points Lambert 93 en latitude et longitude.

    Args:
        positions (pd.Series): Chaînes géométriques 'POINT(X Y)'.

    Returns:
        pd.DataFrame: Coordonnées projetées [lat, lon] en WGS84.
    """
    coordonnees = (
        positions.str.removeprefix("POINT(")
        .str.removesuffix(")")
        .str.split(" ", expand=True)
        .astype(float)
    )
    transformateur = Transformer.from_crs(2154, 4326, always_xy=True)
    lon, lat = transformateur.transform(coordonnees[0], coordonnees[1])
    return pd.DataFrame({"lat": lat, "lon": lon}, index=positions.index)


def population_1911(cassini: pd.DataFrame) -> pd.Series:
    """Donne la population de 1911, corrigée si elle est incohérente.

    Args:
        cassini (pd.DataFrame): Table Cassini avec recensements historiques.

    Returns:
        pd.Series: Population 1911 épurée des anomalies de saisie.
    """
    pop_1906 = pd.to_numeric(cassini["pop_1906_val"])
    pop_1911 = pd.to_numeric(cassini["pop_1911_val"])
    pop_1921 = pd.to_numeric(cassini["pop_1921_val"])
    trop_haute = (pop_1911 > 2 * pop_1906) & (pop_1911 > 2 * pop_1921)
    trop_basse = (pop_1911 < pop_1906 / 2) & (pop_1911 < pop_1921 / 2)
    erreur = (trop_haute | trop_basse).fillna(False)
    return pop_1911.where(~erreur, (pop_1906 + pop_1921) // 2)


def communes_1911(cassini: pd.DataFrame) -> pd.DataFrame:
    """Donne la population de 1911 et la position de chaque commune.

    Args:
        cassini (pd.DataFrame): Table Cassini avec coordonnées et populations.

    Returns:
        pd.DataFrame: Communes consolidées avec population 1911 et position.
    """
    lieux = cassini.copy()
    lieux["pop_1911"] = population_1911(lieux).fillna(0)
    lieux["position"] = lieux["position_1999"].fillna(
        lieux["position_cassini"]
    )
    lieux = lieux.dropna(subset=["commune_mars_2021"])
    lieux = lieux.sort_values("pop_1911", ascending=False)
    communes = lieux.groupby("commune_mars_2021").agg(
        nom=("nom_1999", "first"),
        pop_1911=("pop_1911", "sum"),
        position=("position", "first"),
    )
    communes = communes[communes["pop_1911"] > 0].dropna()
    communes = communes.join(convertir_positions(communes["position"]))
    communes = communes.drop(columns="position").reset_index()
    communes = communes.rename(columns={"commune_mars_2021": "code_insee"})
    communes["departement"] = departement_du_code(communes["code_insee"])
    return communes


def nommer_communes(
    communes: pd.DataFrame, communes_insee: pd.DataFrame
) -> pd.DataFrame:
    """Donne à chaque commune son nom officiel de 2021.

    Args:
        communes (pd.DataFrame): Communes agrégées via Cassini.
        communes_insee (pd.DataFrame): Communes officielles INSEE 2021.

    Returns:
        pd.DataFrame: Communes avec toponymes officiels 2021.
    """
    actuelles = communes_insee[communes_insee["TYPECOM"] == "COM"]
    noms = actuelles.set_index("COM")["LIBELLE"]
    communes = communes.copy()
    communes["nom"] = communes["code_insee"].map(noms).fillna(communes["nom"])
    return communes


def extraire_annee(dates: pd.Series) -> pd.Series:
    """Extrait l'année d'une date AAAA-MM-JJ, vide si elle est inconnue.

    Args:
        dates (pd.Series): Dates textuelles au format ISO.

    Returns:
        pd.Series: Années numériques valides.
    """
    annees = pd.to_numeric(dates.str[:4])
    return annees.where(annees > 0)


def ajouter_mois_deces(soldats: pd.DataFrame) -> pd.DataFrame:
    """Ajoute le mois de décès (1 à 12), vide si la date est incomplète
    (« 1916-00-00 ») ou si l'année de décès est hors de la guerre.

    Args:
        soldats (pd.DataFrame): Fiches soldats.

    Returns:
        pd.DataFrame: Fiches avec colonne 'mois_deces' numérique.
    """
    soldats = soldats.copy()
    # La date est écrite AAAA-MM-JJ : le mois est aux caractères 5 et 6
    mois = pd.to_numeric(soldats["deces_jour_mois_annee"].str[5:7])
    mois_valide = (mois >= 1) & (mois <= 12) & soldats["annee_deces"].notna()
    soldats["mois_deces"] = mois.where(mois_valide)
    return soldats


def ajouter_lieu_deces(soldats: pd.DataFrame) -> pd.DataFrame:
    """Ajoute le département et le pays de décès.

    Args:
        soldats (pd.DataFrame): Fiches soldats.

    Returns:
        pd.DataFrame: Fiches munies de département_deces et pays_deces.
    """
    soldats = soldats.copy()
    departement = code_departement(soldats["id_deces_departement_intitule"])
    valide = departement.str.fullmatch(r"\d{1,3}|2[AB]").fillna(False)
    soldats["departement_deces"] = departement.where(valide)
    pays = soldats["id_deces_pays_intitule"]
    soldats["pays_deces"] = pays.where(
        soldats["departement_deces"].isna(), "France"
    )
    return soldats


def ajouter_age(soldats: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les années de naissance et de décès, et l'âge au décès.

    Args:
        soldats (pd.DataFrame): Fiches soldats.

    Returns:
        pd.DataFrame: Fiches avec âges et années de naissance/décès.
    """
    soldats = soldats.copy()
    annee_naissance = extraire_annee(soldats["naissance_jour_mois_annee"])
    masque_naissance = (
        annee_naissance >= config.ANNEE_DEBUT - config.AGE_MAX
    ) & (annee_naissance <= config.ANNEE_FIN - config.AGE_MIN)
    soldats["annee_naissance"] = annee_naissance.where(masque_naissance)
    annee_deces = extraire_annee(soldats["deces_jour_mois_annee"])
    masque_deces = (annee_deces >= config.ANNEE_DEBUT) & (
        annee_deces <= config.ANNEE_FIN
    )
    soldats["annee_deces"] = annee_deces.where(masque_deces)
    age = soldats["annee_deces"] - soldats["annee_naissance"]
    masque_age = (age >= config.AGE_MIN) & (age <= config.AGE_MAX)
    soldats["age"] = age.where(masque_age)
    return soldats


def agreger_communes(
    soldats: pd.DataFrame, communes: pd.DataFrame
) -> pd.DataFrame:
    """Compte les morts par commune et calcule le taux pour 1000 habitants.

    Marque l'Alsace-Moselle (67, 68, 57) comme annexée en 1914 pour
    permettre son exclusion dans les analyses statistiques (armée allemande).

    Args:
        soldats (pd.DataFrame): Base nettoyée des soldats Morts pour la France.
        communes (pd.DataFrame): Base des communes métropolitaines.

    Returns:
        pd.DataFrame: Communes consolidées prêtes pour la cartographie.
    """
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
    """Écrit chaque DataFrame dans une table de la base SQLite.

    Args:
        tables (dict[str, pd.DataFrame]): Dictionnaire {nom_table: donnees}.
        url (str): Adresse de connexion SQLAlchemy vers la base.

    Returns:
        None: Aucune valeur renvoyée.
    """
    try:
        engine = create_engine(url)
        with engine.begin() as connexion:
            for nom, table in tables.items():
                table.to_sql(nom, connexion, if_exists="replace", index=False)
        engine.dispose()
    except Exception as erreur:
        afficher_etape(
            f"Erreur lors de l'enregistrement des tables : {erreur}"
        )
        raise


def clean_data() -> None:
    """Nettoie les données brutes et remplit la base SQLite.

    Returns:
        None: Aucune valeur renvoyée.
    """
    afficher_etape("Nettoyage des données")
    debut = perf_counter()
    afficher_etape("[1/6] Lecture des fiches Mémoire des hommes")
    soldats = filtrer_soldats(
        lire_dossier_mpf(config.MPF_DIR, config.MPF_COLUMNS)
    )
    afficher_etape("[2/6] Complétion avec les annotations")
    annotations = lire_dossier_mpf(
        config.ANNOTATIONS_DIR, config.ANNOTATIONS_COLUMNS
    )
    soldats = completer_soldats(soldats, annotations)
    soldats = ajouter_cles(soldats)
    afficher_etape("[3/6] Rattachement des soldats aux communes")
    communes_insee = pd.read_csv(config.INSEE_COMMUNES, dtype=pd.StringDtype())
    insee = table_insee(
        communes_insee,
        pd.read_csv(config.INSEE_MOUVEMENTS, dtype=pd.StringDtype()),
    )
    cassini = completer_codes(
        pd.read_csv(
            config.CASSINI_FILE,
            usecols=config.CASSINI_COLUMNS,
            dtype=pd.StringDtype(),
        ),
        insee,
    )
    soldats = rattacher_cassini(soldats, cassini, insee)
    afficher_etape("[4/6] Populations de 1911")
    communes = nommer_communes(communes_1911(cassini), communes_insee)
    afficher_etape("[5/6] Calcul des taux")
    communes = agreger_communes(soldats, communes)
    valider_communes(communes)
    soldats = ajouter_age(soldats)
    soldats = ajouter_mois_deces(soldats)
    soldats = ajouter_lieu_deces(soldats)
    soldats = soldats.rename(columns={"id_grade_intitule": "grade"})
    afficher_etape("[6/6] Écriture de la base")
    colonnes = [
        "code_insee",
        "departement",
        "annee_naissance",
        "annee_deces",
        "mois_deces",
        "age",
        "grade",
        "departement_deces",
        "pays_deces",
    ]
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    enregistrer_tables(
        {
            config.TABLE_CLEANED: soldats[colonnes],
            config.TABLE_COMMUNES: communes,
        },
        config.DB_URL,
    )
    duree = perf_counter() - debut
    france = filtrer_communes(
        communes, [], list(config.TRANCHES_POPULATION), True
    )
    morts = separer_milliers(int(france["morts"].sum()))
    nb_communes = separer_milliers(len(france))
    afficher_etape(
        f"Nettoyage terminé en {formater_duree(duree)} s : "
        f"{morts} morts pour la France dans {nb_communes} communes "
        "(hors Alsace-Moselle)"
    )


if __name__ == "__main__":
    clean_data()
