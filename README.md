# Le tribut de la Grande Guerre, commune par commune

Dashboard interactif qui mesure et cartographie les pertes humaines françaises de la Première Guerre mondiale à l'échelle des communes. Pour chaque commune, on rapporte le nombre de soldats « Morts pour la France » nés dans la commune à sa population recensée en 1911, dernier recensement général avant le déclenchement du conflit.

**Question centrale : quels territoires ont payé le plus lourd tribut, et le monde rural a-t-il été plus durement touché que les villes ?**

Projet réalisé par **David Benadon** et **Yassine Moussa** dans le cadre du cours de Python 2 (ESIEE Paris).

---

## Sommaire

- [User Guide](#user-guide)
  - [Vidéo de démonstration](#vidéo-de-démonstration)
  - [Prérequis](#prérequis)
  - [Installation](#installation)
  - [Lancer le dashboard](#lancer-le-dashboard)
  - [Navigation dans le dashboard](#navigation-dans-le-dashboard)
  - [Les chiffres clés et leur interprétation](#les-chiffres-clés-et-leur-interprétation)
  - [Commandes de test et de qualité](#commandes-de-test-et-de-qualité)
- [Data](#data)
  - [Sources de données](#sources-de-données)
  - [Pipeline de transformation des données](#pipeline-de-transformation-des-données)
  - [Mode 100 % hors ligne](#mode-100--hors-ligne)
- [Developer Guide](#developer-guide)
  - [Architecture du projet](#architecture-du-projet)
  - [Diagramme Mermaid du pipeline de données](#diagramme-mermaid-du-pipeline-de-données)
  - [Diagramme Mermaid multipages et routage Dash](#diagramme-mermaid-multipages-et-routage-dash)
  - [Guide d'extension du projet](#guide-dextension-du-projet)
  - [Outils de développement et linters](#outils-de-développement-et-linters)
- [Rapport d'analyse](#rapport-danalyse)
  - [Disparités géographiques](#disparités-géographiques)
  - [Taille de commune : villes contre campagnes](#taille-de-commune--villes-contre-campagnes)
  - [Morts par année de décès](#morts-par-année-de-décès)
  - [Comparaison avec l'historiographie](#comparaison-avec-lhistoriographie)
- [Copyright & Attributions](#copyright--attributions)

---

## User Guide

### Vidéo de démonstration

[![Vidéo de démonstration du dashboard](https://img.youtube.com/vi/3F5iXQC0ZqI/hqdefault.jpg)](https://www.youtube.com/watch?v=3F5iXQC0ZqI)

Présentation vidéo du dashboard sur YouTube : https://www.youtube.com/watch?v=3F5iXQC0ZqI

### Prérequis

- [uv](https://docs.astral.sh/uv/) (recommandé), gestionnaire d'environnement et de paquets ultra-rapide pour Python.
- Python 3.12 ou supérieur (automatiquement téléchargé et configuré par `uv` si nécessaire).
- Un accès à Internet **uniquement lors du tout premier démarrage** (pour télécharger les jeux de données bruts). Tous les démarrages ultérieurs sont **100 % hors ligne**.

### Installation

Clonez le dépôt Git et synchronisez l'environnement virtuel :

```bash
git clone https://git.esiee.fr/benadond/dataproject.git
cd dataproject
uv sync
```

### Lancer le dashboard

Lancez l'application via la commande unique :

```bash
uv run python main.py
```

- **Premier lancement** : connexion Internet nécessaire pour télécharger les sources brutes, durée d'environ 5 min 30, constitution d'une base locale SQLite `data/db.sqlite` d'environ 750 Mo.
- **Lancements suivants** : démarrage en environ 12 s, 100 % hors ligne (sans Internet).
- **Accès à l'application** : le navigateur s'ouvre automatiquement, sinon ouvrir **http://127.0.0.1:8050/**.

Pour reconstruire manuellement la base de données :

```bash
uv run python -m src.utils.get_data    # télécharge les archives dans data/raw/
uv run python -m src.utils.clean_data  # nettoie, valide et remplit data/db.sqlite
```

---

### Navigation dans le dashboard

L'application est organisée en 3 pages reliées par une barre de navigation persistante :

#### 1. Page Accueil (`/`)
La page d'accueil introduit la problématique historique, présente la démarche méthodologique et met en valeur les **3 chiffres clés nationaux de référence** :
- **1 200 370 morts** recensés et rattachés à une commune métropolitaine.
- **32 992 communes** couvertes en France métropolitaine (hors territoires annexés d'Alsace-Moselle).
- **30,3 morts pour 1 000 habitants (3,03 %)** (taux national moyen pondéré en métropole).
Des liens d'action rapide permettent d'accéder directement à l'espace de comparaison interactive ou aux explications méthodologiques.

#### 2. Page Comparaison (`/comparaison`)
C'est le module analytique principal du dashboard. Il comprend :

- **Un bandeau de filtres interactifs multi-critères** :
  - *Filtre par département* : sélection dynamique d'un ou plusieurs départements.
  - *Filtre par tranche de population en 1911* : 4 tranches cumulables (< 500 hab., 500 à 2 000 hab., 2 000 à 10 000 hab., > 10 000 hab.).
  - *Case d'exclusion de l'Alsace-Moselle* (cochée par défaut) : préserve la justesse de l'analyse, ces territoires étant rattachés à l'Empire allemand en 1914.
- **Un bandeau résumé dynamique** : recalcule instantanément le nombre de communes filtrées, le total de soldats décédés et le taux global pour 1 000 habitants de la sélection.
- **Une carte choroplèthe interactive multi-échelles** :
  - *Vue d'ensemble* : affichage des contours départementaux colorés par tranche de taux.
  - *Zoom dynamique* : au-delà du niveau de zoom 8, la carte bascule automatiquement vers l'affichage précis des polygones communaux.
  - *Animation chronologique mensuelle* : un curseur temporel avec bouton Lecture/Pause permet de revivre l'évolution mois par mois des pertes du conflit (août 1914 à décembre 1918).
  - *Infobulles enrichies* : nom, population 1911, morts et taux pour 1 000 habitants.
- **Trois visualisations synchronisées** :
  1. *Histogramme des morts par année de décès* : répartition temporelle des pertes de 1914 à 1919 pour les communes sélectionnées.
  2. *Graphique à barres par tranche de taille* : compare le taux de pertes selon la taille de la commune.
  3. *Nuage de points et régression OLS (ruralité)* : analyse la relation entre part de population rurale et taux de pertes par département, avec droite de tendance (Moindres Carrés Ordinaires) et affichage du coefficient de corrélation linéaire de Pearson $r$.
- **Le module Face-à-face territorial** :
  - Sélection bilatérale de deux entités (deux départements, ou un département face à la France entière de référence).
  - Deux cartes de situation synchronisées.
  - Histogrammes annuels comparatifs et répartition par tranche de taille.
  - Synthèses textuelles automatisées générées par `src/pages/comparaison/interpretations.py` : écart absolu de taux, rang national du département, année la plus meurtrière, commune la plus lourdement touchée et âge médian des soldats au décès.

#### 3. Page À propos (`/about`)
Documentation intégrée détaillant le contexte historiographique, les sources de données ouvertes, les choix de normalisation statistique et les biais inhérents aux sources historiques.

---

### Les chiffres clés et leur interprétation

| Indicateur | Valeur métropolitaine | Interprétation |
| :--- | :--- | :--- |
| **Pertes rattachées** | **1 200 370 soldats** | Soldats « Morts pour la France » nés en métropole et rattachés avec certitude à une commune. |
| **Communes métropolitaines** | **32 992 communes** | Communes ayant un recensement valide en 1911 et hors Alsace-Moselle. |
| **Taux national moyen** | **30,3 ‰ (3,03 %)** | Soit environ 3 soldats tués pour 100 habitants recensés en 1911. |
| **Âge médian au décès** | **27 ans** | Moitié des soldats morts avant 27 ans, reflet de la mobilisation massive des jeunes classes. |
| **Année la plus meurtrière** | **1915 (325 341 morts)** | Offensives de Champagne et d'Artois ; 1914 compte 291 810 morts en seulement 5 mois. |

---

### Commandes de test et de qualité

L'intégralité du projet est couverte par une suite de tests unitaires et vérifiée par des linters stricts :

```bash
# Exécution de l'ensemble des 137 tests unitaires
uv run pytest

# Vérification du style et formatage du code
uv run ruff check
uv run ruff format --check

# Vérification stricte du typage statique
uv run mypy --strict main.py config.py src tests

# Analyse de conformité Pylint (note cible : 10.00/10)
uv run pylint $(git ls-files '*.py')
```

---

## Data

### Sources de données

Le projet croise six jeux de données ouverts et officiels, avec des URLs de téléchargement direct pérennes :

| Source | Organisme | Format | Colonnes exploitées | Volumétrie | URL de téléchargement direct |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Morts pour la France (Base Brute)** | Ministère des Armées (Mémoire des Hommes) | 2 archives ZIP (CSV) | `lien_ark_fiche`, `id_mention_intitule`, `naissance_jour_mois_annee`, `id_naissance_lieu_intitule`, `id_naissance_departement_intitule`, `deces_jour_mois_annee`, `id_grade_intitule` | ~1,4 million de lignes (2 × 65 Mo compressés) | [Archive 1](https://www.memoiredeshommes.defense.gouv.fr/_recherche-images/download/38333/fichier/1461/0)<br>[Archive 2](https://www.memoiredeshommes.defense.gouv.fr/_recherche-images/download/38333/fichier/1462/0) |
| **Annotations collaboratives** | Ministère des Armées (Mémoire des Hommes) | 2 archives ZIP (CSV) | `lien_ark_fiche`, `naissance_jour_mois_annee`, `id_naissance_lieu_intitule`, `deces_jour_mois_annee` | ~480 000 fiches annotées | [Archive 1](https://www.memoiredeshommes.defense.gouv.fr/_recherche-images/download/38333/fichier/1463/0)<br>[Archive 2](https://www.memoiredeshommes.defense.gouv.fr/_recherche-images/download/38333/fichier/1464/0) |
| **Cassini & Recensement 1911** | EHESS / Des villages de Cassini aux communes d'aujourd'hui | Fichier CSV direct | `insee`, `pop1911`, `x_l93`, `y_l93`, `nom` | 36 000 communes (~2,8 Mo) | [Fichier direct EHESS](https://didomena.ehess.fr/downloads/kd17cw827) |
| **Code Officiel Géographique (COG 2021)** | INSEE | 2 archives ZIP (CSV) | `COM`, `DEP`, `LIBELLE`, `TYPECOMMUNE`, mouvements historiques | ~40 000 communes (~1,2 Mo) | [commune2021-csv.zip](https://www.insee.fr/fr/statistiques/fichier/5057840/commune2021-csv.zip)<br>[mvtcommune2021-csv.zip](https://www.insee.fr/fr/statistiques/fichier/5057840/mvtcommune2021-csv.zip) |
| **Contours GeoJSON des communes (1000m)** | IGN / Etalab (data.gouv.fr) | GeoJSON compressé GZIP | `code`, `nom`, coordonnées géométriques GeoJSON | 35 000 polygones (~14 Mo) | [communes-1000m.geojson.gz](https://etalab-datasets.geo.data.gouv.fr/contours-administratifs/2021/geojson/communes-1000m.geojson.gz) |
| **Contours GeoJSON des départements (1000m)** | IGN / Etalab (data.gouv.fr) | GeoJSON compressé GZIP | `code`, `nom`, coordonnées géométriques GeoJSON | 101 polygones (~650 Ko) | [departements-1000m.geojson.gz](https://etalab-datasets.geo.data.gouv.fr/contours-administratifs/2021/geojson/departements-1000m.geojson.gz) |

---

### Pipeline de transformation des données

Le traitement des données est orchestré par `src/utils/clean_data.py` en plusieurs étapes rigoureusement validées :

1. **Sauvegarde des tables brutes (`raw_*`)** : chaque fichier téléchargé est d'abord conservé tel quel dans la base SQLite (`raw_mpf`, `raw_annotations`, `raw_cassini`, `raw_insee_communes`, `raw_insee_mouvements`).
2. **Filtrage des soldats** : exclusion des fiches sans mention « Mort pour la France » et des fiches avec mention de survie.
3. **Complétion collaborative** : fusion sur `lien_ark_fiche` pour combler les dates de naissance et de décès manquantes à l'aide des annotations collaboratives.
4. **Réconciliation toponymique et appariement communal** :
   - Normalisation regex des noms de communes (suppression des tirets, apostrophes, majuscules, articles initiaux et accents).
   - Rattachement des anciens départements fusionnés ou scindés (la Seine `75` et la Seine-et-Oise `78` éclatées en `75, 91, 92, 93, 94, 95`).
   - Appariement successif : par nom exact et département, par nom sans article, puis par recherche dans les communes historiques de l'INSEE.
5. **Géocodage et conversion géodésique** : projection des coordonnées Lambert 93 en coordonnées WGS84 (latitude/longitude) via `pyproj`.
6. **Validation déclarative Pydantic & SQLAlchemy ORM** : vérification des schémas (`CommuneSchema`), bornes numériques et validation par regex du code INSEE (incluant la Corse `2A/2B`).
7. **Agrégation communale et calcul des indicateurs** :
   - Nombre de soldats morts par commune.
   - Calcul du taux pour 1 000 habitants : $\text{taux} = 1000 \times \frac{\text{morts}}{\text{population 1911}}$.
   - Marquage de l'Alsace-Moselle (`annexee_1914 = True` pour départements 67, 68, 57).
   - Enregistrement des tables finales `cleaned` et `communes`.

---

### Mode 100 % hors ligne

La base `data/db.sqlite` constitue le référentiel unique et persistant du dashboard. Une fois construite :
- Le fichier `data/db.sqlite` est conservé localement (exclu de Git par le `.gitignore`).
- L'application `main.py` démarre sans jamais solliciter de connexion Internet (validé par le test unitaire `test_demarrage_hors_ligne` qui interdit formellement les appels `requests.get`).

---

## Developer Guide

### Architecture du projet

```
projet-data/
├── main.py                  # Point d'entrée de l'application Dash
├── config.py                # Constantes, chemins, URLs, paramètres d'affichage
├── pyproject.toml           # Dépendances du projet et configuration des outils
├── data/
│   ├── raw/                 # Données brutes téléchargées (non versionnées)
│   └── db.sqlite            # Base SQLite locale nettoyée (non versionnée)
├── src/
│   ├── models.py            # Modèles déclaratifs SQLAlchemy ORM (Commune)
│   ├── schemas.py           # Schémas de validation déclaratifs Pydantic v2
│   ├── components/          # Composants réutilisables Dash et graphiques Plotly
│   │   ├── barres_tranches.py  # Graphique à barres par tranche de taille de commune
│   │   ├── carte.py            # Carte choroplèthe interactive Folium multi-échelles
│   │   ├── face_a_face.py      # Module de comparaison bilatérale territoriale
│   │   ├── filtres.py          # Bandeau de sélection des filtres interactifs
│   │   ├── footer.py           # Pied de page harmonisé
│   │   ├── header.py           # En-tête standardisé de l'application
│   │   ├── histogramme.py      # Distribution des taux de mortalité communaux
│   │   ├── navbar.py           # Barre de navigation entre les trois pages
│   │   └── ruralite.py         # Régression OLS part rurale vs taux et corrélation
│   ├── pages/               # Définition des 3 pages de l'application
│   │   ├── home.py             # Page d'accueil et indicateurs nationaux clés
│   │   ├── about.py            # Page À propos : contexte, méthode et sources
│   │   └── comparaison/        # Page de comparaison analytique
│   │       ├── layout.py           # Assemblage des composants de la page
│   │       ├── callbacks.py        # Callbacks réactifs de mise à jour Dash
│   │       └── interpretations.py  # Génération dynamique des observations textuelles
│   └── utils/               # Outils utilitaires et pipeline de données
│       ├── get_data.py         # Téléchargement robuste et extraction des sources
│       ├── clean_data.py       # Pipeline de nettoyage, géocodage et validation
│       └── common_functions.py # Requêtes SQLite, filtres et fonctions statistiques
└── tests/                   # Suite de 137 tests unitaires pytest
    ├── conftest.py             # Fixtures de test partagées (communes, soldats, GeoJSON)
    ├── test_about.py           # Tests du contenu de la page À propos
    ├── test_clean_data.py      # Tests du pipeline de nettoyage et de jointure
    ├── test_common_functions.py# Tests des requêtes et calculs statistiques
    ├── test_comparaison.py     # Tests de la page comparaison et de ses callbacks
    ├── test_components.py      # Tests des figures Plotly et de la régression OLS
    ├── test_get_data.py        # Tests du téléchargement et extraction zip
    ├── test_home.py            # Tests de la cohérence des chiffres clés de l'accueil
    ├── test_interpretations.py # Tests des synthèses textuelles automatisées
    ├── test_main.py            # Tests du serveur Dash, routage 404 et mode hors ligne
    ├── test_models_schemas.py  # Tests des modèles SQLAlchemy et validateurs Pydantic
    └── test_navbar.py          # Tests de la barre de navigation et état actif
```

---

### Diagramme Mermaid du pipeline de données

```mermaid
flowchart TD
    subgraph Sources ["Sources ouvertes (data.gouv.fr, Ministère des Armées, INSEE, EHESS)"]
        S1["Morts pour la France (archives ZIP)"]
        S2["Annotations collaboratives (archives ZIP)"]
        S3["Cassini 1911 (CSV)"]
        S4["COG INSEE 2021 (ZIP)"]
        S5["Contours GeoJSON (GZIP)"]
    end

    subgraph Acquisition ["Acquisition : get_data.py"]
        D1["Téléchargement robuste & reprise"]
        D2["Extraction des CSV dans data/raw/"]
    end

    subgraph StockageRaw ["SQLite : Tables Raw brutes"]
        R1[("raw_mpf")]
        R2[("raw_annotations")]
        R3[("raw_cassini")]
        R4[("raw_insee_communes")]
        R5[("raw_insee_mouvements")]
    end

    subgraph Transformation ["Nettoyage & Validation : clean_data.py"]
        T1["Filtrage Mort pour la France"]
        T2["Complétion des dates manquantes"]
        T3["Réconciliation toponymique regex"]
        T4["Rattachement Seine / Seine-et-Oise"]
        T5["Conversion Lambert 93 vers WGS84 (pyproj)"]
        T6["Validation déclarative Pydantic & SQLAlchemy"]
        T7["Agrégation communale & calcul des taux"]
    end

    subgraph BaseFinale ["Base SQLite finale : data/db.sqlite"]
        F1[("cleaned : Soldats rattachés")]
        F2[("communes : Données géoréférencées")]
    end

    subgraph Application ["Dashboard Dash : main.py"]
        App["Serveur Dash (Mode 100% Hors ligne)"]
    end

    S1 & S2 & S3 & S4 & S5 --> D1 --> D2
    D2 --> R1 & R2 & R3 & R4 & R5
    R1 & R2 & R3 & R4 & R5 --> T1 --> T2 --> T3 --> T4 --> T5 --> T6 --> T7
    T7 --> F1 & F2
    F1 & F2 --> App
```

---

### Diagramme Mermaid multipages et routage Dash

```mermaid
flowchart TD
    subgraph Client ["Navigateur Web (Utilisateur)"]
        URL["dcc.Location (Changement d'URL)"]
    end

    subgraph Routage ["main.py : Callback d'aiguillage"]
        Aiguilleur{"URL demandée ?"}
        Nav["src/components/navbar.py (Mise à jour du lien actif)"]
    end

    subgraph Pages ["Pages du Dashboard"]
        P_Home["/ : src/pages/home.py (Accueil, Chiffres clés)"]
        P_Comp["/comparaison : src/pages/comparaison/layout.py"]
        P_About["/about : src/pages/about.py (Méthodologie & Sources)"]
        P_404["Autre : Message d'erreur 404"]
    end

    subgraph CallbacksComp ["Callbacks réactifs de /comparaison"]
        CB1["mettre_a_jour (Filtres, Résumé, Carte Folium, Barres, Histogramme, Ruralité OLS)"]
        CB2["mettre_a_jour_face_a_face (Comparaison bilatérale, Cartes miroir, Observations)"]
    end

    URL --> Aiguilleur
    Aiguilleur -->|'/'| P_Home
    Aiguilleur -->|'/comparaison'| P_Comp
    Aiguilleur -->|'/about'| P_About
    Aiguilleur -->|Inconnu| P_404
    Aiguilleur -.-> Nav

    P_Comp --> CB1 & CB2
```

---

### Guide d'extension du projet

#### 1. Ajouter un nouveau composant graphique
1. Créez un module dans `src/components/nouveau_composant.py`.
2. Définissez une fonction de rendu retournant un composant Dash (`dcc.Graph` ou `html.Div`), avec une docstring normalisée au format du cours (`Args:`, `Returns:`).
3. Intégrez le composant dans `src/pages/comparaison/layout.py`.
4. Ajoutez la logique d'actualisation correspondante dans `src/pages/comparaison/callbacks.py`.
5. Rédigez le test unitaire associé dans `tests/test_components.py`.

#### 2. Ajouter une nouvelle page
1. Créez votre fichier de page dans `src/pages/nouvelle_page.py` avec une fonction `creer_page(...)`.
2. Déclarez la nouvelle route dans `PAGES` dans `src/components/navbar.py`.
3. Ajoutez la branche correspondante dans la fonction `afficher_page` de `main.py`.
4. Complétez les tests de routage dans `tests/test_main.py` et `tests/test_navbar.py`.

#### 3. Ajouter une nouvelle source de données
1. Ajoutez les constantes d'URL et de chemin dans `config.py`.
2. Déclarez la fonction de téléchargement dans `src/utils/get_data.py`.
3. Créez la table brute `raw_*` correspondante et intégrez la transformation dans `src/utils/clean_data.py`.
4. Mettez à jour les modèles SQLAlchemy dans `src/models.py` et les schémas Pydantic dans `src/schemas.py`.

---

### Outils de développement et linters

Pour préserver la qualité irréprochable du projet :

- **Tests unitaires** : `uv run pytest` (137 tests, exécution en moins de 10 secondes).
- **Linter & Formateur Ruff** : `uv run ruff check` et `uv run ruff format --check` (configuration stricte à 79 caractères par ligne).
- **Typage statique Mypy** : `uv run mypy --strict main.py config.py src tests` (aucun type `Any` implicite toléré).
- **Audit de qualité Pylint** : `uv run pylint $(git ls-files '*.py')` avec un score parfait maintenu à **10.00/10**.

---

## Rapport d'analyse

### Disparités géographiques

La cartographie des taux de pertes révèle des fractures spatiales majeures sur le territoire métropolitain :

| Rang | Département | Taux de pertes | Profil territorial |
| :---: | :--- | :---: | :--- |
| **1** | **Lozère (48)** | **50,5 ‰ (5,05 %)** | Département rural et montagneux du Massif central |
| **2** | **Mayenne (53)** | **44,0 ‰ (4,40 %)** | Ouest agricole bocager |
| **3** | **Vendée (85)** | **43,1 ‰ (4,31 %)** | Ouest agricole bocager |
| **4** | **Côtes-du-Nord (22)** | **42,4 ‰ (4,24 %)** | Bretagne rurale et maritime |
| **5** | **Ardèche (07)** | **41,4 ‰ (4,14 %)** | Massif central rural |

À l'inverse, les départements urbains et industriels enregistrent des taux très inférieurs : Bouches-du-Rhône, avec 16,3 ‰ (1,63 %), Rhône, avec 17,9 ‰ (1,79 %), Paris, avec 21,4 ‰ (2,14 %). Les départements d'Alsace-Moselle — Bas-Rhin à 2,4 ‰ (0,24 %), Haut-Rhin à 2,8 ‰ (0,28 %), Moselle à 3,3 ‰ (0,33 %) — présentent des taux artificiellement bas en raison de leur incorporation dans l'armée allemande en 1914.

---

### Taille de commune : villes contre campagnes

Le calcul des taux pondérés par tranche de population en 1911 démontre une relation inversement proportionnelle entre la taille de la commune et l'intensité des pertes :

| Tranche de population en 1911 | Taux moyen pondéré | Interprétation sociologique |
| :--- | :---: | :--- |
| **Moins de 500 habitants** | **38,9 ‰ (3,89 %)** | Villages très durement touchés, réservoir principal de l'infanterie |
| **De 500 à 2 000 habitants** | **37,5 ‰ (3,75 %)** | Bourgs ruraux et petites communes agricoles |
| **De 2 000 à 10 000 habitants** | **30,8 ‰ (3,08 %)** | Petites villes et centres d'artisanat |
| **Plus de 10 000 habitants** | **20,1 ‰ (2,01 %)** | Grandes agglomérations urbaines et industrielles |

Cette surmortalité rurale s'explique par trois facteurs majeurs :
1. **L'affectation militaire** : les paysans et ouvriers agricoles ont été massivement versés dans l'infanterie, arme de première ligne subissant plus de 80 % des pertes totales.
2. **Le statut d'affecté spécial** : les ouvriers qualifiés des grands centres urbains ont été rappelés du front à partir de 1915 pour faire tourner l'industrie de guerre et les usines d'armement.
3. **Le biais d'enregistrement** : la statistique se fondant sur la commune de naissance, les jeunes adultes ayant quitté leur village natal pour travailler en ville avant 1914 sont comptabilisés dans le tribut de leur commune d'origine.

---

### Morts par année de décès

| Année | Pertes enregistrées | Événements majeurs du conflit |
| :---: | :---: | :--- |
| **1914** | **291 810** | Bataille des Frontières, retraite et Bataille de la Marne (taux quotidien record sur 5 mois) |
| **1915** | **325 341** | Année la plus sanglante de la guerre : offensives d'Artois et de Champagne |
| **1916** | **228 586** | Bataille d'usure de Verdun et offensive de la Somme |
| **1917** | **138 388** | Offensive du Chemin des Dames, crise morale et réorganisation |
| **1918** | **209 693** | Grandes offensives allemandes du printemps et contre-offensive victorieuse des Alliés |
| **1919** | **17 482** | Décès consécutifs aux blessures de guerre, gazages ou épidémie de grippe espagnole |

---

### Comparaison avec l'historiographie

Les travaux démographiques de référence (notamment ceux de l'Institut National d'Études Démographiques - INED) évaluent entre 1,3 et 1,4 million le total des militaires français morts pendant la Première Guerre mondiale. Notre corpus métropolitain consolidé (**1 200 370 soldats** nés en métropole et géoréférencés avec certitude) corrobore étroitement ces estimations en isolant la part métropolitaine du tribut impérial.

---

## Copyright & Attributions

Je déclare sur l'honneur que le code fourni a été produit par nous-mêmes, éventuellement avec l'aide de l'IA, à l'exception des lignes ci-dessous. Toute ligne non déclarée ci-dessous est réputée être produite par les auteurs du projet.

Nous avons utilisé une IA (Claude, d'Anthropic) comme assistant sur certaines parties du projet.

| Élément | Où (fichier) | Source (URL de la documentation officielle) | Explication de la syntaxe |
| :--- | :--- | :--- | :--- |
| **Plotly : `px.histogram`** | `src/components/histogramme.py:22` | https://plotly.com/python/histograms/ | Génération d'un histogramme de distribution continue discrétisée en tranches de valeurs (`nbins=50`, `range_x=(0, 120)`). |
| **Plotly : `px.bar`** | `src/components/barres_tranches.py:20`, `src/components/face_a_face.py:297, 361`, `src/components/morts_par_annee.py:20` | https://plotly.com/python/bar-charts/ | Construction de graphiques en barres verticales avec groupement ou facettage territorial. |
| **Plotly : `update_traces`** | `src/components/barres_tranches.py:36`, `src/components/histogramme.py:32`, `src/components/morts_par_annee.py:35`, `src/components/ruralite.py:61` | https://plotly.com/python/creating-and-updating-figures/#updating-figure-traces | Mise à jour vectorielle par lot des propriétés visuelles et des infobulles (`hovertemplate`, `marker_opacity`, `textposition`). |
| **Plotly : `update_xaxes`** | `src/components/face_a_face.py:324, 388` | https://plotly.com/python/axes/ | Configuration globale des propriétés d'axe horizontal (libellé explicite `title_text`) sur une figure facettée. |
| **Plotly : `update_yaxes`** | `src/components/face_a_face.py:323, 387` | https://plotly.com/python/axes/ | Ciblage et modification sélective d'un axe vertical secondaire via le filtre positionnel `col=1`. |
| **Plotly : `add_vline`** | `src/components/histogramme.py:38` | https://plotly.com/python/horizontal-vertical-shapes/ | Tracé d'une ligne de repère verticale pointillée accompagnée d'une annotation textuelle descriptive. |
| **Plotly : `add_trace`** | `src/components/ruralite.py:77` | https://plotly.com/python/creating-and-updating-figures/#adding-traces | Ajout impératif d'une couche graphique supplémentaire (`go.Scatter` pour la droite de régression) sur une figure existante. |
| **Plotly : `add_annotation`** | `src/components/ruralite.py:95` | https://plotly.com/python/text-and-annotations/ | Incrustation d'un bloc de texte informatif statique (coefficient de corrélation de Pearson) aux coordonnées du canvas. |
| **Plotly : `for_each_annotation`** | `src/components/face_a_face.py:322, 386` | https://plotly.com/python/facet-plots/ | Parcours et réécriture par fonction lambda des étiquettes d'en-tête générées par le facettage Plotly Express. |
| **Plotly : `color_discrete_map`** | `src/components/face_a_face.py:303, 367` | https://plotly.com/python/discrete-color/ | Mappage explicite clé-valeur assignant des couleurs institutionnelles précises (`GARANCE`, `BLEU_HORIZON`) à chaque territoire. |
| **Plotly : `category_orders`** | `src/components/face_a_face.py:304, 368` | https://plotly.com/python/categorical-axes/ | Dictionnaire imposant l'ordre chronologique et logique de restitution des catégories sur les axes facettés. |
| **Plotly : `text_auto`** | `src/components/barres_tranches.py:24`, `src/components/morts_par_annee.py:24` | https://plotly.com/python/bar-charts/#bar-chart-with-labels | Formatage automatique des valeurs chiffrées incrustées directement sur ou au-dessus des barres (`,.0f`, `.1f`). |
| **Plotly : `hovertemplate`** | `src/components/barres_tranches.py:40`, `src/components/face_a_face.py:326, 392`, `src/components/histogramme.py:34`, `src/components/ruralite.py:62` | https://plotly.com/python/hover-text-and-formatting/ | Gabarit de formatage des infobulles au survol avec variables de substitution (`%{x}`, `%{y:.1f}`) et suppression de la boîte latérale (`<extra></extra>`). |
| **Plotly : `update_layout`** | `src/components/face_a_face.py:311, 377`, `src/components/histogramme.py:36`, `src/components/morts_par_annee.py:41`, `src/components/ruralite.py:36, 105` | https://plotly.com/python/creating-and-updating-figures/#updating-figure-layouts | Modification par lot des attributs de mise en page d'une figure (marges, séparateurs, bargap, axes). |
| **Plotly : `bargap`** | `src/components/histogramme.py:36` | https://plotly.com/python/reference/layout/#layout-bargap | Espacement relatif entre les barres d'un histogramme (`bargap=0.08`). |
| **Plotly : `template`** | `src/components/barres_tranches.py:34`, `src/components/face_a_face.py:312, 378`, `src/components/histogramme.py:30`, `src/components/morts_par_annee.py:33`, `src/components/ruralite.py:27, 57` | https://plotly.com/python/templates/ | Application d'un thème visuel global personnalisé (polices, couleurs d'arrière-plan, grilles) à une figure. |
| **Plotly : `textposition`, `cliponaxis`, `texttemplate`** | `src/components/barres_tranches.py:37-39`, `src/components/morts_par_annee.py:34-36` | https://plotly.com/python/bar-charts/#bar-chart-with-labels | Configuration des étiquettes de barres : positionnement extérieur (`textposition="outside"`), rognage désactivé (`cliponaxis=False`) et gabarit (`texttemplate="%{y:.1f}"`). |
| **Plotly : `hoverinfo`, `showlegend`** | `src/components/face_a_face.py:313, 379`, `src/components/ruralite.py:80, 81` | https://plotly.com/python/figure-labels/ | Contrôle d'affichage désactivant l'infobulle d'une trace (`hoverinfo="skip"`) ou masquant sa légende (`showlegend=False`). |
| **Dash : `dcc.Location`** | `main.py:164` | https://dash.plotly.com/dash-core-components/location | Composant d'écoute et d'interaction avec la barre d'adresse du navigateur Web pour le routage multipages. |
| **Dash : `dcc.Link`** | `main.py:127`, `src/components/header.py:28`, `src/components/navbar.py:25`, `src/pages/home.py:88, 128` | https://dash.plotly.com/dash-core-components/link | Liens hypertexte applicatifs permettant la navigation sans rechargement complet de la page (Single Page Application). |
| **Dash : `dcc.Loading`** | `src/pages/comparaison/layout.py:194` | https://dash.plotly.com/dash-core-components/loading | Composant enveloppant affichant un indicateur circulaire de chargement animé pendant le rendu des callbacks. |
| **Dash : `dcc.Checklist`** | `src/components/filtres.py:64` | https://dash.plotly.com/dash-core-components/checklist | Composant de sélection par cases à cocher multiples avec mise en page personnalisée (`inline=True`). |
| **Dash : `clearable`** | `src/components/face_a_face.py:633, 642`, `src/components/filtres.py:36` | https://dash.plotly.com/dash-core-components/dropdown | Paramètre booléen de `dcc.Dropdown` activant ou désactivant la possibilité de vider la sélection (`clearable=False`). |
| **Dash : `suppress_callback_exceptions`** | `main.py:160` | https://dash.plotly.com/urls | Configuration globale autorisant la définition de callbacks ciblant des identifiants non présents dans le DOM initial. |
| **Dash : `config` de `dcc.Graph`** | `src/components/face_a_face.py:661, 672`, `src/pages/comparaison/layout.py:145` | https://dash.plotly.com/dash-core-components/graph | Dictionnaire de configuration de la barre d'outils et du redimensionnement dynamique (`responsive`, `displayModeBar`). |
| **Dash : `app.run`** | `main.py:277` | https://dash.plotly.com/reference | Point d'entrée standard de démarrage du serveur WSGI intégré (`app.run(host=..., port=..., debug=...)`). |
| **Dash : Import groupé `Dash, dcc, html`** | `main.py:12`, `src/pages/`, `src/components/` | https://dash.plotly.com/ | Importation modulaire groupée depuis l'espace de noms racine `dash` (syntaxe moderne Dash 2+). |
| **Python : `gzip`** | `src/utils/common_functions.py:4, 222, 236` | https://docs.python.org/3/library/gzip.html | Décompression directe de flux compressés `gzip.open()` pour la lecture des fichiers GeoJSON volumineux. |
| **Python : `zipfile`** | `src/utils/get_data.py:3, 67, 100` | https://docs.python.org/3/library/zipfile.html | Manipulation, inspection et extraction sélective d'archives compressées `ZipFile.extractall()` sans dépendance externe. |
| **Python : `pathlib.Path`** | `config.py:3`, `main.py`, `src/utils/clean_data.py`, `src/utils/get_data.py` | https://docs.python.org/3/library/pathlib.html | Manipulation orientée objet des chemins système (`Path.mkdir()`, `Path.unlink()`, `Path.exists()`, opérateur `/`). |
| **Python : `logging`** | `config.py:7`, `main.py:3`, `src/components/carte.py:5` | https://docs.python.org/3/library/logging.html | Gestionnaire de journalisation hiérarchique avec filtrage des niveaux d'alerte (`getLogger()`, `setLevel()`, `warning()`). |
| **Python : `webbrowser`** | `main.py:8, 240` | https://docs.python.org/3/library/webbrowser.html | Contrôleur d'ouverture automatique de l'URL locale dans le navigateur Web standard de l'utilisateur (`webbrowser.open`). |
| **Python : `threading`** | `main.py:7, 274` | https://docs.python.org/3/library/threading.html | Programmation d'une tâche différée asynchrone non bloquante sur un fil d'exécution séparé via `threading.Timer`. |
| **Python : `subprocess`** | `main.py:6, 238` | https://docs.python.org/3/library/subprocess.html | Exécution contrôlée de commandes système externes (`subprocess.run(["explorer.exe", url])` sous environnement WSL). |
| **Python : `shutil`** | `main.py:5, 236` | https://docs.python.org/3/library/shutil.html | Résolution et vérification de la présence d'un binaire exécutable dans le PATH système via `shutil.which`. |
| **Python : `os.environ`** | `main.py:274` | https://docs.python.org/3/library/os.html#os.environ | Lecture d'une variable d'environnement, ici pour n'ouvrir le navigateur qu'une seule fois quand le serveur Dash redémarre en mode debug. |
| **Python : `typing.cast`** | `src/components/carte.py:6`, `tests/conftest.py:5` | https://docs.python.org/3/library/typing.html#typing.cast | Conversion statique forcée de type destinée au validateur Mypy sans effet à l'exécution. |
| **Python : `typing.Any`** | `src/components/face_a_face.py:4`, `src/pages/comparaison/layout.py:4`, `src/utils/common_functions.py:10` | https://docs.python.org/3/library/typing.html#typing.Any | Spécificateur statique représentant une valeur acceptant n'importe quel type pour le typage strict Mypy. |
| **Python : `collections.abc.Callable`** | `src/components/carte.py:4`, `src/components/filtres.py:4` | https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable | Typage statique générique d'objets exécutables (fonctions, closures ou lambdas). |
| **Python : Syntaxe `tuple[...]`** | `src/schemas.py:66`, `src/utils/clean_data.py:246` | https://docs.python.org/3/library/typing.html | Annotation paramétrique native décrivant les types stricts de chaque position d'un tuple (`tuple[int, int]`). |
| **Python : `isinstance`** | `src/models.py:74, 98`, `src/pages/comparaison/interpretations.py:245`, `tests/test_models_schemas.py:92` | https://docs.python.org/3/library/functions.html#isinstance | Vérification dynamique de l'appartenance d'un objet instancié à une classe ou à un tuple de classes. |
| **Pandas : `isin`** | `src/components/face_a_face.py:159`, `src/utils/clean_data.py:35, 37` | https://pandas.pydata.org/docs/reference/api/pandas.Series.isin.html | Filtrage booléen vectoriel sélectionnant les enregistrements dont la valeur figure dans un ensemble ou une série. |
| **Pandas : `dropna`** | `src/components/face_a_face.py:116`, `src/pages/comparaison/interpretations.py:136`, `src/utils/clean_data.py:433` | https://pandas.pydata.org/docs/reference/api/pandas.Series.dropna.html | Élimination vectorielle des données manquantes (`NaN`) dans une série avant calcul statistique. |
| **Pandas : `notna`** | `src/pages/comparaison/interpretations.py:173`, `src/utils/clean_data.py:513, 529` | https://pandas.pydata.org/docs/reference/api/pandas.Series.notna.html | Masque booléen vectoriel identifiant les cellules contenant des valeurs définies non nulles. |
| **Pandas : `isna`** | `src/utils/clean_data.py:328, 362` | https://pandas.pydata.org/docs/reference/api/pandas.Series.isna.html | Masque booléen vectoriel détectant la présence de valeurs nulles ou manquantes (`None`, `NaN`). |
| **Pandas : `fillna`** | `src/components/face_a_face.py:119`, `src/utils/clean_data.py:300` | https://pandas.pydata.org/docs/reference/api/pandas.Series.fillna.html | Substitution vectorielle des données manquantes par une valeur fixe scalaire ou une série alignée. |
| **Pandas : `where`** | `src/utils/clean_data.py:346, 514, 553, 561` | https://pandas.pydata.org/docs/reference/api/pandas.Series.where.html | Remplacement conditionnel d'éléments lorsqu'une condition booléenne donnée s'évalue à Faux. |
| **Pandas : `merge`** | `src/utils/clean_data.py:93, 222, 280, 365, 436, 451, 577` | https://pandas.pydata.org/docs/reference/api/pandas.merge.html | Jointure relationnelle entre deux DataFrames avec spécification des clés (`on=`) et du mode (`how='left'`). |
| **Pandas : `iloc`** | `src/components/face_a_face.py:436, 522`, `src/pages/comparaison/interpretations.py:233, 474` | https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.iloc.html | Indexation et extraction par positionnement entier direct d'une ligne ou d'une série au sein d'un DataFrame. |
| **Pandas : `drop`** | `src/utils/clean_data.py:100, 310, 484` | https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.drop.html | Suppression explicite de colonnes nommées ou d'index étiquetés au sein d'un DataFrame (`axis=1`). |
| **Pandas : `round`** | `src/components/carte.py:151`, `src/components/filtres.py:112` | https://pandas.pydata.org/docs/reference/api/pandas.Series.round.html | Arrondi numérique vectorisé des valeurs flottantes d'une série Pandas à un nombre défini de décimales. |
| **Pandas : `copy`** | `src/components/carte.py:648`, `src/utils/clean_data.py:299, 361, 510, 549` | https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.copy.html | Duplication profonde d'un DataFrame pour garantir l'indépendance mémoire et éviter tout effet de bord. |
| **Pandas : `to_numeric`** | `src/components/face_a_face.py:102`, `src/utils/clean_data.py:432, 511` | https://pandas.pydata.org/docs/reference/api/pandas.to_numeric.html | Conversion sécurisée de données textuelles vers le type numérique entier ou flottant le plus adapté. |
| **Pandas : `to_sql`** | `src/utils/clean_data.py:603, 607`, `src/utils/get_data.py:169, 180, 191, 203` | https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_sql.html | Écriture sérialisée et insertion directe d'un DataFrame au sein d'une table relationnelle SQL. |
| **Pandas : `drop_duplicates`** | `src/components/filtres.py:109`, `src/utils/clean_data.py:100, 269, 357, 435` | https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.drop_duplicates.html | Élimination vectorielle des lignes en double sur un sous-ensemble défini de colonnes (`subset=`). |
| **Pandas : `set_index`** | `tests/test_clean_data.py:296`, `src/components/face_a_face.py:433` | https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.set_index.html | Définition d'une ou plusieurs colonnes existantes en tant qu'index étiqueté principal du DataFrame. |
| **Pandas : `map`** | `src/components/carte.py:650` | https://pandas.pydata.org/docs/reference/api/pandas.Series.map.html | Transformation vectorielle des éléments d'une série par correspondance clé-valeur avec un dictionnaire. |
| **Pandas : `pd.NA`** | `src/utils/clean_data.py:148, 162, 538` | https://pandas.pydata.org/docs/user_guide/missing_data.html#missing-data-na | Sentinelle scalaire standardisée de Pandas représentant une donnée absente indépendamment de son type. |
| **Pandas : Opérateur `~`** | `src/utils/clean_data.py:347, 483, 584`, `src/utils/common_functions.py:342` | https://pandas.pydata.org/docs/user_guide/indexing.html#boolean-indexing | Opérateur bitwise d'inversion logique appliqué à un masque booléen vectoriel Pandas. |
| **Python : `removeprefix`** | `src/components/face_a_face.py:45` | https://docs.python.org/3/library/stdtypes.html#str.removeprefix | Méthode native de chaîne retirant un préfixe spécifique s'il est présent au début. |
| **Python : `removesuffix`** | `src/components/face_a_face.py:47` | https://docs.python.org/3/library/stdtypes.html#str.removesuffix | Méthode native de chaîne retirant un suffixe spécifique s'il est présent à la fin. |
| **Pandas : `.str.replace(regex=True)`** | `src/utils/clean_data.py:115-125` | https://pandas.pydata.org/docs/reference/api/pandas.Series.str.replace.html | Nettoyage vectoriel par substitution de motifs d'expressions régulières sur une colonne de type chaîne. |
| **Pandas : `.str.fullmatch`** | `src/utils/clean_data.py:39, 53` | https://pandas.pydata.org/docs/reference/api/pandas.Series.str.fullmatch.html | Validation stricte vectorielle vérifiant la correspondance intégrale d'une chaîne avec une expression régulière. |
| **Pandas : `.str.normalize`** | `src/utils/clean_data.py:113` | https://pandas.pydata.org/docs/reference/api/pandas.Series.str.normalize.html | Normalisation typographique Unicode (`NFKD`) permettant la suppression des diacritiques et accents. |
| **Pandas : `split(expand=True)`** | `src/utils/clean_data.py:413` | https://pandas.pydata.org/docs/reference/api/pandas.Series.str.split.html | Décomposition d'une colonne de texte délimité en un DataFrame de plusieurs colonnes individuelles. |
| **SQL : `cursor.description`** | `src/utils/common_functions.py:136` | https://docs.python.org/3/library/sqlite3.html#sqlite3.Cursor.description | Propriété de curseur renvoyant les métadonnées (notamment les noms) des colonnes du résultat SQL. |
| **SQL : `sqlite_master`** | `src/utils/common_functions.py:106` | https://www.sqlite.org/schematab.html | Table système interne de SQLite répertoriant les définitions de tables, index et vues existantes. |
| **SQL : Clause `LIMIT`** | `src/utils/common_functions.py:132` | https://www.sqlite.org/lang_select.html#limitoffset | Directive SQL bornant le nombre maximal d'enregistrements retournés par une requête de sélection. |
| **SQL : `sqlite3.Error`** | `src/pages/comparaison/interpretations.py:70`, `src/utils/common_functions.py:111, 140` | https://docs.python.org/3/library/sqlite3.html#sqlite3.Error | Classe d'exception racine du pilote standard SQLite pour la capture robuste des erreurs de requête. |
| **SQLAlchemy : `engine.begin()`** | `src/utils/get_data.py:161` | https://docs.sqlalchemy.org/en/20/core/connections.html#sqlalchemy.engine.Engine.begin | Gestionnaire de contexte transactionnel assurant la validation atomique (`commit`) ou l'annulation (`rollback`). |
| **SQLAlchemy : `Float`** | `src/models.py:3, 21, 22` | https://docs.sqlalchemy.org/en/20/core/type_basics.html#sqlalchemy.types.Float | Définition de type de colonne relationnelle pour les valeurs numériques à virgule flottante. |
| **SQLAlchemy : `Engine`** | `src/models.py:4`, `src/pages/comparaison/interpretations.py:7`, `tests/test_models_schemas.py:8` | https://docs.sqlalchemy.org/en/20/core/connections.html#sqlalchemy.engine.Engine | Classe centrale d'abstraction du moteur de connexion physique vers la base de données relationnelle. |
| **SQLAlchemy : `SQLAlchemyError`** | `src/pages/comparaison/interpretations.py:8` | https://docs.sqlalchemy.org/en/20/core/exceptions.html#sqlalchemy.exc.SQLAlchemyError | Classe d'exception parente de la suite SQLAlchemy pour intercepter les anomalies de connexion ou de requête. |
| **SQLAlchemy : `session.get_bind()`** | `src/models.py:72, 96`, `src/pages/comparaison/interpretations.py:241`, `tests/test_models_schemas.py:90` | https://docs.sqlalchemy.org/en/20/orm/session_api.html#sqlalchemy.orm.Session.get_bind | Extraction programmatique de l'instance d'Engine ou de Connection reliée à la session active. |
| **SQLAlchemy : `engine.dispose()`** | `src/models.py:75, 99`, `src/pages/comparaison/interpretations.py:246`, `tests/test_models_schemas.py:93` | https://docs.sqlalchemy.org/en/20/core/connections.html#sqlalchemy.engine.Engine.dispose | Fermeture explicite et libération immédiate de l'ensemble des descripteurs de sockets du pool de connexions. |
| **Pydantic : `Field`** | `src/schemas.py:8, 23-45` | https://docs.pydantic.dev/latest/concepts/fields/ | Déclaration de contraintes de validation numérique et textuelle sur les champs d'un schéma (`gt`, `ge`, `le`). |
| **Pydantic : `field_validator`** | `src/schemas.py:8, 47` | https://docs.pydantic.dev/latest/concepts/validators/#field-validators | Décorateur configurant une méthode personnalisée d'assertion et de transformation sur un attribut métier. |
| **Pydantic : `ConfigDict`** | `src/schemas.py:8, 21` | https://docs.pydantic.dev/latest/concepts/config/ | Dictionnaire typé de configuration interne gouvernant la tolérance et la conversion du modèle de données. |
| **Pydantic : `model_validate`** | `src/schemas.py:84`, `tests/test_models_schemas.py:136, 163` | https://docs.pydantic.dev/latest/concepts/models/#helper-functions | Instanciation sécurisée validant exhaustivement la structure et les types d'un dictionnaire d'entrée. |
| **Pydantic : `ValidationError`** | `src/schemas.py:8, 87`, `tests/test_models_schemas.py:6, 137, 164` | https://docs.pydantic.dev/latest/errors/validation_errors/ | Exception spécialisée levée automatiquement dès qu'un champ déroge aux spécifications du schéma. |
| **pytest : `monkeypatch`** | `tests/test_main.py:182` | https://docs.pytest.org/en/stable/how-to/monkeypatch.html | Fixture de test permettant la substitution temporaire et le verrouillage de fonctions (interdiction du réseau). |
| **pytest : `tmp_path`** | `tests/test_clean_data.py:674`, `tests/test_common_functions.py:38`, `tests/test_main.py:14, 53` | https://docs.pytest.org/en/stable/how-to/tmp_path.html | Fixture fournissant un objet `Path` pointant vers un dossier temporaire isolé et nettoyé après chaque test. |
| **Python : `types.SimpleNamespace`** | `tests/test_get_data.py:5, 32` | https://docs.python.org/3/library/types.html#types.SimpleNamespace | Conteneur générique léger permettant d'émuler un objet avec attributs (`status_code`, `content`) pour les tests. |
| **Jinja2 : `jinja2.Template`** | `src/components/carte.py:27` | https://jinja.palletsprojects.com/ | Moteur de rendu permettant d'interpoler des variables dans un gabarit JavaScript injecté dans le document HTML. |
| **Branca : `branca.element.MacroElement`** | `src/components/carte.py:9, 14` | https://python-visualization.github.io/branca/element.html | Classe de base permettant d'intégrer des fragments personnalisés de code HTML/JS dans l'arbre DOM de Folium. |
| **Pyproj : `pyproj.Transformer`** | `src/utils/clean_data.py:6, 193` | https://pyproj4.github.io/pyproj/stable/api/transformer.html | Moteur de conversion géodésique convertissant du système projeté métrique Lambert 93 vers WGS 84 angulaire. |
| **Folium : `folium.GeoJsonTooltip`** | `src/components/carte.py:217, 447` | https://python-visualization.github.io/folium/latest/user_guide/geojson.html | Composant de rendu configurant les infobulles HTML vectorielles survolées au-dessus des calques GeoJSON. |


