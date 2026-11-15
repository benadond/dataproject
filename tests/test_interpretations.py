"""Tests des fonctions de rédaction des interprétations dynamiques."""

from typing import Any

import pandas as pd

from src.pages.comparaison.interpretations import (
    chiffre,
    creer_observation,
    creer_resume_executif,
    formater_pourcentage,
    formater_taux,
    interpreter_barres_tranches,
    interpreter_carte,
    interpreter_histogramme,
    interpreter_morts_par_annee,
    interpreter_ruralite,
)
from src.utils.common_functions import separer_milliers


def texte(composant: Any) -> str:
    """Aplatit les éléments Dash pour tester les chaînes résultantes.

    Args:
        composant (object): Composant Dash à analyser.

    Returns:
        str: Texte extrait.
    """
    pile = [composant]
    morceaux: list[str] = []
    while pile:
        noeud = pile.pop(0)
        if isinstance(noeud, str):
            morceaux.append(noeud.replace(" ", " "))
        elif isinstance(noeud, list):
            pile = list(noeud) + pile
        elif hasattr(noeud, "children"):
            pile.insert(0, noeud.children)
    return "".join(morceaux)


def test_formater_taux() -> None:
    """Le taux est formaté avec une virgule et une seule décimale.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert formater_taux(24.34) == "24,3"
    assert formater_taux(50.0) == "50,0"
    assert formater_taux(0.0) == "0,0"


def test_formater_pourcentage() -> None:
    """Le pourcentage est calculé avec deux décimales, virgule et symbole %.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert formater_pourcentage(30.3) == "3,03 %"
    assert formater_pourcentage(150.0) == "15,00 %"
    assert formater_pourcentage(0.0) == "0,00 %"


def test_separer_milliers() -> None:
    """Les grands entiers sont séparés par une espace fine insécable.

    Returns:
        None: Aucune valeur renvoyée.
    """
    assert separer_milliers(1350) == "1 350"
    assert separer_milliers(71370) == "71 370"
    assert separer_milliers(42) == "42"


def test_chiffre() -> None:
    """La balise chiffre applique la classe et le style garance.

    Returns:
        None: Aucune valeur renvoyée.
    """
    balise = chiffre("42,0")
    assert getattr(balise, "children", None) == "42,0"
    assert getattr(balise, "className", None) == "chiffre-cle"
    assert getattr(balise, "style", None) == {
        "color": "#a3201d",
        "fontWeight": "bold",
    }


def test_creer_observation() -> None:
    """Le bloc d'observation contient le titre, le texte fixe et dynamique.

    Returns:
        None: Aucune valeur renvoyée.
    """
    bloc = creer_observation("Texte fixe explicatif.", "obs-id", "Dynamique.")
    enfants = bloc.children
    assert enfants[0].children == "Ce qu'on observe"
    assert enfants[1].children == "Texte fixe explicatif."
    assert enfants[2].id == "obs-id"
    assert enfants[2].children == "Dynamique."
    assert enfants[2].className == "texte-dynamique"


def test_interpreter_carte_france(communes: pd.DataFrame) -> None:
    """Sans filtre départemental, les 3 taux extrêmes sont cités.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    phrase = interpreter_carte(communes, 24.3, [])
    phrase_txt = texte(phrase)
    assert phrase_txt.startswith("Taux les plus élevés :")
    assert "Taux les plus faibles :" in phrase_txt
    assert "50" in phrase_txt and "%" in phrase_txt


def test_interpreter_carte_departement(communes: pd.DataFrame) -> None:
    """Avec un département, le taux local est comparé au taux national.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    # Commune de Cherbourg (50) : 1 350 morts pour 47 924 hab -> 28,2 (2,82 %)
    manche = communes[communes["departement"] == "50"]
    phrase = interpreter_carte(manche, 24.3, ["50"], communes)
    phrase_txt = texte(phrase)
    assert "2,82" in phrase_txt and "%" in phrase_txt
    assert "0,39" in phrase_txt
    assert "point de pourcentage" in phrase_txt
    assert "de plus que la moyenne nationale." in phrase_txt
    assert "Commune la plus touchée : Cherbourg" in phrase_txt
    assert "Ce département est classé" in phrase_txt

    # Cas avec un taux inférieur au taux national
    phrase_inf = interpreter_carte(manche, 30.0, ["50"])
    texte_inf = texte(phrase_inf)
    assert "point de pourcentage" in texte_inf
    assert "de moins que la moyenne nationale." in texte_inf


def test_interpreter_carte_reference_manche() -> None:
    """Manche (36,5) comparée à la moyenne nationale (30,3) : +6,1 de plus.

    Returns:
        None: Aucune valeur renvoyée.
    """
    df_manche = pd.DataFrame(
        {
            "departement": ["50"],
            "morts": [17_368],
            "pop_1911": [476_280],
            "taux": [36.5],
        }
    )
    phrase = interpreter_carte(df_manche, 30.319, ["50"])
    phrase_txt = texte(phrase)
    assert "3,65" in phrase_txt and "%" in phrase_txt
    assert "0,61" in phrase_txt
    assert "point de pourcentage" in phrase_txt
    assert "de plus que la moyenne nationale." in phrase_txt


