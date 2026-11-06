"""Rédaction des interprétations historiques et dynamiques des graphiques."""

import pandas as pd
from dash import html

from src.utils.common_functions import (
    morts_par_annee,
    ruralite_par_departement,
    taux_global,
    taux_par_tranche,
)

TEXTE_CARTE_FIXE = (
    "Les taux les plus forts sont dans les départements ruraux de l'Ouest "
    "(Mayenne, Vendée, Côtes-d'Armor) et du Massif central et de ses "
    "bordures (Lozère, Ardèche) ; les plus faibles dans les départements "
    "les plus urbains : banlieue parisienne (92, 93, 94), Provence et Côte "
    "d'Azur (13, 83, 06), Rhône, Paris. Le nuage « Ruralité et tribut » "
    "montre que c'est d'abord une question de ruralité."
)

TEXTE_HISTOGRAMME_FIXE = (
    "Le pic des communes (vers 35) est au-dessus du taux national, parce que "
    "chaque commune compte pour une barre et que les petites communes "
    "rurales, très nombreuses, ont des taux plus élevés ; la traîne à droite "
    "vient de très petites communes où quelques morts suffisent à faire un "
    "taux énorme (effet des petits nombres)."
)

TEXTE_BARRES_FIXE = (
    "De 38,9 dans les villages à 20,1 dans les villes. Deux explications : "
    "les paysans étaient surtout dans l'infanterie, et beaucoup "
    "d'ouvriers ont été rappelés dans les usines d'armement ; mais il y a "
    "un biais de méthode, car on compte les morts par commune de naissance "
    "alors que la population de 1911 compte les résidents (avec l'exode "
    "rural, un homme né au village et installé en ville est compté au "
    "village). L'écart réel est donc plus faible que l'écart affiché."
)

TEXTE_RURALITE_FIXE = (
    "Une corrélation positive nette (r ≈ +0,65) lie la ruralité d'un "
    "département à son tribut. Les départements les plus ruraux (Lozère, "
    "Creuse, Mayenne) dépassent souvent 35 à 40 morts pour 1 000 habitants, "
    "contre moins de 20 dans les plus urbanisés (Seine, Rhône, "
    "Bouches-du-Rhône). Cette fracture découle du rôle de l'infanterie, arme "
    "la plus exposée et massivement recrutée dans la paysannerie, alors que "
    "les ouvriers urbains qualifiés étaient souvent affectés spéciaux dans "
    "les usines d'armement ou les mines à l'arrière."
)

TEXTE_ANNEES_FIXE = (
    "1914 est très haut alors que la guerre n'y dure que 5 mois "
    "(août-décembre, les mois les plus meurtriers de la guerre) ; pic en "
    "1915 (offensives d'Artois et de Champagne) ; creux en 1917 "
    "(mutineries, puis stratégie plus défensive de Pétain) ; remontée en "
    "1918 (offensives allemandes du printemps puis contre-offensive "
    "alliée) ; 1919 = morts des suites de blessures ou de maladie."
)


def formater_taux(valeur: float) -> str:
    """Formate un taux décimal avec une virgule et une décimale.

    Args:
        valeur (float): Nombre décimal à formater.

    Returns:
        str: Valeur formatée avec une décimale et virgule.
    """
    return f"{valeur:.1f}".replace(".", ",")


def separer_milliers(nombre: int) -> str:
    """Formate un entier avec des espaces fines pour les milliers.

    Args:
        nombre (int): Entier à afficher.

    Returns:
        str: Entier formaté avec espace fine insécable.
    """
    return f"{nombre:,}".replace(",", " ")


