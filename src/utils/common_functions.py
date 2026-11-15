"""Fonctions communes au dashboard."""

import datetime
import gzip
import json
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import create_engine

import config

GABARIT_HEURE: str = "{0:%H:%M:%S}"


def formater_message(message: str, when: datetime.datetime) -> str:
    """Formate une ligne d'information avec son horodatage.

    Reprend le format de chaîne du cours pour afficher l'heure
    d'exécution suivie du texte de l'étape.

    Args:
        message (str): Texte de l'étape à afficher.
        when (datetime.datetime): Date et heure associées au message.

    Returns:
        str: Heure au format HH:MM:SS suivie du message.
    """
    # Le gabarit reprend le principe de formatage temporel vu dans le cours
    heure = GABARIT_HEURE.format(when)
    return f"{heure} {message}"


def afficher_etape(message: str, when: datetime.datetime | None = None) -> str:
    """Affiche un message d'étape horodaté sur la sortie standard.

    Suit le motif du cours avec when=None par défaut pour que l'heure soit
    évaluée à l'appel, et flush=True pour un affichage console immédiat.

    Args:
        message (str): Texte du message d'étape.
        when (datetime.datetime | None): Horodatage facultatif du message.

    Returns:
        str: Ligne formatée et affichée.
    """
    # L'heure courante est déterminée au moment de l'appel effectif
    if when is None:
        when = datetime.datetime.now()
    ligne = formater_message(message, when)
    # flush=True garantit la visibilité console avant les traitements lents
    print(ligne, flush=True)
    return ligne


def formater_duree(secondes: float) -> str:
    """Formate une durée en secondes avec une virgule décimale.

    Args:
        secondes (float): Durée mesurée en secondes.

    Returns:
        str: Durée arrondie au dixième avec virgule décimale.
    """
    # Remplacement du point pour respecter la convention décimale française
    return f"{secondes:.1f}".replace(".", ",")


def lire_table(nom: str, url: str = config.DB_URL) -> pd.DataFrame:
    """Lit une table de la base SQLite.

    Args:
        nom (str): Nom de la table à charger.
        url (str): Adresse de connexion SQLAlchemy vers la base.

    Returns:
        pd.DataFrame: Contenu de la table sous forme de DataFrame.
    """
    try:
        engine = create_engine(url)
        table = pd.read_sql(nom, engine)
        engine.dispose()
        return table
    except Exception as erreur:
        afficher_etape(
            f"Erreur lors de la lecture de la table {nom} : {erreur}"
        )
        raise


def tables_base(url: str = config.DB_URL) -> list[str]:
    """Donne le nom des tables d'une base de données SQLite.

    Args:
        url (str): Adresse de connexion SQLAlchemy vers la base.

    Returns:
        list[str]: Liste des noms de tables présentes dans la base.
    """
    chemin = url.replace("sqlite:///", "")
    conn = sqlite3.connect(chemin)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        lignes = cursor.fetchall()
        noms = [ligne[0] for ligne in lignes]
    except sqlite3.Error:
        noms = []
    conn.close()
    return noms


def colonnes_table(nom: str, url: str = config.DB_URL) -> list[str]:
    """Donne le nom des colonnes d'une table, vide si elle n'existe pas.

    Args:
        nom (str): Nom de la table SQL à inspecter.
        url (str): Adresse de connexion SQLAlchemy vers la base.

    Returns:
        list[str]: Noms des colonnes ou liste vide si la table est absente.
    """
    chemin = url.replace("sqlite:///", "")
    conn = sqlite3.connect(chemin)
    cursor = conn.cursor()
    try:
        cursor.execute(f"SELECT * FROM {nom} LIMIT 1")
        _ = cursor.fetchall()
        colonnes = (
            [desc[0] for desc in cursor.description]
            if cursor.description
            else []
        )
    except sqlite3.Error:
        colonnes = []
    conn.close()
    return colonnes


