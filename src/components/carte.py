"""Carte des contours des communes ou des départements, colorés selon le
taux de morts pour 1 000 habitants."""

from typing import Any, cast

import branca.colormap
import folium
import pandas as pd
from branca.element import MacroElement
from jinja2 import Template

from src.pages.comparaison.interpretations import (
    EVENEMENTS,
    formater_pourcentage,
)
from src.utils.common_functions import separer_milliers

CENTRE_FRANCE = {"lat": 46.6, "lon": 2.4}
ZOOM_FRANCE = 6
ZOOM_DEPARTEMENT = 8
# De loin, la couleur du département rend la carte lisible ; de près, on
# veut voir les communes, chacune avec la couleur de son propre taux
ZOOM_DETAIL = ZOOM_DEPARTEMENT
TITRE = "Morts pour la France pour 1 000 habitants de 1911"

# Dégradé de rouges monochrome, du plus clair au plus foncé, une couleur
# par tranche de 10 morts pour 1 000 habitants
PALETTE = [
    "#fff1ec",
    "#fdd3c4",
    "#f9a98f",
    "#f07c5e",
    "#de4e36",
    "#b92e22",
    "#8a1a16",
    "#5c0b0c",
]
# Au-delà de 80, il n'y a presque que des hameaux : sans plafond,
# l'échelle monte à 175 et toute la France paraît pâle
TAUX_MAX = 80
PAS = TAUX_MAX // len(PALETTE)
# Animation mois par mois : durée d'affichage de chaque mois, en ms
DUREE_MOIS = 800
TITRE_MOIS = "Morts du mois pour 10 000 habitants"
NOMS_DES_MOIS = [
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]
STYLE_INFOBULLE = (
    "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 13px;"
    "color: #1c2431; background: #ffffff; border: 1px solid #d9dbd6;"
    "border-radius: 2px; box-shadow: none; padding: 8px 10px;"
)


