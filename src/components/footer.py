"""Pied de page du dashboard."""

from dash import html


def creer_footer() -> html.Div:
    """Crée le pied de page avec les sources et les auteurs.

    Returns:
        html.Div: Composant Dash représentant le pied de page.
    """
    return html.Div(
        [
            html.P(
                [
                    "Sources : ",
                    html.A(
                        "Mémoire des hommes",
                        href="https://www.memoiredeshommes.defense.gouv.fr",
                        target="_blank",
                    ),
                    " (base des Morts pour la France), ",
                    html.A(
                        "EHESS",
                        href="https://didomena.ehess.fr/downloads/kd17cw827",
                        target="_blank",
                    ),
                    (
                        " (des villages de Cassini "
                        "aux communes d'aujourd'hui) et "
                    ),
                    html.A(
                        "INSEE",
                        href="https://www.insee.fr/fr/information/5057840",
                        target="_blank",
                    ),
                    " (code officiel géographique 2021).",
                ]
            ),
            html.P("Réalisé par Yassine Moussa et David Benadon."),
        ],
        className="footer",
    )
