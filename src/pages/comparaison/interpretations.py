"""Rédaction des interprétations historiques et dynamiques des graphiques."""

from typing import Any

import numpy as np
import pandas as pd
from dash import dcc, html

from src.utils.common_functions import (
    morts_par_annee,
    ruralite_par_departement,
    taux_global,
    taux_par_tranche,
)

TEXTE_CARTE_FIXE = (
    "Les taux de mortalité les plus élevés se concentrent dans l'Ouest "
    "(Bretagne, Mayenne, Vendée) et le Massif central (Lozère, Creuse, "
    "Ardèche), tandis que le Bassin parisien, le littoral méditerranéen et "
    "le couloir rhodanien affichent des pertes moindres. Cette disparité "
    "géographique n'est pas une question de région mais de structure "
    "socio-démographique : l'infanterie, arme de première ligne la plus "
    "décimée, a été massivement recrutée parmi la paysannerie rurale, alors "
    "que les ouvriers urbains qualifiés étaient souvent maintenus à l'arrière "
    "pour l'effort de guerre. Comme l'illustre le nuage « Ruralité et "
    "tribut », la surmortalité d'un département découle avant tout de sa "
    "part de population rurale."
)

TEXTE_HISTOGRAMME_FIXE = (
    "La distribution des taux communaux est asymétrique à droite : le pic "
    "modal se situe vers 35 morts pour 1 000 habitants, nettement au-dessus "
    "du taux national moyen (environ 30,3). Cette divergence s'explique par "
    "le nombre considérable de petites communes rurales qui subissent des "
    "taux plus élevés que les grandes agglomérations. La longue traîne "
    "s'étirant au-delà de 80 découle de la loi des petits nombres : dans un "
    "village de 50 ou 100 habitants, la disparition tragique de quelques "
    "soldats suffit à propulser le taux à des sommets statistiques. Le "
    "graphique en barres par taille confirme cette décroissance systématique."
)

TEXTE_BARRES_FIXE = (
    "Le tribut décroît de manière continue des villages aux métropoles, "
    "passant de près de 39 ‰ dans les communes de moins de 500 habitants à "
    "20 ‰ dans les villes de plus de 10 000 habitants. Trois facteurs "
    "expliquent ce gradient : d'abord, les jeunes ruraux ont été massivement "
    "versés dans l'infanterie, corps d'armée qui subit plus de 80 % des "
    "pertes ; ensuite, les ouvriers urbains ont été mobilisés en usines "
    "d'armement ou aux chemins de fer comme affectés spéciaux ; enfin, un "
    "biais de méthode accentue l'écart, les soldats étant comptés dans leur "
    "commune de naissance alors que le recensement de 1911 mesure les "
    "résidents (exode rural). La carte et le nuage « Ruralité » corroborent "
    "ce phénomène."
)

TEXTE_RURALITE_FIXE = (
    "L'espace rural est défini selon le seuil statistique historique de "
    "1911 : moins de 2 000 habitants par commune. Une corrélation positive "
    "marquée (r ≈ +0,65) confirme statistiquement que le tribut est d'abord "
    "rural. Les départements très ruraux (Lozère, Creuse, Mayenne) dépassent "
    "souvent 35 à 40 ‰, contre moins de 20 ‰ pour les départements urbains "
    "(Seine, Rhône, Bouches-du-Rhône). Des nuances existent toutefois : "
    "certains départements agricoles du Sud-Ouest ont été moins touchés du "
    "fait d'une natalité plus basse avant-guerre (classes creuses), et "
    "d'autres ont conservé des ouvriers dans des poudreries ou arsenaux "
    "locaux. Ce nuage éclaire les écarts du graphique par taille de commune."
)