def couleur(taux: float) -> str:
    """Donne la couleur de la tranche du taux, la dernière au-delà de 80.

    Args:
        taux (float): Taux de mortalité pour 1 000 habitants.

    Returns:
        str: Code hexadécimal de la couleur associée.
    """
    return PALETTE[min(int(taux // PAS), len(PALETTE) - 1)]


def taux_departements(communes: pd.DataFrame) -> dict[str, float]:
    """Calcule le taux de morts pour 1 000 habitants de chaque département,
    en additionnant les morts et la population de ses communes.

    Taux pondéré par la population, comme taux_global : la moyenne des
    taux ferait peser un hameau autant qu'une ville.

    Args:
        communes (pd.DataFrame): Communes sélectionnées avec morts et pop_1911.

    Returns:
        dict[str, float]: Dictionnaire {code_departement: taux_pondere}.
    """
    totaux = communes.groupby("departement")[["morts", "pop_1911"]].sum()
    taux = 1000 * totaux["morts"] / totaux["pop_1911"]
    return {str(dep): float(val) for dep, val in taux.fillna(0.0).items()}


def dictionnaire_departements(
    communes: pd.DataFrame,
) -> dict[str, dict[str, str]]:
    """Associe à chaque département sa couleur et son taux formaté.

    Args:
        communes (pd.DataFrame): Communes sélectionnées.

    Returns:
        dict[str, dict[str, str]]: Dictionnaire des attributs graphiques.
    """
    taux_dep = taux_departements(communes)
    return {
        str(dep): {
            "couleur": couleur(val),
            "taux": f"{val:.1f}",
            "pourcentage": formater_pourcentage(val),
        }
        for dep, val in taux_dep.items()
    }


def creer_contours(
    communes: pd.DataFrame, contours: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    """Assemble le GeoJSON des communes affichées, avec ce qu'on montre
    au survol et leurs deux couleurs : celle du taux de leur département,
    pour lire la France département par département, et celle de leur
    propre taux, pour le détail quand on zoome.

    Args:
        communes (pd.DataFrame): Communes sélectionnées.
        contours (dict[str, dict[str, Any]]): Géométries GeoJSON par code.

    Returns:
        dict[str, Any]: Structure GeoJSON FeatureCollection enrichie.
    """
    elements = []
    for index, commune in enumerate(communes.to_dict("records")):
        code = commune["code_insee"]
        if code in contours:
            t_com = float(commune["taux"])
            proprietes = {
                "nom": commune["nom"],
                "departement": commune["departement"],
                "pop_1911": separer_milliers(commune["pop_1911"]),
                "morts": separer_milliers(commune["morts"]),
                "taux": f"{t_com:.1f}",
                "pourcentage": formater_pourcentage(t_com),
                "couleur_commune": couleur(t_com),
            }
            if index == 0:
                proprietes["taux_departement"] = ""
                proprietes["pourcentage_departement"] = ""
            elements.append(
                {
                    "type": "Feature",
                    "geometry": contours[code],
                    "properties": proprietes,
                }
            )
    return {"type": "FeatureCollection", "features": elements}


def creer_contours_departements(
    communes: pd.DataFrame,
    contours_deps: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Assemble le GeoJSON des départements avec population, morts et taux.

    Args:
        communes (pd.DataFrame): Communes sélectionnées.
        contours_deps (dict[str, dict[str, Any]]): Contours départementaux.

    Returns:
        dict[str, Any]: FeatureCollection GeoJSON des départements.
    """
    if communes.empty:
        return {"type": "FeatureCollection", "features": []}

    totaux = communes.groupby("departement")[["pop_1911", "morts"]].sum()
    totaux["taux"] = 1000.0 * totaux["morts"] / totaux["pop_1911"]

    features: list[dict[str, Any]] = []
    for dep, row in totaux.iterrows():
        dep_str = str(dep)
        if dep_str in contours_deps:
            geom = contours_deps[dep_str]
            nom_dep = geom.get("nom") or dep_str
            pop_val = int(row["pop_1911"])
            morts_val = int(row["morts"])
            taux_val = float(row["taux"])
            features.append(
                {
                    "type": "Feature",
                    "geometry": geom,
                    "properties": {
                        "nom": nom_dep,
                        "departement": dep_str,
                        "pop_1911": separer_milliers(pop_val),
                        "morts": separer_milliers(morts_val),
                        "taux": f"{taux_val:.1f}",
                        "pourcentage": formater_pourcentage(taux_val),
                        "couleur": couleur(taux_val),
                    },
                }
            )
    return {"type": "FeatureCollection", "features": features}


def ajouter_departements(
    carte: folium.Map,
    geojson: dict[str, Any],
) -> folium.GeoJson:
    """Ajoute les contours départementaux et leur infobulle à la carte.

    Args:
        carte (folium.Map): Carte folium cible.
        geojson (dict[str, Any]): FeatureCollection GeoJSON des départements.

    Returns:
        folium.GeoJson: Calque GeoJSON ajouté à la carte.
    """
    calque = folium.GeoJson(
        geojson,
        style_function=lambda feature: {
            "fillColor": feature["properties"]["couleur"],
            "fillOpacity": 0.85,
            "color": "#ffffff",
            "weight": 1.0,
        },
        highlight_function=lambda _: {"color": "#1c2431", "weight": 2.5},
        tooltip=folium.GeoJsonTooltip(
            fields=["nom", "departement", "pop_1911", "morts", "pourcentage"],
            aliases=[
                "Département :",
                "Code :",
                "Population en 1911 :",
                "Morts pour la France :",
                "Part de la population de 1911 :",
            ],
            style=STYLE_INFOBULLE,
        ),
    )
    calque.add_to(carte)
    return calque


def _calculer_cadrage(
    communes: pd.DataFrame, recentrer: bool
) -> tuple[dict[str, float], int]:
    """Détermine le centre et le zoom de départ de la carte.

    Args:
        communes (pd.DataFrame): Communes sélectionnées.
        recentrer (bool): Vrai pour recentrer sur la sélection.

    Returns:
        tuple[dict[str, float], int]: Coordonnées du centre et niveau de zoom.
    """
    if recentrer and not communes.empty:
        return {
            "lat": float(communes["lat"].mean()),
            "lon": float(communes["lon"].mean()),
        }, ZOOM_DEPARTEMENT
    return CENTRE_FRANCE, ZOOM_FRANCE


def _ajouter_calque_carte(
    carte: folium.Map,
    communes: pd.DataFrame,
    contours: dict[str, dict[str, Any]],
    mode_detail: str,
    contours_departements: dict[str, dict[str, Any]] | None,
) -> folium.GeoJson | None:
    """Ajoute le calque départemental ou communal selon le mode de détail.

    Args:
        carte (folium.Map): Instance folium de la carte.
        communes (pd.DataFrame): Communes sélectionnées.
        contours (dict[str, dict[str, Any]]): Contours des communes.
        mode_detail (str): « departements » ou « communes ».
        contours_departements (dict[str, dict[str, Any]] | None): Contours
            des départements.

    Returns:
        folium.GeoJson | None: Calque GeoJSON ajouté ou None si vide.
    """
    if mode_detail == "departements" and contours_departements:
        geojson_deps = creer_contours_departements(
            communes, contours_departements
        )
        if geojson_deps["features"]:
            return ajouter_departements(carte, geojson_deps)
        return None

    geojson = creer_contours(communes, contours)
    if geojson["features"]:
        departements = dictionnaire_departements(communes)
        return ajouter_communes(carte, geojson, departements)
    return None


# pylint: disable=too-many-arguments,too-many-positional-arguments
def creer_carte(
    communes: pd.DataFrame,
    contours: dict[str, dict[str, Any]],
    recentrer: bool = False,
    morts_du_mois: pd.DataFrame | None = None,
    mode_detail: str = "departements",
    contours_departements: dict[str, dict[str, Any]] | None = None,
) -> folium.Map:
    """Dessine la carte en mode départements ou communes.

    En mode « départements », la carte affiche les contours départementaux
    allégés. En mode « communes », elle affiche le contour communal complet.

    Args:
        communes (pd.DataFrame): Communes sélectionnées.
        contours (dict[str, dict[str, Any]]): Contours des communes.
        recentrer (bool): Recentrer la carte sur les communes choisies.
        morts_du_mois (pd.DataFrame | None): Tableau mensuel pour l'animation.
        mode_detail (str): « departements » ou « communes ».
        contours_departements (dict[str, dict[str, Any]] | None): Contours
            des départements.

    Returns:
        folium.Map: Carte interactive folium générée.
    """
    centre, zoom = _calculer_cadrage(communes, recentrer)
    carte = folium.Map(
        location=[centre["lat"], centre["lon"]],
        zoom_start=zoom,
        # Les fonds CartoDB demandent désormais une clé API ; ce fond gris
        # d'Esri n'en demande pas et laisse ressortir les couleurs
        tiles="Esri.WorldGrayCanvas",
        # Le canvas dessine les polygones bien plus vite que le SVG
        prefer_canvas=True,
    )

    calque = _ajouter_calque_carte(
        carte, communes, contours, mode_detail, contours_departements
    )
    if (
        calque is not None
        and morts_du_mois is not None
        and not morts_du_mois.empty
    ):
        AnimationMensuelle(carte, calque, morts_du_mois).add_to(carte)

    legende = branca.colormap.StepColormap(
        PALETTE,
        index=list(range(0, TAUX_MAX + 1, PAS)),
        vmin=0,
        vmax=TAUX_MAX,
        caption=TITRE,
    )
    legende.add_to(carte)
    return carte


class CouleursSelonZoom(MacroElement):
    """Passe des couleurs des départements à celles des communes à partir
    de ZOOM_DETAIL, et inversement.

    Le style de la couche est remplacé, et non seulement réappliqué : à la
    fin du survol, Leaflet le relit pour effacer la surbrillance.
    """

    _template = Template(
        """
        {% macro script(this, kwargs) %}
        (function () {
            var carte = {{ this.carte.get_name() }};
            var communes = {{ this.communes.get_name() }};
            var departements = {{ this.donnees.departements|tojson }};

            // Renseigne le taux du département pour l'infobulle au survol
            communes.eachLayer(function (layer) {
                var dep = layer.feature.properties.departement;
                if (departements[dep]) {
                    layer.feature.properties.taux_departement =
                        departements[dep].taux;
                    layer.feature.properties.pourcentage_departement =
                        departements[dep].pourcentage;
                }
            });

            communes.options.style = function (commune) {
                var dep = commune.properties.departement;
                var infoDep = departements[dep] || { couleur: "#ffffff" };
                if (carte.getZoom() >= {{ this.donnees.zoom }}) {
                    return {
                        fillColor: commune.properties.couleur_commune,
                        fillOpacity: 0.85,
                        color: "#ffffff",
                        weight: 0.6
                    };
                }
                return {
                    fillColor: infoDep.couleur,
                    fillOpacity: 0.85,
                    color: infoDep.couleur,
                    weight: 0.5
                };
            };
            carte.on("zoomend", function () {
                communes.setStyle(communes.options.style);
            });
            communes.setStyle(communes.options.style);
        })();
        {% endmacro %}
        """
    )

    def __init__(
        self,
        carte: folium.Map,
        communes: folium.GeoJson,
        departements: dict[str, dict[str, str]],
    ) -> None:
        """Initialise le macro-composant folium de transition de zoom.

        Args:
            carte (folium.Map): Carte folium parente.
            communes (folium.GeoJson): Couche GeoJson des communes.
            departements (dict[str, dict[str, str]]): Couleurs départementales.

        Returns:
            None: Aucune valeur renvoyée.
        """
        cast(Any, super()).__init__()
        self.carte = carte
        self.communes = communes
        self.donnees = {
            "zoom": ZOOM_DETAIL,
            "departements": departements,
        }


def ajouter_communes(
    carte: folium.Map,
    geojson: dict[str, Any],
    departements: dict[str, dict[str, str]],
) -> folium.GeoJson:
    """Ajoute les contours colorés et leur infobulle à la carte.

    Args:
        carte (folium.Map): Carte folium sur laquelle ajouter les contours.
        geojson (dict[str, Any]): FeatureCollection GeoJSON des communes.
        departements (dict[str, dict[str, str]]): Couleurs des départements.

    Returns:
        folium.GeoJson: Couche GeoJSON ajoutée à la carte.
    """
    communes = folium.GeoJson(
        geojson,
        # Bordure de la couleur de la commune : de loin, des milliers de traits
        # entre communes délaveraient les couleurs des départements
        style_function=lambda _: {
            "fillOpacity": 0.85,
            "weight": 0.5,
        },
        highlight_function=lambda _: {"color": "#1c2431", "weight": 2.5},
        tooltip=folium.GeoJsonTooltip(
            fields=[
                "nom",
                "departement",
                "pop_1911",
                "morts",
                "pourcentage",
                "pourcentage_departement",
            ],
            aliases=[
                "Commune :",
                "Département :",
                "Population en 1911 :",
                "Morts pour la France :",
                "Part de la population de 1911 :",
                "Part du département :",
            ],
            style=STYLE_INFOBULLE,
        ),
    )
    communes.add_to(carte)
    CouleursSelonZoom(carte, communes, departements).add_to(carte)
    return communes


def libelle_mois(cle: str) -> str:
    """Écrit « 1914-08 » sous la forme « août 1914 ».

    Args:
        cle (str): Clé de mois au format AAAA-MM.

    Returns:
        str: Libellé en français (ex. « août 1914 »).
    """
    annee, numero = cle.split("-")
    return f"{NOMS_DES_MOIS[int(numero) - 1]} {annee}"


def pas_mensuel(morts_du_mois: pd.DataFrame) -> float:
    """Donne la largeur d'une tranche de couleur pour les taux du mois.

    Le haut de l'échelle est fixé au 98e centile plutôt qu'au maximum :
    août et septembre 1914 écraseraient sinon l'échelle et rendraient
    tous les autres mois uniformément pâles.

    Args:
        morts_du_mois (pd.DataFrame): Données mensuelles par département.

    Returns:
        float: Largeur numérique de chaque intervalle de couleur.
    """
    # Le 98e centile préserve le contraste visuel sur l'ensemble du conflit
    plafond = float(morts_du_mois["taux"].quantile(0.98))
    if plafond <= 0:
        plafond = 1.0
    return plafond / len(PALETTE)


def couleurs_par_mois(
    morts_du_mois: pd.DataFrame, pas: float
) -> dict[str, list[str]]:
    """Range, pour chaque département, la couleur de chacun de ses mois,
    dans l'ordre des mois.

    Args:
        morts_du_mois (pd.DataFrame): Taux mensuels par département.
        pas (float): Pas d'incrément de couleur calculé.

    Returns:
        dict[str, list[str]]: Séquence chronologique des couleurs par dep.
    """
    tableau = morts_du_mois.sort_values(["departement", "mois"])
    departements: list[str] = tableau["departement"].to_list()
    taux: list[float] = tableau["taux"].to_list()

    couleurs: dict[str, list[str]] = {}
    for position, departement in enumerate(departements):
        tranche = min(int(taux[position] // pas), len(PALETTE) - 1)
        if departement not in couleurs:
            couleurs[departement] = []
        couleurs[departement].append(PALETTE[tranche])
    return couleurs


class AnimationMensuelle(MacroElement):
    """Ajoute à la carte un bouton lecture, un curseur des mois et un
    bouton « Bilan ».

    Pendant l'animation, chaque commune prend la couleur du taux de son
    département pour le mois affiché. « Bilan » rend la carte de toute la
    guerre. Les couleurs sont calculées en Python : le navigateur n'a qu'à
    les appliquer.
    """

    _template = Template(
        """
        {% macro html(this, kwargs) %}
        <style>
            .animation-mois {
                background: #ffffff; border: 1px solid #d9dbd6;
                padding: 8px 10px; width: 310px; color: #1c2431;
                font-family: 'Libre Franklin', Arial, sans-serif;
                font-size: 13px;
            }
            .animation-mois .ligne { display: flex; gap: 6px;
                align-items: center; }
            .animation-mois button { border: 1px solid #1c2431;
                background: #ffffff; cursor: pointer; padding: 2px 8px;
                font: inherit; }
            .animation-mois button.actif { background: #a3201d;
                border-color: #a3201d; color: #ffffff; }
            .animation-mois input { flex: 1; accent-color: #a3201d; }
            .animation-mois .mois { font-size: 16px; font-weight: 600;
                margin: 4px 0 2px; }
            .animation-mois .evenement { font-size: 12px; font-weight: 600;
                color: #a3201d; min-height: 16px; line-height: 1.3;
                margin-bottom: 2px; }
            .animation-mois .total { color: #5d6673; font-size: 12px; }
            .animation-mois .echelle { display: flex; margin-top: 6px; }
            .animation-mois .echelle span { flex: 1; height: 10px; }
            .animation-mois .bornes { display: flex;
                justify-content: space-between; color: #5d6673;
                font-size: 11px; }
        </style>
        {% endmacro %}

        {% macro script(this, kwargs) %}
        (function () {
            var carte = {{ this.carte.get_name() }};
            var communes = {{ this.communes.get_name() }};
            var libelles = {{ this.donnees.libelles|tojson }};
            var totaux = {{ this.donnees.totaux|tojson }};
            var evenements = {{ this.donnees.evenements|tojson }};
            var topDeps = {{ this.donnees.top_deps|tojson }};
            var couleurs = {{ this.donnees.couleurs|tojson }};
            var palette = {{ this.donnees.palette|tojson }};
            var dernier = libelles.length - 1;
            // -1 : la carte du bilan ; 0, 1, 2… : le mois affiché
            var indice = -1;
            var minuterie = null;

            // Le style du bilan (qui gère déjà le zoom), recoloré par mois
            var styleBilan = communes.options.style;
            communes.options.style = function (commune) {
                var style = styleBilan(commune);
                if (indice < 0) {
                    return style;
                }
                var mois = couleurs[commune.properties.departement];
                var couleur = mois ? mois[indice] : "#ffffff";
                var nouveau = Object.assign({}, style, {fillColor: couleur});
                // De loin, la bordure prend la couleur du remplissage
                if (style.color !== "#ffffff") {
                    nouveau.color = couleur;
                }
                return nouveau;
            };

            // Le panneau de commande, en bas à gauche
            var panneau = L.control({position: "bottomleft"});
            panneau.onAdd = function () {
                var div = L.DomUtil.create("div", "animation-mois");
                var cases = "";
                for (var i = 0; i < palette.length; i++) {
                    cases +=
                        '<span style="background:' + palette[i] + '"></span>';
                }
                div.innerHTML =
                    '<div class="ligne">' +
                    '<button class="lecture">▶</button>' +
                    '<input class="curseur" type="range" min="0" max="' +
                    dernier + '" value="0">' +
                    '<button class="bilan actif">Bilan</button></div>' +
                    '<div class="mois">Bilan 1914-1919</div>' +
                    '<div class="evenement"></div>' +
                    '<div class="total">' +
                    'Appuyez sur ▶ pour voir chaque mois</div>' +
                    '<div class="echelle">' + cases + '</div>' +
                    '<div class="bornes"><span>0</span>' +
                    '<span>{{ this.donnees.titre }}</span>' +
                    '<span>{{ this.donnees.maximum }}+</span></div>';
                // Cliquer ou glisser dans le panneau ne déplace pas la carte
                L.DomEvent.disableClickPropagation(div);
                L.DomEvent.disableScrollPropagation(div);
                return div;
            };
            panneau.addTo(carte);

            var div = panneau.getContainer();
            var boutonLecture = div.querySelector(".lecture");
            var boutonBilan = div.querySelector(".bilan");
            var curseur = div.querySelector(".curseur");
            var titre = div.querySelector(".mois");
            var evenement = div.querySelector(".evenement");
            var total = div.querySelector(".total");
            var echelle = div.querySelector(".echelle");
            var bornes = div.querySelector(".bornes");

            function montrer(nouvelIndice) {
                indice = nouvelIndice;
                var enBilan = indice < 0;
                // L'échelle du mois ne sert qu'en mode mois par mois
                echelle.style.display = enBilan ? "none" : "flex";
                bornes.style.display = enBilan ? "none" : "flex";
                // La légende du bilan (branca) ne vaut que pour le bilan
                var legendes = document.querySelectorAll(".legend");
                for (var j = 0; j < legendes.length; j++) {
                    legendes[j].style.display = enBilan ? "" : "none";
                }
                boutonBilan.classList.toggle("actif", enBilan);
                if (enBilan) {
                    titre.textContent = "Bilan 1914-1919";
                    evenement.textContent = "";
                    total.textContent = "Appuyez sur ▶ pour voir chaque mois";
                } else {
                    curseur.value = indice;
                    titre.textContent = libelles[indice];
                    evenement.textContent = evenements[indice] || "";
                    var depTxt =
                        topDeps[indice] ? " · " + topDeps[indice] : "";
                    total.textContent =
                        totaux[indice] + " morts national" + depTxt;
                }
                communes.setStyle(communes.options.style);
            }

            function arreter() {
                clearInterval(minuterie);
                minuterie = null;
                boutonLecture.textContent = "▶";
            }

            function avancer() {
                if (indice >= dernier) {
                    arreter();
                    return;
                }
                montrer(indice + 1);
            }

            boutonLecture.addEventListener("click", function () {
                if (minuterie) {
                    arreter();
                    return;
                }
                // À la fin (ou depuis le bilan), on repart d'août 1914
                if (indice < 0 || indice >= dernier) {
                    montrer(0);
                }
                boutonLecture.textContent = "❚❚";
                minuterie = setInterval(avancer, {{ this.donnees.duree }});
            });

            curseur.addEventListener("input", function () {
                arreter();
                montrer(parseInt(curseur.value, 10));
            });

            boutonBilan.addEventListener("click", function () {
                arreter();
                montrer(-1);
            });

            echelle.style.display = "none";
            bornes.style.display = "none";
        })();
        {% endmacro %}
        """
    )

    def __init__(
        self,
        carte: folium.Map,
        communes: folium.GeoJson,
        morts_du_mois: pd.DataFrame,
    ) -> None:
        """Initialise le macro-composant d'animation temporelle mensuelle.

        Args:
            carte (folium.Map): Carte folium parente.
            communes (folium.GeoJson): Couche GeoJson des communes.
            morts_du_mois (pd.DataFrame): Taux mensuels par département.

        Returns:
            None: Aucune valeur renvoyée.
        """
        cast(Any, super()).__init__()
        self.carte = carte
        self.communes = communes

        libelles, totaux, evenements, top_deps = (
            preparer_metadonnees_mensuelles(morts_du_mois)
        )
        pas = pas_mensuel(morts_du_mois)
        self.donnees = {
            "duree": DUREE_MOIS,
            "titre": TITRE_MOIS,
            "palette": PALETTE,
            "libelles": libelles,
            "totaux": totaux,
            "evenements": evenements,
            "top_deps": top_deps,
            "maximum": f"{pas * len(PALETTE):.0f}",
            "couleurs": couleurs_par_mois(morts_du_mois, pas),
        }


def preparer_metadonnees_mensuelles(
    morts_du_mois: pd.DataFrame,
) -> tuple[list[str], list[str], list[str], list[str]]:
    """Prépare libellés, totaux, événements et départements par mois.

    Args:
        morts_du_mois (pd.DataFrame): Taux mensuels par département.

    Returns:
        tuple[list[str], list[str], list[str], list[str]]: Libellés, totaux,
        événements historiques et département record par mois.
    """
    totaux_par_mois = morts_du_mois.groupby("mois")["morts"].sum()
    libelles: list[str] = []
    totaux: list[str] = []
    evenements: list[str] = []
    top_deps: list[str] = []
    for cle, total in totaux_par_mois.items():
        mois_str = str(cle)
        libelles.append(libelle_mois(mois_str))
        totaux.append(separer_milliers(int(total)))
        evenements.append(EVENEMENTS.get(mois_str, ""))
        sous_table = morts_du_mois[morts_du_mois["mois"] == mois_str]
        if not sous_table.empty and sous_table["morts"].sum() > 0:
            ligne_max = sous_table.sort_values("taux", ascending=False).iloc[0]
            dep_max = str(ligne_max["departement"])
            top_deps.append(f"Dép. le plus touché : {dep_max}")
        else:
            top_deps.append("")
    return libelles, totaux, evenements, top_deps
