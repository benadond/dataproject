"""Pied de page du dashboard."""

from dash import html


def creer_footer() -> html.Div:
    """Crée le pied de page avec les sources et les auteurs."""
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
                    " (base des Morts pour la France) et ",
                    html.A(
                        "EHESS",
                        href="https://didomena.ehess.fr/downloads/kd17cw827",
                        target="_blank",
                    ),
                    " (des villages de Cassini aux communes d'aujourd'hui).",
                ]
            ),
            html.P("Réalisé par Yassine Moussa et David Benadon."),
        ],
        className="footer",
    )