def test_interpreter_carte_vide(communes: pd.DataFrame) -> None:
    """Une sélection vide renvoie un message sans lever d'exception.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    vide = communes.iloc[0:0]
    assert interpreter_carte(vide, 24.3, []) == "Aucune commune sélectionnée."
    assert (
        interpreter_carte(vide, 24.3, ["50"]) == "Aucune commune sélectionnée."
    )


def test_interpreter_histogramme(communes: pd.DataFrame) -> None:
    """La médiane, moyenne pondérée et pourcentage sont calculés.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    phrase = interpreter_histogramme(communes, 24.3)
    phrase_txt = texte(phrase)
    assert phrase_txt.startswith("Médiane de la sélection :")
    assert "au-dessus du taux national" in phrase_txt
    assert "taux moyen pondéré :" in phrase_txt


def test_interpreter_histogramme_vide(communes: pd.DataFrame) -> None:
    """Une sélection vide pour l'histogramme est gérée gracieusement.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    vide = communes.iloc[0:0]
    assert (
        interpreter_histogramme(vide, 24.3) == "Aucune commune sélectionnée."
    )


def test_interpreter_barres_tranches(communes: pd.DataFrame) -> None:
    """L'écart entre tranches et le ratio rural/urbain sont calculés.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    phrase = interpreter_barres_tranches(communes)
    phrase_txt = texte(phrase)
    assert phrase_txt.startswith("Écart entre « Moins de 500 hab. »")
    assert "« Plus de 10 000 hab. »" in phrase_txt
    assert "point" in phrase_txt and "de pourcentage." in phrase_txt
    assert "Les villages ont un taux" in phrase_txt


def test_interpreter_barres_tranches_vide(communes: pd.DataFrame) -> None:
    """Une table de communes vide ne provoque aucune erreur de tranche.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    vide = communes.iloc[0:0]
    assert interpreter_barres_tranches(vide) == "Aucune commune sélectionnée."


def test_interpreter_morts_par_annee(soldats: pd.DataFrame) -> None:
    """L'année record, le rythme mensuel et l'âge médian sont donnés.

    Args:
        soldats (pd.DataFrame): Soldats de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    phrase = interpreter_morts_par_annee(soldats)
    phrase_txt = texte(phrase)
    assert phrase_txt.startswith("Année la plus meurtrière :")
    assert "du total)" in phrase_txt
    assert "soldats sans année connue." in phrase_txt
    assert "Rythme mensuel moyen :" in phrase_txt
    assert "Âge médian au décès :" in phrase_txt


def test_interpreter_morts_par_annee_vide(soldats: pd.DataFrame) -> None:
    """Une sélection de soldats vide est gérée sans division par zéro.

    Args:
        soldats (pd.DataFrame): Soldats de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    vide = soldats.iloc[0:0]
    assert (
        interpreter_morts_par_annee(vide) == "Aucun soldat dans la sélection."
    )


def test_interpreter_morts_par_annee_sans_dates(
    soldats: pd.DataFrame,
) -> None:
    """Lorsque tous les soldats n'ont aucune date, le message s'adapte.

    Args:
        soldats (pd.DataFrame): Soldats de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    sans_dates = soldats.copy()
    sans_dates["annee_deces"] = float("nan")
    sans_dates["mois_deces"] = float("nan")
    sans_dates["deces_jour_mois_annee"] = ""
    phrase = interpreter_morts_par_annee(sans_dates)
    assert "Aucune année de décès connue pour les" in texte(phrase)


def test_interpreter_ruralite(communes: pd.DataFrame) -> None:
    """La corrélation, la pente et les départements extrêmes sont cités.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    phrase = interpreter_ruralite(communes)
    phrase_txt = texte(phrase)
    assert phrase_txt.startswith("Coefficient de corrélation : r =")
    assert "Département le plus rural :" in phrase_txt
    assert "Le moins rural :" in phrase_txt
    assert "Chaque hausse de 10 points de ruralité" in phrase_txt


def test_interpreter_ruralite_un_dep(communes: pd.DataFrame) -> None:
    """Avec un seul département, son taux et sa part rurale sont donnés.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    manche = communes[communes["departement"] == "50"]
    phrase = interpreter_ruralite(manche)
    phrase_txt = texte(phrase)
    assert phrase_txt.startswith("Manche (50) :")
    assert "de population rurale" in phrase_txt


def test_interpreter_ruralite_vide(communes: pd.DataFrame) -> None:
    """Une table vide renvoie un texte gracieux sans division par zéro.

    Args:
        communes (pd.DataFrame): Communes de test.

    Returns:
        None: Aucune valeur renvoyée.
    """
    vide = communes.iloc[0:0]
    assert interpreter_ruralite(vide) == "Aucune commune sélectionnée."


def test_creer_resume_executif() -> None:
    """Le résumé exécutif contient les 5 points clés et le lien À propos.

    Returns:
        None: Aucune valeur renvoyée.
    """
    bloc = creer_resume_executif()
    assert getattr(bloc, "id", None) == "en-resume"
    assert getattr(bloc, "className", None) == "en-resume"
    contenu_txt = texte(bloc)
    assert "En résumé" in contenu_txt
    assert "inégal selon les territoires" in contenu_txt
    assert "premier facteur" in contenu_txt
    assert "1914 et 1915" in contenu_txt
    assert "population locale" in contenu_txt
    assert "À propos" in contenu_txt