TEXTE_ANNEES_FIXE = (
    "La chronologie des pertes éclaire l'évolution militaire du conflit. "
    "1914 est une hécatombe fulgurante : en seulement cinq mois, la France "
    "perd plus de 300 000 soldats (dont 27 000 le seul 22 août 1914 lors de "
    "la bataille des Frontières), en raison de la doctrine de l'offensive à "
    "outrance et des pantalons garance. 1915 est l'année la plus meurtrière "
    "en volume annuel en raison des offensives d'Artois et de Champagne. "
    "1916 concentre les pertes sur les batailles d'usure de Verdun et de la "
    "Somme. 1917 marque un répit relatif après les mutineries, Pétain "
    "attendant les chars et l'armée américaine. 1918 renoue avec de lourdes "
    "pertes lors des assauts du printemps et des contre-offensives. Enfin, "
    "1919 enregistre les décès des suites de blessures ou de maladies. Cette "
    "courbe dialogue avec l'animation temporelle de la carte."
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
    """Calcule la mention du rang national pour un département donné."""
    if reference is None:
        return []
    tot_ref = reference.groupby("departement")[["morts", "pop_1911"]].sum()
    taux_tous = 1000 * tot_ref["morts"] / tot_ref["pop_1911"]
    if departement not in taux_tous.index:
        return []
    val_cible = float(taux_tous[departement])
    rang = int((taux_tous > val_cible).sum() + 1)
    return [
        " Ce département est classé ",
        chiffre(f"{rang}e"),
        f" sur {len(taux_tous)}.",
    ]


def _commune_la_plus_touchee(communes: pd.DataFrame) -> list[Any]:
    """Identifie la commune avec le taux le plus élevé dans la sélection."""
    if "nom" not in communes.columns or communes.empty:
        return []
    commune_max = communes.sort_values("taux", ascending=False).iloc[0]
    t_c = formater_taux(float(commune_max["taux"]))
    return [
        " Commune la plus touchée : ",
        str(commune_max["nom"]),
        " (",
        chiffre(t_c),
        " pour 1 000 hab.).",
    ]


def _carte_departements(
    communes: pd.DataFrame,
    taux_national: float,
    departements: list[str],
    communes_reference: pd.DataFrame | None,
) -> list[Any]:
    """Rédige l'observation pour une sélection de départements."""
    taux_sel = taux_global(communes)
    diff = taux_sel - taux_national
    sens = "de plus" if diff >= 0 else "de moins"
    elements: list[Any] = [
        chiffre(formater_taux(taux_sel)),
        " morts pour 1 000 habitants, soit ",
        chiffre(formater_taux(abs(diff))),
        f" {sens} que la moyenne nationale.",
    ]
    if len(departements) == 1:
        elements.extend(_rang_departement(departements[0], communes_reference))
    elements.extend(_commune_la_plus_touchee(communes))
    return elements


def _carte_france(communes: pd.DataFrame) -> list[Any] | str:
    """Rédige les taux extrêmes quand aucun département n'est filtré."""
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
        top_el.extend(
            [str(dep), " (", chiffre(formater_taux(float(val))), ")"]
        )

    bot_el: list[Any] = []
    for dep, val in taux_dep.tail(nb_top).items():
        if bot_el:
            bot_el.append(", ")
        bot_el.extend(
            [str(dep), " (", chiffre(formater_taux(float(val))), ")"]
        )

    return [
        "Taux les plus élevés : départements ",
        *top_el,
        ". Taux les plus faibles : départements ",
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

    return [
        "Médiane de la sélection : ",
        chiffre(formater_taux(mediane)),
        " morts pour 1 000 habitants (taux moyen pondéré : ",
        chiffre(formater_taux(moy_ponderee)),
        "). ",
        chiffre(formater_taux(part)),
        " % des communes sont au-dessus du taux national, et ",
        chiffre(separer_milliers(nb_extr)),
        " communes ont un taux supérieur à 80.",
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
    ecart = abs(t_petite - t_grande)

    ratio = t_petite / t_grande if t_grande > 0 else 0.0
    com_petite = int(tranches.iloc[0]["communes"])
    pop_petite = int(tranches.iloc[0]["habitants"])
    com_grande = int(tranches.iloc[-1]["communes"])
    pop_grande = int(tranches.iloc[-1]["habitants"])

    phrase_ratio: list[Any] = []
    if t_grande > 0:
        phrase_ratio = [
            " Les villages ont un taux ",
            chiffre(f"{ratio:.1f}".replace(".", ",")),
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

    return [
        f"Écart entre « {libelle_petite} » (",
        chiffre(formater_taux(t_petite)),
        f") et « {libelle_grande} » (",
        chiffre(formater_taux(t_grande)),
        ") : ",
        chiffre(formater_taux(ecart)),
        " points.",
        *phrase_ratio,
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
        return [
            f"Département {dep['departement']} : ",
            chiffre(formater_taux(float(dep["part_rurale"]))),
            " % de population rurale et ",
            chiffre(formater_taux(float(dep["taux"]))),
            " morts pour 1 000 habitants.",
        ]

    corr = float(donnees["part_rurale"].corr(donnees["taux"]))
    corr_str = f"{corr:+.2f}".replace(".", ",")

    plus_rural = donnees.sort_values("part_rurale", ascending=False).iloc[0]
    moins_rural = donnees.sort_values("part_rurale", ascending=True).iloc[0]

    elements: list[Any] = [
        "Coefficient de corrélation : r = ",
        chiffre(corr_str),
        ". ",
    ]

    x_vals = donnees["part_rurale"].to_numpy(dtype=float)
    y_vals = donnees["taux"].to_numpy(dtype=float)
    x_min, x_max = float(np.min(x_vals)), float(np.max(x_vals))
    if len(donnees) >= 2 and x_min != x_max:
        pente, _ = np.polyfit(x_vals, y_vals, 1)
        hausse_10 = pente * 10.0
        elements.extend(
            [
                "Chaque hausse de ",
                chiffre("10 points"),
                " de ruralité est associée à ",
                chiffre(f"{hausse_10:+.1f}".replace(".", ",")),
                " morts pour 1 000 habitants. ",
            ]
        )

    elements.extend(
        [
            f"Département le plus rural : {plus_rural['departement']} (",
            chiffre(formater_taux(float(plus_rural["part_rurale"]))),
            " % rural, taux ",
            chiffre(formater_taux(float(plus_rural["taux"]))),
            f"). Le moins rural : {moins_rural['departement']} (",
            chiffre(formater_taux(float(moins_rural["part_rurale"]))),
            " % rural, taux ",
            chiffre(formater_taux(float(moins_rural["taux"]))),
            ").",
        ]
    )
    return elements


def _cadence_mensuelle(table: pd.DataFrame) -> list[Any]:
    """Compare le rythme mensuel moyen des morts en 1914 et 1915."""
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
    """Calcule la mention de l'âge médian au décès si la colonne existe."""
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
                        "Le tribut humain de la Grande Guerre est colossal "
                        "mais profondément inégal selon les territoires. La "
                        "part de population rurale constitue le facteur "
                        "explicatif dominant : l'infanterie de première ligne "
                        "a massivement puisé dans la paysannerie, alors que "
                        "les ouvriers qualifiés des grands centres urbains "
                        "étaient fréquemment maintenus à l'arrière pour "
                        "l'effort de guerre. L'hécatombe s'est concentrée dès "
                        "l'ouverture du conflit : 1914 et 1915 comptent la "
                        "majorité des pertes, prouvant que la violence "
                        "extrême s'est imposée dès les premières semaines de "
                        "combat. L'effet de loupe sur les petites communes "
                        "révèle la vulnérabilité démographique aiguë des "
                        "campagnes, où la perte de quelques soldats a "
                        "durablement déstabilisé le tissu villageois. Pour "
                        "approfondir la démarche, les sources et les biais "
                        "méthodologiques (commune de naissance vs résidence "
                        "en 1911), consultez la page "
                    ),
                    dcc.Link("À propos", href="/about"),
                    ".",
                ]
            ),
        ],
        id="en-resume",
        className="en-resume",
    )