def base_est_intacte(url: str = config.DB_URL) -> bool:
    """Vérifie que le fichier SQLite n'est pas corrompu ni tronqué.

    Args:
        url (str): Adresse de connexion SQLAlchemy vers la base.

    Returns:
        bool: True si le contrôle d'intégrité rapide de SQLite réussit.
    """
    chemin = url.replace("sqlite:///", "")
    conn = sqlite3.connect(chemin)
    try:
        resultat = conn.execute("PRAGMA quick_check").fetchone()
        intacte = resultat is not None and resultat[0] == "ok"
    except sqlite3.Error:
        intacte = False
    conn.close()
    return intacte


def separer_milliers(nombre: int) -> str:
    """Formate un entier avec des espaces fines entre les milliers.

    Args:
        nombre (int): Nombre à formater.

    Returns:
        str: Chaîne formatée avec séparateur de milliers.
    """
    return f"{nombre:,}".replace(",", " ")


def simplifier_anneau(anneau: list[list[float]]) -> list[list[float]]:
    """Arrondit les points à 3 décimales et filtre les doublons consécutifs.

    Args:
        anneau (list[list[float]]): Liste ordonnée de coordonnées [lon, lat].

    Returns:
        list[list[float]]: Anneau aux coordonnées arrondies sans répétitions.
    """
    nouveau: list[list[float]] = []
    for pt in anneau:
        p = [round(float(pt[0]), 3), round(float(pt[1]), 3)]
        if not nouveau or p != nouveau[-1]:
            nouveau.append(p)
    if len(nouveau) >= 3 and nouveau[0] != nouveau[-1]:
        nouveau.append(list(nouveau[0]))
    if len(nouveau) < 4 <= len(anneau):
        return [[round(float(x), 3) for x in pt] for pt in anneau]
    return nouveau


def simplifier_coordonnees(geometrie: dict[str, Any]) -> dict[str, Any]:
    """Arrondit les coordonnées à 3 décimales et filtre les doublons.

    Args:
        geometrie (dict[str, Any]): Géométrie GeoJSON brute.

    Returns:
        dict[str, Any]: Géométrie GeoJSON allégée.
    """
    type_geom = geometrie.get("type")
    coords = geometrie.get("coordinates")
    if not coords or type_geom not in ("Polygon", "MultiPolygon", "Point"):
        return geometrie

    if type_geom == "Point":
        return {
            "type": "Point",
            "coordinates": [
                round(float(coords[0]), 3),
                round(float(coords[1]), 3),
            ],
        }

    if type_geom == "Polygon":
        return {
            "type": "Polygon",
            "coordinates": [simplifier_anneau(anneau) for anneau in coords],
        }

    # MultiPolygon
    return {
        "type": "MultiPolygon",
        "coordinates": [
            [simplifier_anneau(anneau) for anneau in polygone]
            for polygone in coords
        ],
    }


def lire_contours(
    chemin: Path = config.CONTOURS_FILE,
) -> dict[str, dict[str, Any]]:
    """Lit les contours des communes avec coordonnées arrondies à 3 décimales.

    Args:
        chemin (Path): Chemin vers le fichier compressé GeoJSON.

    Returns:
        dict[str, dict[str, Any]]: Contours simplifiés par code INSEE.
    """
    try:
        with gzip.open(chemin, "rt", encoding="utf8") as fichier:
            geojson = json.load(fichier)
        return {
            commune["properties"]["code"]: simplifier_coordonnees(
                commune["geometry"]
            )
            for commune in geojson["features"]
        }
    except Exception as erreur:
        afficher_etape(
            f"Erreur lors de la lecture des contours {chemin.name} : {erreur}"
        )
        raise


def _normaliser_code_departement(code: str) -> str:
    """Normalise le code département (ex. « 01 » -> « 1 », 69D/69M -> 69).

    Args:
        code (str): Code département brut issu du GeoJSON.

    Returns:
        str: Code département normalisé.
    """
    if code.startswith("0") and len(code) == 2 and code[1].isdigit():
        return code[1]
    if code in ("69D", "69M"):
        return "69"
    return code


