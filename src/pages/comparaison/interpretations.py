"""Rédaction des interprétations historiques et dynamiques des graphiques."""

import sqlite3
from functools import lru_cache
from typing import Any

import pandas as pd
from dash import dcc, html
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

import config
from src.models import Commune, creer_session
from src.utils.common_functions import (
    _regression_lineaire_ols,
    morts_par_annee,
    nom_departement,
    ruralite_par_departement,
    separer_milliers,
    taux_global,
    taux_par_tranche,
)

EVENEMENTS: dict[str, str] = {
    "1914-08": "Bataille des Frontières",
    "1914-09": "Première bataille de la Marne",
    "1914-10": "Bataille de l'Yser",
    "1914-11": "Première bataille d'Ypres",
    "1914-12": "Première offensive de Champagne",
    "1915-02": "Offensive de Champagne",
    "1915-04": "Deuxième bataille d'Ypres",
    "1915-05": "Deuxième bataille d'Artois",
    "1915-09": "Offensives de Champagne et d'Artois",
    "1916-02": "Début de la bataille de Verdun",
    "1916-05": "Combats pour Douaumont",
    "1916-07": "Bataille de la Somme",
    "1916-10": "Reprise de Douaumont",
    "1916-12": "Fin de la bataille de Verdun",
    "1917-04": "Offensive du Chemin des Dames",
    "1917-05": "Crise des mutineries",
    "1917-08": "Bataille de Verdun (Pétain)",
    "1917-10": "Bataille de La Malmaison",
    "1918-03": "Offensive allemande Michael",
    "1918-05": "Troisième bataille de l'Aisne",
    "1918-06": "Bataille du Matz",
    "1918-07": "Seconde bataille de la Marne",
    "1918-08": "Offensive des Cent-Jours",
    "1918-09": "Rupture de la ligne Hindenburg",
    "1918-10": "Poussée générale alliée",
    "1918-11": "Armistice du 11 novembre",
    "1919-06": "Traité de Versailles",
}


@lru_cache(maxsize=1)
def compter_morts_1914_aout_dec() -> int:
    """Compte les soldats morts d'août à décembre 1914 dans la base.

    Returns:
        int: Nombre de soldats décédés entre août et décembre 1914.
    """
    if not config.DB_PATH.exists():
        return 284_952
    conn = sqlite3.connect(config.DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT COUNT(*) FROM cleaned s "
            "JOIN communes c ON s.code_insee = c.code_insee "
            "WHERE c.annexee_1914 = 0 "
            "AND s.annee_deces = 1914 "
            "AND s.mois_deces >= 8"
        )
        lignes = cursor.fetchall()
    except sqlite3.Error:
        lignes = []
    conn.close()
    if lignes and lignes[0] and lignes[0][0]:
        return int(lignes[0][0])
    return 284_952


def texte_annees_fixe() -> str:
    """Génère le texte explicatif pour le graphique des années.

    Returns:
        str: Texte d'observation historique pour les années de guerre.
    """
    morts = compter_morts_1914_aout_dec()
    return (
        f"En cinq mois, d'août à décembre 1914, la France perd "
        f"{separer_milliers(morts)} soldats lors des premiers "
        "combats et de la bataille de la Marne. L'année 1915 est la plus "
        "meurtrière en volume avec les offensives d'Artois et de Champagne, "
        "suivie par 1916 avec les batailles d'usure de Verdun et de la Somme. "
        "Après un répit en 1917, les pertes remontent au printemps 1918 "
        "jusqu'à l'Armistice de novembre."
    )


TEXTE_CARTE_FIXE = (
    "Les taux les plus élevés se trouvent dans l'Ouest (Bretagne, Mayenne) "
    "et le Massif central et ses bordures (Lozère, Ardèche), tandis que "
    "l'agglomération parisienne (75, 92, 93, 94) et le littoral "
    "méditerranéen enregistrent des pertes moindres. La ruralité explique "
    "une grande partie de ces disparités (corrélation de 0,65 avec la part "
    "de population rurale), sans tout résumer. L'infanterie, la plus "
    "exposée, a surtout recruté parmi les paysans, alors que des ouvriers "
    "d'usine étaient affectés à l'arrière pour l'effort de guerre."
)