def creer_observation(
    texte_fixe: str,
    identifiant_dynamique: str,
    texte_dynamique_initial: str = "",
) -> html.Div:
    """Crée un encadré d'observation associant texte fixe et phrase dynamique.

    Args:
        texte_fixe (str): Explication historique ou méthodologique fixe.
        identifiant_dynamique (str): Identifiant Dash du paragraphe dynamique.
        texte_dynamique_initial (str): Texte initial affiché par défaut.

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


def interpreter_carte(
    communes: pd.DataFrame,
    taux_national: float,
    departements: list[str],
) -> str:
    """Rédige l'observation dynamique associée à la carte folium.

    Args:
        communes (pd.DataFrame): Communes sélectionnées par les filtres.
        taux_national (float): Taux de référence national pour la comparaison.
        departements (list[str]): Départements choisis dans le filtre.

    Returns:
        str: Phrase dynamique calculée selon les filtres actifs.
    """
    if communes.empty:
        return "Aucune commune sélectionnée."

    # Lorsque l'utilisateur a choisi un ou plusieurs départements spécifiques
    if departements:
        taux_sel = taux_global(communes)
        diff = taux_sel - taux_national
        diff_str = formater_taux(abs(diff))
        sens = "de plus" if diff >= 0 else "de moins"
        return (
            f"{formater_taux(taux_sel)} morts pour 1 000 habitants, "
            f"soit {diff_str} {sens} que la moyenne nationale."
        )

    # Sans département filtré : classement des 3 plus forts et plus faibles
    totaux = communes.groupby("departement")[["morts", "pop_1911"]].sum()
    taux_dep = (1000 * totaux["morts"] / totaux["pop_1911"]).sort_values(
        ascending=False
    )

    if taux_dep.empty:
        return "Aucun département disponible."

    nb_top = min(3, len(taux_dep))
    top_el = [
        f"{dep} ({formater_taux(val)})"
        for dep, val in taux_dep.head(nb_top).items()
    ]
    bot_el = [
        f"{dep} ({formater_taux(val)})"
        for dep, val in taux_dep.tail(nb_top).items()
    ]
    return (
        f"Taux les plus élevés : départements {', '.join(top_el)}. "
        f"Taux les plus faibles : départements {', '.join(bot_el)}."
    )


def interpreter_histogramme(
    communes: pd.DataFrame,
    taux_national: float,
) -> str:
    """Rédige l'observation dynamique de la distribution des taux communaux.

    Args:
        communes (pd.DataFrame): Communes actuellement filtrées.
        taux_national (float): Taux national de référence.

    Returns:
        str: Médiane et part des communes au-dessus du taux national.
    """
    if communes.empty:
        return "Aucune commune sélectionnée."

    mediane = float(communes["taux"].median())
    part = float(100 * (communes["taux"] > taux_national).mean())
    return (
        f"Médiane de la sélection : {formater_taux(mediane)} morts pour "
        f"1 000 habitants ({formater_taux(part)} % des communes "
        "au-dessus du taux national)."
    )


def interpreter_barres_tranches(communes: pd.DataFrame) -> str:
    """Calcule l'écart entre petites et grandes communes pour la sélection.

    Args:
        communes (pd.DataFrame): Communes analysées (toutes tailles incluses).

    Returns:
        str: Écart en points entre la plus petite et la plus grande tranche.
    """
    if communes.empty:
        return "Aucune commune sélectionnée."

    tranches = taux_par_tranche(communes)
    t_petite = float(tranches.iloc[0]["taux"])
    t_grande = float(tranches.iloc[-1]["taux"])
    libelle_petite = str(tranches.iloc[0]["tranche"])
    libelle_grande = str(tranches.iloc[-1]["tranche"])
    ecart = abs(t_petite - t_grande)
    return (
        f"Écart entre « {libelle_petite} » ({formater_taux(t_petite)}) "
        f"et « {libelle_grande} » ({formater_taux(t_grande)}) : "
        f"{formater_taux(ecart)} points."
    )


def interpreter_morts_par_annee(soldats: pd.DataFrame) -> str:
    """Identifie l'année la plus meurtrière et les fiches sans date de décès.

    Args:
        soldats (pd.DataFrame): Données individuelles des soldats filtrés.

    Returns:
        str: Année record, proportion des décès et volume sans date connue.
    """
    if soldats.empty:
        return "Aucun soldat dans la sélection."

    table = morts_par_annee(soldats)
    total = len(soldats)
    somme = int(table["morts"].sum())
    sans_date = total - somme

    if somme == 0:
        return (
            f"Aucune année de décès connue pour les "
            f"{separer_milliers(total)} soldats de la sélection."
        )

    ligne_max = table.sort_values("morts", ascending=False).iloc[0]
    annee = int(ligne_max["annee"])
    morts_annee = int(ligne_max["morts"])
    part = 100 * morts_annee / total if total > 0 else 0.0

    return (
        f"Année la plus meurtrière : {annee} avec "
        f"{separer_milliers(morts_annee)} morts ({formater_taux(part)} % "
        f"du total). {separer_milliers(sans_date)} soldats sans année connue."
    )


def interpreter_ruralite(communes: pd.DataFrame) -> str:
    """Rédige l'observation dynamique du lien entre ruralité et tribut.

    Args:
        communes (pd.DataFrame): Communes sélectionnées (toutes tailles).

    Returns:
        str: Corrélation et comparaison des départements extrêmes.
    """
    if communes.empty:
        return "Aucune commune sélectionnée."

    donnees = ruralite_par_departement(communes)
    if donnees.empty:
        return "Aucune donnée disponible."

    if len(donnees) == 1:
        dep = donnees.iloc[0]
        return (
            f"Département {dep['departement']} : "
            f"{formater_taux(dep['part_rurale'])} % de population rurale et "
            f"{formater_taux(dep['taux'])} morts pour 1 000 habitants."
        )

    corr = float(donnees["part_rurale"].corr(donnees["taux"]))
    corr_str = f"{corr:+.2f}".replace(".", ",")

    plus_rural = donnees.sort_values("part_rurale", ascending=False).iloc[0]
    moins_rural = donnees.sort_values("part_rurale", ascending=True).iloc[0]

    return (
        f"Coefficient de corrélation : r = {corr_str}. "
        f"Département le plus rural : {plus_rural['departement']} "
        f"({formater_taux(plus_rural['part_rurale'])} % rural, "
        f"taux {formater_taux(plus_rural['taux'])}). "
        f"Le moins rural : {moins_rural['departement']} "
        f"({formater_taux(moins_rural['part_rurale'])} % rural, "
        f"taux {formater_taux(moins_rural['taux'])})."
    )