def _fusionner_geometrie_departement(
    existante: dict[str, Any], nouvelle: dict[str, Any], code: str
) -> dict[str, Any]:
    """Fusionne deux géométries d'un département en un MultiPolygon.

    Args:
        existante (dict[str, Any]): Première géométrie enregistrée.
        nouvelle (dict[str, Any]): Seconde géométrie à agréger.
        code (str): Code normalisé du département.

    Returns:
        dict[str, Any]: Géométrie fusionnée sous forme de MultiPolygon.
    """
    c1 = (
        existante["coordinates"]
        if existante.get("type") == "MultiPolygon"
        else [existante["coordinates"]]
    )
    c2 = (
        nouvelle["coordinates"]
        if nouvelle.get("type") == "MultiPolygon"
        else [nouvelle["coordinates"]]
    )
    nom = existante.get("nom") or nouvelle.get("nom", "")
    return {
        "type": "MultiPolygon",
        "coordinates": c1 + c2,
        "nom": "Rhône" if code == "69" else nom,
    }


def lire_contours_departements(
    chemin: Path = config.CONTOURS_DEPARTEMENTS_FILE,
) -> dict[str, dict[str, Any]]:
    """Lit les contours des départements avec coordonnées à 3 décimales.

    Normalise les codes départements (retrait du zéro initial) et fusionne
    les composantes du Rhône (69D et 69M) en un MultiPolygon unifié (code 69).

    Args:
        chemin (Path): Chemin vers le GeoJSON compressé des départements.

    Returns:
        dict[str, dict[str, Any]]: Contours par code département.
    """
    with gzip.open(chemin, "rt", encoding="utf8") as fichier:
        geojson = json.load(fichier)

    contours: dict[str, dict[str, Any]] = {}
    for feature in geojson["features"]:
        code = _normaliser_code_departement(str(feature["properties"]["code"]))
        geom = simplifier_coordonnees(feature["geometry"])
        geom["nom"] = str(feature["properties"].get("nom", ""))
        if code in contours:
            contours[code] = _fusionner_geometrie_departement(
                contours[code], geom, code
            )
        else:
            contours[code] = geom

    return contours


def nom_departement(
    code: str,
    contours_departements: dict[str, dict[str, Any]] | None = None,
) -> str:
    """Donne le nom du département suivi de son code entre parenthèses.

    Args:
        code (str): Code département (ex. « 48 » ou « 1 »).
        contours_departements (dict[str, dict[str, Any]] | None): Contours.

    Returns:
        str: Libellé sous la forme « Lozère (48) ».
    """
    code_norm = code.lstrip("0") or code
    code_aff = code.zfill(2)
    contours = (
        contours_departements
        if contours_departements is not None
        else (
            lire_contours_departements()
            if config.CONTOURS_DEPARTEMENTS_FILE.exists()
            else {}
        )
    )
    info = contours.get(code_norm) or contours.get(code) or {}
    nom = info.get("nom", "")
    return f"{nom} ({code_aff})" if nom else f"Département {code_aff}"


def filtrer_communes(
    communes: pd.DataFrame,
    departements: list[str],
    tranches: list[str],
    exclure_annexees: bool,
) -> pd.DataFrame:
    """Garde les communes qui correspondent aux filtres choisis.

    Une liste vide de départements signifie « toute la France ». Les
    tranches, elles, sont toutes cochées au départ : n'en cocher aucune
    ne garde aucune commune.

    Args:
        communes (pd.DataFrame): Table des communes avec métadonnées.
        departements (list[str]): Liste des codes de départements à inclure.
        tranches (list[str]): Liste des libellés de tranches de taille.
        exclure_annexees (bool): True pour exclure l'Alsace-Moselle.

    Returns:
        pd.DataFrame: Communes filtrées selon les critères utilisateurs.
    """
    masque = pd.Series(True, index=communes.index)
    if departements:
        masque &= communes["departement"].isin(departements)
    dans_une_tranche = pd.Series(False, index=communes.index)
    for tranche in tranches:
        minimum, maximum = config.TRANCHES_POPULATION[tranche]
        dans_une_tranche |= (communes["pop_1911"] >= minimum) & (
            communes["pop_1911"] < maximum
        )
    masque &= dans_une_tranche
    if exclure_annexees:
        # L'Alsace-Moselle était allemande en 1914 : ses soldats ont
        # surtout combattu dans l'armée allemande et sont absents de la base.
        masque &= ~communes["annexee_1914"]
    return communes[masque]