TEXTE_HISTOGRAMME_FIXE = (
    "La distribution des communes est asymétrique : le pic se situe autour "
    "de 3,50 %, au-dessus de la moyenne nationale de 3,03 %. Cet écart "
    "vient du grand nombre de petites communes rurales, plus touchées "
    "que les villes. Au-delà de 8 %, on compte 362 communes où l'effet "
    "des petits effectifs joue à plein : dans un village de 100 habitants, "
    "quelques décès suffisent à faire grimper le taux."
)

TEXTE_BARRES_FIXE = (
    "Le taux décroît régulièrement de près de 3,90 % dans les communes de "
    "moins de 500 habitants à environ 2,00 % dans les villes de plus de "
    "10 000 habitants. Deux réalités l'expliquent : les jeunes ruraux "
    "formaient le gros de l'infanterie, tandis que des ouvriers restaient "
    "à l'arrière dans les usines. S'y ajoute un effet de méthode : on "
    "compte les soldats dans leur commune de naissance mais on rapporte "
    "à la population de 1911, ce qui accentue l'écart."
)

TEXTE_RURALITE_FIXE = (
    "En 1911, le seuil statistique de la ruralité est fixé à moins de "
    "2 000 habitants par commune. Une nette corrélation positive (r = +0,65) "
    "montre que le tribut est d'autant plus lourd que le département est "
    "rural. Les départements ruraux comme la Lozère (48) à 5,05 % ou la "
    "Creuse (23) à 3,62 % dépassent 3,50 %, alors que la Seine (75) à "
    "2,14 %, le Rhône (69) à 2,03 %, les Bouches-du-Rhône (13) à 1,63 % "
    "ou la petite couronne (1,29 % à 1,56 %) restent proches ou sous "
    "les 2,00 %. La ruralité n'explique pas chaque écart, mais elle "
    "forme la tendance dominante."
)


def chiffre(valeur: Any) -> html.Strong:
    """Met en valeur un nombre clé en garance et gras sans colorer la phrase.

    Args:
        valeur (Any): Nombre ou texte à afficher en valeur clé.

    Returns:
        html.Strong: Balise stylisée pour le chiffre.
    """
    return html.Strong(
        str(valeur),
        className="chiffre-cle",
        style={"color": "#a3201d", "fontWeight": "bold"},
    )


def formater_taux(valeur: float) -> str:
    """Formate un taux décimal avec une virgule et une décimale.

    Args:
        valeur (float): Nombre décimal à formater.

    Returns:
        str: Valeur formatée avec une décimale et virgule.
    """
    return ",".join(f"{valeur:.1f}".split("."))


def formater_pourcentage(taux_pour_mille: float) -> str:
    """Convertit un taux pour mille en pourcentage formaté avec virgule.

    Args:
        taux_pour_mille (float): Taux exprimé pour 1 000 habitants.

    Returns:
        str: Pourcentage formaté avec deux décimales et espace insécable.
    """
    texte = f"{taux_pour_mille / 10:.2f}"
    return ",".join(texte.split(".")) + " %"


def creer_observation(
    texte_fixe: str,
    identifiant_dynamique: str,
    texte_dynamique_initial: Any = "",
) -> html.Div:
    """Crée un encadré d'observation associant texte fixe et phrase dynamique.

    Args:
        texte_fixe (str): Explication historique ou méthodologique fixe.
        identifiant_dynamique (str): Identifiant Dash du paragraphe dynamique.
        texte_dynamique_initial (Any): Éléments initiaux affichés par défaut.

    Returns:
        html.Div: Conteneur stylisé pour le bloc d'observation.
    """
    return html.Div(
        [
            html.H3("Ce qu'on observe"),
            html.P(texte_fixe),
            html.P(
                texte_dynamique_initial,
                id=identifiant_dynamique,
                className="texte-dynamique",
            ),
        ],
        className="observation",
    )


def _rang_departement(
    departement: str, reference: pd.DataFrame | None
) -> list[Any]:
    """Calcule la mention du rang national pour un département donné.

    Args:
        departement (str): Code du département sélectionné.
        reference (pd.DataFrame | None): Table des communes pour repère.

    Returns:
        list[Any]: Éléments textuels formatés avec rang national.
    """
    if reference is None or reference.empty:
        return []
    tot_ref = reference.groupby("departement")[["morts", "pop_1911"]].sum()
    tot_ref["taux"] = 1000 * tot_ref["morts"] / tot_ref["pop_1911"]
    if departement not in tot_ref.index:
        return []
    taux_dep = float(pd.to_numeric(tot_ref.loc[departement, "taux"]))
    rang = int((tot_ref["taux"] > taux_dep).sum()) + 1
    return [
        " Ce département est classé ",
        chiffre(f"{rang}e"),
        f" sur {len(tot_ref)}.",
    ]


