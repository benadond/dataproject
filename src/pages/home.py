"""Page d'accueil : présentation générale et chiffres clés du tribut."""

import pandas as pd
from dash import dcc, html

import config
from src.components.header import creer_header
from src.utils.common_functions import (
    filtrer_communes,
    taux_global,
)


def separer_milliers(nombre: int) -> str:
    """Formate un entier avec des espaces fines entre les milliers.

    Args:
        nombre (int): Nombre entier à formater.

    Returns:
        str: Nombre sous forme de chaîne avec séparateur de milliers.
    """
    return f"{nombre:,}".replace(",", " ")


def creer_chiffres_cles(communes: pd.DataFrame) -> html.Section:
    """Calcule et affiche les trois chiffres clés nationaux de la guerre.

    Args:
        communes (pd.DataFrame): Table des communes pour le calcul.

    Returns:
        html.Section: Section contenant les trois chiffres clés.
    """
    france = filtrer_communes(
        communes,
        departements=[],
        tranches=list(config.TRANCHES_POPULATION),
        exclure_annexees=True,
    )
    morts = int(france["morts"].sum())
    nb_communes = len(france)
    taux_str = f"{taux_global(france):.1f}".replace(".", ",")

    return html.Section(
        [
            html.Div(
                [
                    html.Div(
                        separer_milliers(morts),
                        className="valeur",
                    ),
                    html.Div(
                        "Morts pour la France rattachés à une commune",
                        className="libelle",
                    ),
                ],
                className="chiffre-cle",
            ),
            html.Div(
                [
                    html.Div(
                        separer_milliers(nb_communes),
                        className="valeur",
                    ),
                    html.Div(
                        "communes représentées",
                        className="libelle",
                    ),
                ],
                className="chiffre-cle",
            ),
            html.Div(
                [
                    html.Div(
                        taux_str,
                        className="valeur taux",
                    ),
                    html.Div(
                        "morts pour 1 000 habitants de 1911",
                        className="libelle",
                    ),
                ],
                className="chiffre-cle",
            ),
        ],
        className="chiffres-cles",
    )


def creer_page(communes: pd.DataFrame) -> html.Div:
    """Crée la page d'accueil avec son en-tête, ses repères et ses liens.

    Args:
        communes (pd.DataFrame): Données des communes passées au dashboard.

    Returns:
        html.Div: Contenu complet de la page d'accueil.
    """
    return html.Div(
        [
            creer_header(),
            html.Main(
                [
                    creer_chiffres_cles(communes),
                    html.Section(
                        [
                            html.H2("Comment on a mesuré"),
                            html.P(
                                "Chaque soldat de la base Mémoire des hommes "
                                "du ministère des Armées est rattaché à sa "
                                "commune de naissance d'après son nom et son "
                                "département. Ce nombre est ensuite rapporté "
                                "à la population de 1911 issue des travaux "
                                "de l'EHESS (des villages de Cassini aux "
                                "communes d'aujourd'hui) pour obtenir un "
                                "taux comparable de morts pour 1 000 "
                                "habitants."
                            ),
                        ],
                        className="bloc",
                    ),
                    html.Section(
                        [
                            html.H2("Ce que vous trouverez"),
                            html.P(
                                [
                                    "La page ",
                                    dcc.Link(
                                        "Comparaison",
                                        href="/comparaison",
                                    ),
                                    (
                                        " permet d'explorer les disparités "
                                        "territoriales grâce à une carte "
                                        "interactive animée mois par mois et "
                                        "trois graphiques détaillant la "
                                        "distribution des taux, l'impact "
                                        "de la taille des communes et "
                                        "l'évolution année après année. Pour "
                                        "approfondir la méthode et les "
                                        "limites des données, consultez la "
                                        "page "
                                    ),
                                    dcc.Link(
                                        "À propos",
                                        href="/about",
                                    ),
                                    ".",
                                ]
                            ),
                        ],
                        className="bloc",
                    ),
                ],
                className="contenu",
            ),
        ],
        className="page",
    )