def filtrer_morts(
    soldats: pd.DataFrame, communes: pd.DataFrame
) -> pd.DataFrame:
    """Garde les soldats nés dans les communes affichées.

    Les soldats suivent ainsi tous les filtres des communes, et leur
    nombre est celui du résumé.

    Args:
        soldats (pd.DataFrame): Fiches individuelles des soldats.
        communes (pd.DataFrame): Communes actuellement filtrées.

    Returns:
        pd.DataFrame: Soldats dont le code INSEE figure parmi les communes.
    """
    return soldats[soldats["code_insee"].isin(communes["code_insee"])]


def taux_global(communes: pd.DataFrame) -> float:
    """Calcule le taux de morts pour 1 000 habitants d'un groupe de communes.

    Taux pondéré par la population, et non moyenne des taux : sinon un
    hameau de 50 habitants pèserait autant que Paris.

    Args:
        communes (pd.DataFrame): Communes considérées avec morts et pop_1911.

    Returns:
        float: Taux global pondéré pour 1 000 habitants.
    """
    population = communes["pop_1911"].sum()
    if not population:
        return 0.0
    return float(1000 * communes["morts"].sum() / population)


def morts_par_annee(soldats: pd.DataFrame) -> pd.DataFrame:
    """Compte les morts de chaque année de la guerre, même sans mort.

    Args:
        soldats (pd.DataFrame): Soldats avec colonne annee_deces.

    Returns:
        pd.DataFrame: DataFrame avec colonnes annee et morts.
    """
    annees = range(config.ANNEE_DEBUT, config.ANNEE_FIN + 1)
    comptage = soldats["annee_deces"].value_counts()
    comptage = comptage.reindex(annees, fill_value=0)
    return pd.DataFrame({"annee": list(annees), "morts": comptage.values})


def taux_par_tranche(communes: pd.DataFrame) -> pd.DataFrame:
    """Calcule le taux de morts de chaque taille de commune.

    Le taux est pondéré par la population (total des morts sur total des
    habitants) : il compare des groupes de Français, pas des moyennes de
    communes.

    Args:
        communes (pd.DataFrame): Communes avec pop_1911 et morts.

    Returns:
        pd.DataFrame: Statistiques agrégées par tranche de population.
    """
    bornes = [minimum for minimum, _ in config.TRANCHES_POPULATION.values()]
    tranche = pd.cut(
        communes["pop_1911"],
        bins=[*bornes, float("inf")],
        right=False,
        labels=list(config.TRANCHES_POPULATION),
    )
    # observed=False garde les tranches vides, pour que l'axe ne change
    # pas quand un filtre retire toutes les grandes villes
    totaux = communes.groupby(tranche, observed=False).agg(
        communes=("pop_1911", "size"),
        habitants=("pop_1911", "sum"),
        morts=("morts", "sum"),
    )
    totaux["taux"] = (1000 * totaux["morts"] / totaux["habitants"]).fillna(0)
    return totaux.rename_axis("tranche").reset_index()


def liste_des_mois() -> list[str]:
    """Donne les mois de la guerre, d'août 1914 à décembre 1919.

    Returns:
        list[str]: Mois ordonnés au format « AAAA-MM ».
    """
    mois = []
    for annee in range(config.ANNEE_DEBUT, config.ANNEE_FIN + 1):
        for numero in range(1, 13):
            avant_la_guerre = (
                annee == config.ANNEE_DEBUT and numero < config.MOIS_DEBUT
            )
            if not avant_la_guerre:
                mois.append(f"{annee}-{numero:02d}")
    return mois