def _commune_la_plus_touchee(communes: pd.DataFrame) -> list[Any]:
    """Identifie la commune avec le taux le plus élevé dans la sélection.

    Args:
        communes (pd.DataFrame): Communes sélectionnées.

    Returns:
        list[Any]: Éléments textuels mentionnant la commune record.
    """
    if "nom" not in communes.columns or communes.empty:
        return []
    commune_max = communes.sort_values("taux", ascending=False).iloc[0]
    code = str(commune_max["code_insee"])
    commune_orm = None
    try:
        session = creer_session(config.DB_URL)
        commune_orm = session.query(Commune).filter_by(code_insee=code).first()
        engine = session.get_bind()
        session.close()
        if isinstance(engine, Engine):
            engine.dispose()
    except (SQLAlchemyError, OSError):
        commune_orm = None
    nom = commune_orm.nom if commune_orm else str(commune_max["nom"])
    taux_val = (
        float(commune_orm.taux) if commune_orm else float(commune_max["taux"])
    )
    p_c = formater_pourcentage(taux_val)
    return [
        " Commune la plus touchée : ",
        nom,
        ", avec ",
        chiffre(p_c),
        " de pertes.",
    ]


def _carte_departements(
    communes: pd.DataFrame,
    taux_national: float,
    departements: list[str],
    communes_reference: pd.DataFrame | None,
) -> list[Any]:
    """Rédige l'observation pour une sélection de départements.

    Args:
        communes (pd.DataFrame): Communes filtrées.
        taux_national (float): Taux moyen national de référence.
        departements (list[str]): Liste des départements sélectionnés.
        communes_reference (pd.DataFrame | None): Communes de repère.

    Returns:
        list[Any]: Éléments HTML Dash pour l'observation de la carte.
    """
    taux_sel = taux_global(communes)
    p_sel = formater_pourcentage(taux_sel)
    diff = taux_sel - taux_national
    diff_val = abs(diff) / 10.0
    pts_str = ",".join(f"{diff_val:.2f}".split("."))
    suffixe_pts = (
        "points de pourcentage"
        if diff_val >= 2.0
        else "point de pourcentage"
    )
    sens = "de plus" if diff >= 0 else "de moins"
    elements: list[Any] = [
        chiffre(p_sel),
        " de la population de 1911, soit ",
        chiffre(f"{pts_str} {suffixe_pts}"),
        f" {sens} que la moyenne nationale.",
    ]
    if len(departements) == 1:
        elements.extend(_rang_departement(departements[0], communes_reference))
    elements.extend(_commune_la_plus_touchee(communes))
    return elements


def _carte_france(communes: pd.DataFrame) -> list[Any] | str:
    """Rédige les taux extrêmes quand aucun département n'est filtré.

    Args:
        communes (pd.DataFrame): Ensemble des communes nationales.

    Returns:
        list[Any] | str: Éléments textuels listant les départements extrêmes.
    """
    totaux = communes.groupby("departement")[["morts", "pop_1911"]].sum()
    taux_dep = (1000 * totaux["morts"] / totaux["pop_1911"]).sort_values(
        ascending=False
    )
    if taux_dep.empty:
        return "Aucun département disponible."

    nb_top = min(3, len(taux_dep))
    top_el: list[Any] = []
    for dep, val in taux_dep.head(nb_top).items():
        if top_el:
            top_el.append(", ")
        p_val = formater_pourcentage(float(val))
        top_el.extend(
            [
                nom_departement(str(dep)),
                " : ",
                chiffre(p_val),
            ]
        )

    bot_el: list[Any] = []
    for dep, val in taux_dep.tail(nb_top).items():
        if bot_el:
            bot_el.append(", ")
        p_val = formater_pourcentage(float(val))
        bot_el.extend(
            [
                nom_departement(str(dep)),
                " : ",
                chiffre(p_val),
            ]
        )

    return [
        "Taux les plus élevés : ",
        *top_el,
        ". Taux les plus faibles : ",
        *bot_el,
        ".",
    ]


