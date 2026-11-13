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
- [Usage des outils d'IA](#usage-des-outils-dia)

---

## User Guide

### Vidéo de démonstration

*Lien vers la vidéo de présentation du dashboard.*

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

- Le dashboard ouvre automatiquement votre navigateur par défaut à l'adresse **http://localhost:8050/**.
- **Au premier lancement** : la base SQLite locale `data/db.sqlite` est construite automatiquement en téléchargeant les archives distantes, en stockant les tables brutes, puis en appliquant l'ensemble des règles de nettoyage et de validation. Cette étape initiale dure entre 2 et 3 minutes.
- **Aux lancements suivants** : la présence de `data/db.sqlite` est détectée instantanément ; l'application démarre immédiatement en moins de 2 secondes, sans effectuer aucune requête réseau.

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
- **30,3 morts pour 1 000 habitants** (taux national moyen pondéré en métropole).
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
| **Taux national moyen** | **30,3 ‰** | Soit environ 3 soldats tués pour 100 habitants recensés en 1911. |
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
6. **Validation déclarative Pydantic & SQLAlchemy ORM** : vérification des schémas (`SoldatCleanedSchema`, `CommuneSchema`), bornes numériques et validation par regex du code INSEE (incluant la Corse `2A/2B`).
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
│   ├── models.py            # Modèles déclaratifs SQLAlchemy ORM (Commune, SoldatCleaned)
│   ├── schemas.py           # Schémas de validation déclaratifs Pydantic v2
│   ├── components/          # Composants réutilisables Dash et graphiques Plotly
│   │   ├── barres_tranches.py  # Graphique à barres par tranche de taille de commune
│   │   ├── carte.py            # Carte choroplèthe interactive Folium multi-échelles
│   │   ├── face_a_face.py      # Module de comparaison bilatérale territoriale
│   │   ├── filtres.py          # Bandeau de sélection des filtres interactifs
│   │   ├── footer.py           # Pied de page harmonisé
│   │   ├── header.py           # En-tête standardisé de l'application
│   │   ├── histogramme.py      # Histogramme des morts par année de conflit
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
| **1** | **Lozère (48)** | **50,5 ‰** | Département rural et montagneux du Massif central |
| **2** | **Mayenne (53)** | **44,0 ‰** | Ouest agricole bocager |
| **3** | **Vendée (85)** | **43,1 ‰** | Ouest agricole bocager |
| **4** | **Côtes-du-Nord (22)** | **42,4 ‰** | Bretagne rurale et maritime |
| **5** | **Ardèche (07)** | **41,4 ‰** | Massif central rural |

À l'inverse, les départements urbains et industriels enregistrent des taux très inférieurs : Bouches-du-Rhône (16,3 ‰), Rhône (17,9 ‰), Paris (21,4 ‰). Les départements d'Alsace-Moselle (Bas-Rhin 2,4 ‰, Haut-Rhin 2,8 ‰, Moselle 3,3 ‰) présentent des taux artificiellement bas en raison de leur incorporation dans l'armée allemande en 1914.

---

### Taille de commune : villes contre campagnes

Le calcul des taux pondérés par tranche de population en 1911 démontre une relation inversement proportionnelle entre la taille de la commune et l'intensité des pertes :

| Tranche de population en 1911 | Taux moyen pondéré | Interprétation sociologique |
| :--- | :---: | :--- |
| **Moins de 500 habitants** | **38,9 ‰** | Villages très durement touchés, réservoir principal de l'infanterie |
| **De 500 à 2 000 habitants** | **37,5 ‰** | Bourgs ruraux et petites communes agricoles |
| **De 2 000 à 10 000 habitants** | **30,8 ‰** | Petites villes et centres d'artisanat |
| **Plus de 10 000 habitants** | **20,1 ‰** | Grandes agglomérations urbaines et industrielles |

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

Je certifie sur l'honneur que le code de ce projet a été conçu et rédigé par **David Benadon** et **Yassine Moussa**, à l'exception des bibliothèques logicielles open-source, des jeux de données publics et des composants tiers listés dans le tableau ci-dessous :

| Composant / Bibliothèque | Origine / Licence | Utilisation dans le projet | Justification hors cours |
| :--- | :--- | :--- | :--- |
| **Dash** | Plotly / Licence MIT | Framework web interactif, gestion des callbacks et de l'architecture multipages | **Dans le cours** |
| **Plotly Express / Graph Objects** | Plotly / Licence MIT | Génération des graphiques interactifs (histogrammes, barres, nuage de points OLS) | **Dans le cours** |
| **Pandas** | PyData / Licence BSD 3-Clause | Manipulation des DataFrames, agrégations statistiques, jointures et calculs OLS | **Dans le cours** |
| **Requests** | PSF / Licence Apache 2.0 | Téléchargement robuste des archives et flux distants | **Dans le cours** |
| **SQLAlchemy (Core & ORM)** | Michael Bayer / Licence MIT | Connexion SQLite, écriture/lecture de tables, et modélisation déclarative ORM (`src/models.py`) | **Dans le cours** |
| **Folium** | Rob Story / Licence MIT | Rendu cartographique choroplèthe interactif avec tuiles et couches GeoJSON | **Dans le cours** |
| **Pydantic (v2)** | Samuel Colvin / Licence MIT | Validation déclarative stricte des données et des schémas (`src/schemas.py`) | **Hors cours** : garantit l'intégrité absolue des types et des bornes numériques |
| **Pyproj** | OSGeo / Licence MIT | Conversion géodésique des coordonnées métriques Lambert 93 en WGS84 (lat/lon) | **Hors cours** : indispensable pour projeter les coordonnées Cassini sur Folium |
| **Branca** | Martin Journois / Licence Apache 2.0 | Génération des colormaps graduées et injection de macros HTML/JS pour Folium | **Hors cours** : composant sous-jacent de Folium requis pour les transitions de zoom |
| **Jinja2** | Pallets Projects / Licence BSD 3-Clause | Moteur de templating pour les macros personnalisées cartographiques | **Hors cours** : moteur de rendu nécessaire pour l'animation chronologique Folium |
| **Pytest** | Holger Krekel / Licence MIT | Suite de 137 tests unitaires automatisés | **Dans le cours** |
| **Ruff** | Astral Software / Licence MIT/Apache 2.0 | Linter et formateur ultra-rapide de code Python | **Dans le cours** |
| **Mypy** | Jukka Lehtosalo / Licence MIT | Vérificateur de typage statique strict (`mypy --strict`) | **Dans le cours** |
| **Pylint** | Logilab / Licence GPL 2.0 | Analyseur statique de qualité de code (score 10.00/10) | **Dans le cours** |
| **Radon** | Michele Lacchia / Licence MIT | Mesure de la complexité cyclomatique du code source | **Dans le cours** |
| **Mémoire des Hommes (MPF & Annotations)** | Ministère des Armées / Licence Ouverte v2.0 | Registre des soldats Morts pour la France 1914-1918 et dates complétées | Données publiques ouvertes |
| **Recensement 1911 / Cassini** | EHESS / Des villages de Cassini aux communes d'aujourd'hui | Populations communales de 1911 et coordonnées spatiales | Données scientifiques ouvertes |
| **Code Officiel Géographique (2021)** | INSEE / Licence Ouverte v2.0 | Table de référence des communes et historique des fusions/scissions | Données publiques ouvertes |
| **Contours administratifs (Communes & Départements)** | IGN & Etalab / Licence Ouverte v2.0 | Géométries simplifiées des limites communales et départementales | Données publiques ouvertes |
| **Régression linéaire OLS analytique** | Formule mathématique des moindres carrés $\frac{\text{cov}(x,y)}{\text{var}(x)}$ | Tracé de la droite de tendance dans `src/components/ruralite.py` avec Pandas | **Dans le cours** (évite `numpy.polyfit` hors cours) |
| **Calcul du rang par masque booléen** | Pandas `(s > val).sum() + 1` | Calcul du rang national d'un département sans tri complet | **Dans le cours** (évite `scipy.stats` hors cours) |

---

## Usage des outils d'IA

Dans le respect des consignes académiques de transparence et d'intégrité, nous documentons ci-dessous l'usage ponctuel de l'outil d'assistance IA **Claude Code** (Anthropic) lors du développement :

### 1. Prompts et tâches confiées à l'IA
- **Audit de conformité académique** : analyse comparative exhaustive entre le code source du projet et le syllabus du cours de Python 2 (ESIEE Paris).
- **Standardisation des docstrings** : harmonisation des blocs docstrings (`Args:`, `Returns:`) sur l'ensemble des modules selon le standard PEP 257.
- **Remplacement du code hors cours** : substitution de `numpy.polyfit` par une implémentation OLS analytique purement basée sur les fonctions statistiques de Pandas.
- **Modélisation ORM SQLAlchemy & Pydantic** : assistance à l'écriture des classes déclaratives `Commune` et `SoldatCleaned` et des schémas Pydantic.
- **Développement de tests unitaires** : rédaction du test de régression OLS et complétion de la couverture des cas limites.

### 2. Méthodologie de contrôle et vérification humaine
- **Relecture critique systématique** : chaque ligne de code proposée a été relue, testée et ajustée manuellement par les étudiants.
- **Non-régression fonctionnelle** : validation continue du comportement de l'application via la suite de 137 tests unitaires `pytest`.
- **Validation statique absolue** : maintien d'une note Pylint à 10.00/10 et vérification Mypy strict sans aucun avertissement.
- **Exactitude des résultats historiques** : contrôle rigoureux du maintien des 3 chiffres clés nationaux de référence (1 200 370 morts, 32 992 communes, 30,3 ‰).