def morts_par_mois(
    soldats: pd.DataFrame, communes: pd.DataFrame
) -> pd.DataFrame:
    """Compte les morts de chaque département de naissance, mois par mois,
    et les rapporte à sa population de 1911 (pour 10 000 habitants).

    Chaque département a une ligne pour chaque mois, même sans mort : la
    carte animée doit montrer tous les départements à chaque image.

    Args:
        soldats (pd.DataFrame): Soldats avec deces par mois et département.
        communes (pd.DataFrame): Communes sélectionnées pour la population.

    Returns:
        pd.DataFrame: Table [departement, mois, morts, taux] pour l'animation.
    """
    # Population de 1911 de chaque département, d'après les communes retenues
    population = communes.groupby("departement")["pop_1911"].sum()

    # Nombre de morts pour chaque (département, année, mois) : on compte
    # d'abord sur les nombres, bien plus vite que sur 1,2 million de textes
    groupes = soldats.groupby(["departement", "annee_deces", "mois_deces"])
    comptes: pd.DataFrame = groupes.size().reset_index(name="morts")

    # Clé « 1914-08 », calculée sur quelques milliers de lignes seulement
    annees = comptes["annee_deces"].astype(int).astype(str)
    numeros = comptes["mois_deces"].astype(int).astype(str).str.zfill(2)
    comptes["mois"] = annees + "-" + numeros
    morts = comptes.set_index(["departement", "mois"])["morts"]

    # Grille complète : tous les départements × tous les mois, 0 par défaut
    grille = pd.MultiIndex.from_product(
        [population.index, liste_des_mois()], names=["departement", "mois"]
    )
    morts = morts.reindex(grille, fill_value=0)

    tableau = morts.reset_index()
    habitants = tableau["departement"].map(population)
    tableau["taux"] = (10_000 * tableau["morts"] / habitants).fillna(0.0)
    return tableau


def ruralite_par_departement(communes: pd.DataFrame) -> pd.DataFrame:
    """Calcule pour chaque département la part de population rurale et le taux.

    Une commune est considérée rurale si sa population en 1911 est
    strictement inférieure à 2 000 habitants (seuil statistique de l'époque).

    Args:
        communes (pd.DataFrame): Communes sélectionnées avec population
            et morts.

    Returns:
        pd.DataFrame: Données par département avec part rurale et taux.
    """
    colonnes = [
        "departement",
        "pop_totale",
        "pop_rurale",
        "part_rurale",
        "morts",
        "taux",
    ]
    if communes.empty:
        return pd.DataFrame(columns=colonnes)

    totaux = communes.groupby("departement", as_index=False).agg(
        pop_totale=("pop_1911", "sum"),
        morts=("morts", "sum"),
    )
    rurales = communes[communes["pop_1911"] < 2000]
    comptes_ruraux = (
        rurales.groupby("departement")["pop_1911"]
        .sum()
        .reindex(totaux["departement"], fill_value=0)
        .values
    )
    totaux["pop_rurale"] = comptes_ruraux
    totaux["part_rurale"] = (
        100.0 * totaux["pop_rurale"] / totaux["pop_totale"]
    ).fillna(0.0)
    totaux["taux"] = (1000.0 * totaux["morts"] / totaux["pop_totale"]).fillna(
        0.0
    )
    totaux["departement"] = totaux["departement"].astype(str)
    return totaux[colonnes]


def _regression_lineaire_ols(
    x: pd.Series, y: pd.Series
) -> tuple[float, float]:
    """Calcule la pente et l'ordonnée à l'origine par les moindres carrés.

    Args:
        x (pd.Series): Variable explicative.
        y (pd.Series): Variable à expliquer.

    Returns:
        tuple[float, float]: Pente et ordonnée à l'origine (pente, intercept).
    """
    dx = x - x.mean()
    dy = y - y.mean()
    denom = (dx**2).sum()
    if denom == 0:
        return 0.0, float(y.mean())
    pente = float((dx * dy).sum() / denom)
    intercept = float(y.mean()) - pente * float(x.mean())
    return pente, intercept