def interpreter_carte(
    communes: pd.DataFrame,
    taux_national: float,
    departements: list[str],
    communes_reference: pd.DataFrame | None = None,
) -> list[Any] | str:
    """Rédige l'observation dynamique associée à la carte folium.

    Args:
        communes (pd.DataFrame): Communes sélectionnées par les filtres.
        taux_national (float): Taux de référence national pour la comparaison.
        departements (list[str]): Départements choisis dans le filtre.
        communes_reference (pd.DataFrame | None): Communes globales
            de référence pour le calcul du rang départemental.

    Returns:
        list[Any] | str: Éléments Dash mettant en valeur les chiffres clés.
    """
    if communes.empty:
        return "Aucune commune sélectionnée."
    if departements:
        return _carte_departements(
            communes, taux_national, departements, communes_reference
        )
    return _carte_france(communes)


def interpreter_histogramme(
    communes: pd.DataFrame,
    taux_national: float,
) -> list[Any] | str:
    """Rédige l'observation dynamique de la distribution des taux communaux.

    Args:
        communes (pd.DataFrame): Communes actuellement filtrées.
        taux_national (float): Taux national de référence.

    Returns:
        list[Any] | str: Texte avec chiffres clés mis en valeur.
    """
    if communes.empty:
        return "Aucune commune sélectionnée."

    mediane = float(communes["taux"].median())
    moy_ponderee = taux_global(communes)
    part = float(100 * (communes["taux"] > taux_national).mean())
    nb_extr = int((communes["taux"] > 80).sum())
    p_mediane = formater_pourcentage(mediane)
    p_ponderee = formater_pourcentage(moy_ponderee)

    return [
        "Médiane de la sélection : ",
        chiffre(p_mediane),
        " (taux moyen pondéré : ",
        chiffre(p_ponderee),
        "). ",
        chiffre(formater_taux(part)),
        " % des communes sont au-dessus du taux national, et ",
        chiffre(separer_milliers(nb_extr)),
        " communes ont un taux supérieur à 8 %.",
    ]


def interpreter_barres_tranches(communes: pd.DataFrame) -> list[Any] | str:
    """Calcule l'écart entre petites et grandes communes pour la sélection.

    Args:
        communes (pd.DataFrame): Communes analysées (toutes tailles incluses).

    Returns:
        list[Any] | str: Éléments Dash avec chiffres clés mis en valeur.
    """
    if communes.empty:
        return "Aucune commune sélectionnée."

    tranches = taux_par_tranche(communes)
    t_petite = float(tranches.iloc[0]["taux"])
    t_grande = float(tranches.iloc[-1]["taux"])
    libelle_petite = str(tranches.iloc[0]["tranche"])
    libelle_grande = str(tranches.iloc[-1]["tranche"])
    diff_ecart = abs(t_petite - t_grande) / 10.0

    com_petite = int(tranches.iloc[0]["communes"])
    pop_petite = int(tranches.iloc[0]["habitants"])
    com_grande = int(tranches.iloc[-1]["communes"])
    pop_grande = int(tranches.iloc[-1]["habitants"])

    phrase_ratio: list[Any] = []
    if t_grande > 0:
        ratio_val = t_petite / t_grande
        phrase_ratio = [
            " Les villages ont un taux ",
            chiffre(",".join(f"{ratio_val:.1f}".split("."))),
            " fois plus élevé que les grandes villes (",
            chiffre(separer_milliers(com_petite)),
            " communes pour ",
            chiffre(separer_milliers(pop_petite)),
            " habitants contre ",
            chiffre(separer_milliers(com_grande)),
            " communes et ",
            chiffre(separer_milliers(pop_grande)),
            " habitants).",
        ]

    ecart_str = ",".join(f"{diff_ecart:.2f}".split("."))
    suffixe_ecart = (
        "points de pourcentage"
        if diff_ecart >= 2.0
        else "point de pourcentage"
    )
    return [
        f"Écart entre « {libelle_petite} » à ",
        chiffre(formater_pourcentage(t_petite)),
        f" et « {libelle_grande} » à ",
        chiffre(formater_pourcentage(t_grande)),
        " : ",
        chiffre(f"{ecart_str} {suffixe_ecart}"),
        ".",
        *phrase_ratio,
    ]


