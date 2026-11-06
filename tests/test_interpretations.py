"""Tests des fonctions de rédaction des interprétations dynamiques."""

import pandas as pd

from src.pages.comparaison.interpretations import (
    creer_observation,
    formater_taux,
    interpreter_barres_tranches,
    interpreter_carte,
    interpreter_histogramme,
    interpreter_morts_par_annee,
    interpreter_ruralite,
    separer_milliers,
)


def test_formater_taux() -> None:
    """Le taux est formaté avec une virgule et une seule décimale."""
    assert formater_taux(24.34) == "24,3"
    assert formater_taux(50.0) == "50,0"
    assert formater_taux(0.0) == "0,0"


def test_separer_milliers() -> None:
    """Les grands entiers sont séparés par une espace fine insécable."""
    assert separer_milliers(1350) == "1 350"
    assert separer_milliers(71370) == "71 370"
    assert separer_milliers(42) == "42"


def test_creer_observation() -> None:
    """Le bloc d'observation contient le titre, le texte fixe et dynamique."""
    bloc = creer_observation("Texte fixe explicatif.", "obs-id", "Dynamique.")
    enfants = bloc.children
    assert enfants[0].children == "Ce qu'on observe"
    assert enfants[1].children == "Texte fixe explicatif."
    assert enfants[2].id == "obs-id"
    assert enfants[2].children == "Dynamique."
    assert enfants[2].className == "texte-dynamique"


def test_interpreter_carte_france(communes: pd.DataFrame) -> None:
    """Sans filtre départemental, les 3 taux extrêmes sont cités."""
    phrase = interpreter_carte(communes, 24.3, [])
    assert phrase.startswith("Taux les plus élevés :")
    assert "Taux les plus faibles :" in phrase
    assert "50 (" in phrase or "1 (" in phrase


def test_interpreter_carte_departement(communes: pd.DataFrame) -> None:
    """Avec un département, le taux local est comparé au taux national."""
    # Commune de Cherbourg (50) : 1 350 morts pour 47 924 hab -> 28,2
    manche = communes[communes["departement"] == "50"]
    phrase = interpreter_carte(manche, 24.3, ["50"])
    assert "28,2 morts pour 1 000 habitants" in phrase
    assert "3,9 de plus que la moyenne nationale." in phrase

    # Cas avec un taux inférieur au taux national
    phrase_inf = interpreter_carte(manche, 30.0, ["50"])
    assert "1,8 de moins que la moyenne nationale." in phrase_inf


def test_interpreter_carte_reference_manche() -> None:
    """Manche (36,5) comparée à la moyenne nationale (30,3) : +6,1 de plus."""
    df_manche = pd.DataFrame(
        {
            "departement": ["50"],
            "morts": [17_368],
            "pop_1911": [476_280],
            "taux": [36.5],
        }
    )
    phrase = interpreter_carte(df_manche, 30.319, ["50"])
    assert "36,5 morts pour 1 000 habitants" in phrase
    assert "6,1 de plus que la moyenne nationale." in phrase


def test_interpreter_carte_vide(communes: pd.DataFrame) -> None:
    """Une sélection vide renvoie un message sans lever d'exception."""
    vide = communes.iloc[0:0]
    assert interpreter_carte(vide, 24.3, []) == "Aucune commune sélectionnée."
    assert (
        interpreter_carte(vide, 24.3, ["50"]) == "Aucune commune sélectionnée."
    )


def test_interpreter_histogramme(communes: pd.DataFrame) -> None:
    """La médiane et le pourcentage au-dessus du national sont calculés."""
    phrase = interpreter_histogramme(communes, 24.3)
    assert phrase.startswith("Médiane de la sélection :")
    assert "au-dessus du taux national" in phrase


def test_interpreter_histogramme_vide(communes: pd.DataFrame) -> None:
    """Une sélection vide pour l'histogramme est gérée gracieusement."""
    vide = communes.iloc[0:0]
    assert (
        interpreter_histogramme(vide, 24.3) == "Aucune commune sélectionnée."
    )


def test_interpreter_barres_tranches(communes: pd.DataFrame) -> None:
    """L'écart entre la plus petite et la plus grande tranche est affiché."""
    phrase = interpreter_barres_tranches(communes)
    assert phrase.startswith("Écart entre « Moins de 500 hab. »")
    assert "« Plus de 10 000 hab. »" in phrase
    assert "points." in phrase


def test_interpreter_barres_tranches_vide(communes: pd.DataFrame) -> None:
    """Une table de communes vide ne provoque aucune erreur de tranche."""
    vide = communes.iloc[0:0]
    assert interpreter_barres_tranches(vide) == "Aucune commune sélectionnée."


def test_interpreter_morts_par_annee(soldats: pd.DataFrame) -> None:
    """L'année record, sa proportion et les fiches sans date sont données."""
    phrase = interpreter_morts_par_annee(soldats)
    assert phrase.startswith("Année la plus meurtrière :")
    assert "du total)" in phrase
    assert "soldats sans année connue." in phrase


def test_interpreter_morts_par_annee_vide(soldats: pd.DataFrame) -> None:
    """Une sélection de soldats vide est gérée sans division par zéro."""
    vide = soldats.iloc[0:0]
    assert (
        interpreter_morts_par_annee(vide) == "Aucun soldat dans la sélection."
    )


def test_interpreter_morts_par_annee_sans_dates(
    soldats: pd.DataFrame,
) -> None:
    """Lorsque tous les soldats n'ont aucune date, le message s'adapte."""
    sans_dates = soldats.copy()
    sans_dates["annee_deces"] = float("nan")
    sans_dates["mois_deces"] = float("nan")
    sans_dates["deces_jour_mois_annee"] = ""
    phrase = interpreter_morts_par_annee(sans_dates)
    assert "Aucune année de décès connue pour les" in phrase


def test_interpreter_ruralite(communes: pd.DataFrame) -> None:
    """La corrélation et les deux départements extrêmes sont cités."""
    phrase = interpreter_ruralite(communes)
    assert phrase.startswith("Coefficient de corrélation : r =")
    assert "Département le plus rural :" in phrase
    assert "Le moins rural :" in phrase


def test_interpreter_ruralite_un_dep(communes: pd.DataFrame) -> None:
    """Avec un seul département, son taux et sa part rurale sont donnés."""
    manche = communes[communes["departement"] == "50"]
    phrase = interpreter_ruralite(manche)
    assert phrase.startswith("Département 50 :")
    assert "de population rurale" in phrase


def test_interpreter_ruralite_vide(communes: pd.DataFrame) -> None:
    """Une table vide renvoie un texte gracieux sans division par zéro."""
    vide = communes.iloc[0:0]
    assert interpreter_ruralite(vide) == "Aucune commune sélectionnée."
