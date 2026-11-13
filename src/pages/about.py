"""Page « À propos » : la méthode, les sources et les limites des données."""

from dash import html
from dash.development.base_component import Component

import config


def creer_section(titre: str, contenu: list[Component]) -> html.Section:
    """Une partie de la page, avec son titre.

    Args:
        titre (str): Titre de la section H2.
        contenu (list[Component]): Liste des composants enfants.

    Returns:
        html.Section: Section HTML stylisée.
    """
    return html.Section([html.H2(titre), *contenu], className="bloc")


def creer_page_about() -> html.Main:
    """Crée la page qui explique comment le taux est calculé et ce qu'il
    faut garder en tête pour le lire.

    Returns:
        html.Main: Contenu principal de la page À propos.
    """
    return html.Main(
        [
            creer_section(
                "Ce que mesure le dashboard",
                [
                    html.P(
                        "Pour chaque commune, on compte les « Morts pour la "
                        "France » de la Première Guerre mondiale qui y sont "
                        "nés, puis on rapporte ce nombre à sa population de "
                        "1911, le dernier recensement avant la guerre. Le "
                        "résultat est un taux de morts pour 1 000 habitants."
                    ),
                    html.P(
                        "Un taux de 30 veut dire que la commune a perdu 30 "
                        "de ses enfants pour 1 000 habitants de 1911, soit "
                        "environ 3 % de sa population."
                    ),
                ],
            ),
            creer_section(
                "D'où viennent les données",
                [
                    html.Ul(
                        [
                            html.Li(
                                "Mémoire des hommes (ministère des Armées) : "
                                "la base des Morts pour la France, complétée "
                                "par les annotations des bénévoles."
                            ),
                            html.Li(
                                "EHESS, « Des villages de Cassini aux "
                                "communes d'aujourd'hui » : la population "
                                "de 1911 et la position de chaque commune."
                            ),
                            html.Li(
                                "INSEE, code officiel géographique 2021 : "
                                "les communes renommées ou fusionnées depuis."
                            ),
                        ]
                    ),
                    html.P(
                        "Chaque soldat est rattaché à sa commune de naissance "
                        "d'après son nom et son département. Les communes de "
                        f"moins de {config.POP_MIN} habitants en 1911 sont "
                        "laissées de côté."
                    ),
                ],
            ),
            creer_section(
                "Ce qu'il faut garder en tête",
                [
                    html.Ul(
                        [
                            html.Li(
                                "Naissance contre résidence : on compte les "
                                "soldats nés dans la commune, mais on divise "
                                "par ceux qui y vivaient en 1911. L'exode "
                                "rural gonfle donc les taux des villages et "
                                "baisse ceux des villes."
                            ),
                            html.Li(
                                "Petites communes : avec peu d'habitants, "
                                "quelques morts suffisent à donner un taux "
                                "extrême."
                            ),
                            html.Li(
                                "Alsace-Moselle : allemande en 1914, ses "
                                "hommes ont surtout servi dans l'armée "
                                "allemande. Ses taux très bas sont normaux, "
                                "d'où le filtre qui l'exclut par défaut."
                            ),
                            html.Li(
                                "Environ 1 % des soldats n'ont pas pu être "
                                "rattachés à une commune (nom illisible, "
                                "homonymes)."
                            ),
                        ]
                    ),
                ],
            ),
        ],
        className="contenu",
    )