def _correlation_pearson(donnees: pd.DataFrame) -> float:
    """Calcule le coefficient de corrélation de Pearson part rurale vs taux.

    Args:
        donnees (pd.DataFrame): Données par département.

    Returns:
        float: Coefficient de corrélation r.
    """
    dx = donnees["part_rurale"] - donnees["part_rurale"].mean()
    dy = donnees["taux"] - donnees["taux"].mean()
    denom = ((dx**2).sum() * (dy**2).sum()) ** 0.5
    return float((dx * dy).sum() / denom) if denom > 0 else 0.0


def _observation_pente_ruralite(donnees: pd.DataFrame) -> list[Any]:
    """Rédige la phrase d'impact OLS de la ruralité sur les pertes.

    Args:
        donnees (pd.DataFrame): Table départementale.

    Returns:
        list[Any]: Éléments Dash décrivant la pente de régression.
    """
    rur_min = float(donnees["part_rurale"].min())
    rur_max = float(donnees["part_rurale"].max())
    if len(donnees) < 2 or rur_min == rur_max:
        return []
    pente, _ = _regression_lineaire_ols(
        donnees["part_rurale"], donnees["taux"]
    )
    hausse_10 = pente * 10.0
    h_val = hausse_10 / 10.0
    h_pts = ",".join(f"{h_val:+.2f}".split("."))
    suffixe_h = (
        "points de pourcentage"
        if abs(h_val) >= 2.0
        else "point de pourcentage"
    )
    return [
        "Chaque hausse de ",
        chiffre("10 points"),
        " de ruralité est associée à ",
        chiffre(f"{h_pts} {suffixe_h}"),
        ". ",
    ]


def _observation_extremes_ruralite(
    plus_rural: pd.Series, moins_rural: pd.Series
) -> list[Any]:
    """Rédige la comparaison des deux départements extrêmes en ruralité.

    Args:
        plus_rural (pd.Series): Données du département le plus rural.
        moins_rural (pd.Series): Données du département le moins rural.

    Returns:
        list[Any]: Éléments Dash décrivant les deux extrêmes.
    """
    dep_plus = nom_departement(str(plus_rural["departement"]))
    dep_moins = nom_departement(str(moins_rural["departement"]))
    return [
        f"Département le plus rural : {dep_plus}, rurale à ",
        chiffre(formater_taux(float(plus_rural["part_rurale"]))),
        " %, avec ",
        chiffre(formater_pourcentage(float(plus_rural["taux"]))),
        f" de pertes. Le moins rural : {dep_moins}, rural à ",
        chiffre(formater_taux(float(moins_rural["part_rurale"]))),
        " %, avec ",
        chiffre(formater_pourcentage(float(moins_rural["taux"]))),
        " de pertes.",
    ]


def interpreter_ruralite(communes: pd.DataFrame) -> list[Any] | str:
    """Rédige l'observation dynamique du lien entre ruralité et tribut.

    Args:
        communes (pd.DataFrame): Communes sélectionnées (toutes tailles).

    Returns:
        list[Any] | str: Éléments Dash avec chiffres clés mis en valeur.
    """
    if communes.empty:
        return "Aucune commune sélectionnée."

    donnees = ruralite_par_departement(communes)
    if donnees.empty:
        return "Aucune donnée disponible."

    if len(donnees) == 1:
        dep = donnees.iloc[0]
        lib_dep = nom_departement(str(dep["departement"]))
        return [
            f"{lib_dep} : ",
            chiffre(formater_taux(float(dep["part_rurale"]))),
            " % de population rurale et ",
            chiffre(formater_pourcentage(float(dep["taux"]))),
            " de pertes.",
        ]

    corr = _correlation_pearson(donnees)
    plus_rural = donnees.sort_values("part_rurale", ascending=False).iloc[0]
    moins_rural = donnees.sort_values("part_rurale", ascending=True).iloc[0]

    return [
        "Coefficient de corrélation : r = ",
        chiffre(",".join(f"{corr:+.2f}".split("."))),
        ". ",
        *_observation_pente_ruralite(donnees),
        *_observation_extremes_ruralite(plus_rural, moins_rural),
    ]


def _cadence_mensuelle(table: pd.DataFrame) -> list[Any]:
    """Compare le rythme mensuel moyen des morts en 1914 et 1915.

    Args:
        table (pd.DataFrame): Nombre de morts par année.

    Returns:
        list[Any]: Éléments textuels comparant les rythmes mensuels.
    """
    m_1914_series = table.loc[table["annee"] == 1914, "morts"]
    m_1915_series = table.loc[table["annee"] == 1915, "morts"]
    if m_1914_series.empty or m_1915_series.empty:
        return []
    rythme_14 = int(m_1914_series.values[0]) / 5.0
    rythme_15 = int(m_1915_series.values[0]) / 12.0
    r14_str = (
        formater_taux(rythme_14)
        if rythme_14 < 10
        else separer_milliers(round(rythme_14))
    )
    r15_str = (
        formater_taux(rythme_15)
        if rythme_15 < 10
        else separer_milliers(round(rythme_15))
    )
    return [
        "Rythme mensuel moyen : ",
        chiffre(r14_str),
        " morts/mois en 1914 (sur 5 mois) contre ",
        chiffre(r15_str),
        " en 1915. ",
    ]


def _age_median_soldats(soldats: pd.DataFrame) -> list[Any]:
    """Calcule la mention de l'âge médian au décès si la colonne existe.

    Args:
        soldats (pd.DataFrame): Fiches individuelles des soldats.

    Returns:
        list[Any]: Éléments textuels avec l'âge médian ou liste vide.
    """
    if "age" not in soldats.columns:
        return []
    ages = soldats["age"].dropna()
    if ages.empty:
        return []
    age_med = float(ages.median())
    return [
        "Âge médian au décès : ",
        chiffre(f"{age_med:.0f} ans"),
        ".",
    ]


def interpreter_morts_par_annee(soldats: pd.DataFrame) -> list[Any] | str:
    """Identifie l'année record, la cadence des décès et l'âge médian.

    Args:
        soldats (pd.DataFrame): Données individuelles des soldats filtrés.

    Returns:
        list[Any] | str: Éléments Dash avec chiffres clés mis en valeur.
    """
    if soldats.empty:
        return "Aucun soldat dans la sélection."

    table = morts_par_annee(soldats)
    total = len(soldats)
    somme = int(table["morts"].sum())
    sans_date = total - somme

    if somme == 0:
        return [
            "Aucune année de décès connue pour les ",
            chiffre(separer_milliers(total)),
            " soldats de la sélection.",
        ]

    ligne_max = table.sort_values("morts", ascending=False).iloc[0]
    annee = int(ligne_max["annee"])
    morts_annee = int(ligne_max["morts"])
    part = 100.0 * morts_annee / total if total > 0 else 0.0

    elements: list[Any] = [
        "Année la plus meurtrière : ",
        chiffre(str(annee)),
        " avec ",
        chiffre(separer_milliers(morts_annee)),
        " morts (",
        chiffre(formater_taux(part)),
        " % du total). ",
        chiffre(separer_milliers(sans_date)),
        " soldats sans année connue. ",
    ]
    elements.extend(_cadence_mensuelle(table))
    elements.extend(_age_median_soldats(soldats))
    return elements


def creer_resume_executif() -> html.Div:
    """Crée le bloc de synthèse transversale « En résumé » en bas de page.

    Returns:
        html.Div: Conteneur stylisé présentant la synthèse des 5 graphiques.
    """
    return html.Div(
        [
            html.H3("En résumé"),
            html.P(
                [
                    (
                        "Le tribut humain de la Grande Guerre est lourd et "
                        "très inégal selon les territoires. La part de "
                        "population rurale constitue le premier facteur "
                        "d'écart : l'infanterie a surtout puisé dans les "
                        "campagnes, alors que des ouvriers étaient maintenus "
                        "à l'arrière pour l'effort de guerre. Les années 1914 "
                        "et 1915 concentrent la majorité des pertes dès les "
                        "premières semaines de combat. Dans les petits "
                        "villages, la perte de quelques soldats a pesé "
                        "durablement sur la population locale. Pour "
                        "approfondir la démarche, les sources et les limites "
                        "de méthode (commune de naissance plutôt que "
                        "résidence en 1911), consultez la page "
                    ),
                    dcc.Link("À propos", href="/about"),
                    ".",
                ]
            ),
        ],
        id="en-resume",
        className="en-resume",
    )
