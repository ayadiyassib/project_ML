<div align="center">

# 🎓 ML Studio

**De la donnée brute au modèle déployé.**

Plateforme web de Machine Learning de bout en bout : ingestion, exploration, prétraitement,
entraînement, diagnostics et export dans une interface guidée — sans écrire une ligne de code.

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.x-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4%2B-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![Plotly](https://img.shields.io/badge/Plotly-5.x-3F4F75?logo=plotly&logoColor=white)](https://plotly.com/python/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![Node.js](https://img.shields.io/badge/Node.js-not_required-success?logo=nodedotjs&logoColor=white)](#stack-technique)

[Présentation](#présentation) · [Aperçu](#aperçu) · [Fonctionnalités](#fonctionnalités) · [Démarrage rapide](#démarrage-rapide) · [Architecture](#architecture) · [Tests](#tests)

> 📄 **Livrables académiques :** Le rapport scientifique complet (Word / PDF) et la présentation PowerPoint sont disponibles dans le dossier [`report/`](report/).

</div>

---

## Sommaire

- [Présentation](#présentation)
- [Aperçu](#aperçu)
- [Fonctionnalités](#fonctionnalités)
- [Stack technique](#stack-technique)
- [Architecture](#architecture)
- [Démarrage rapide](#démarrage-rapide)
- [Configuration](#configuration)
- [Modules et routes](#modules-et-routes)
- [Moteur Machine Learning](#moteur-machine-learning)
- [Contrat de données](#contrat-de-données)
- [Tests](#tests)
- [Structure du dépôt](#structure-du-dépôt)
- [Sécurité](#sécurité)
- [Documentation](#documentation)

---

## Présentation

**ML Studio** est une application web Django qui accompagne un projet de Machine Learning
de la première ligne du fichier CSV jusqu'au modèle exporté. Chaque utilisateur dispose de
son propre espace de travail, organisé autour d'un parcours en six étapes :

```mermaid
flowchart LR
    A([Import du dataset]) --> B[Analyse exploratoire]
    B --> C[Prétraitement]
    C --> D[Entraînement]
    D --> E[Diagnostics]
    E --> F[Export & inférence]

    C --> M[(Artefacts du projet)]
    D --> M
    F --> M
```

- **Parcours guidé** — le dashboard indique toujours la prochaine action utile et l'avancement du projet.
- **11 algorithmes** — régression, classification et clustering, couverts par l'interface et par des fiches théoriques.
- **Zéro fuite de données** — toutes les transformations statistiques sont ajustées sur le train, puis appliquées au test.
- **Artefacts versionnés** — pipelines, modèles et exports sont stockés par projet dans `media/projects/<dataset_id>/`.
- **Exports prêts à l'emploi** — pipeline `.joblib`, prédictions `.csv`, rapport PDF et bac à sable d'inférence.
- **100 % Python côté serveur** — Tailwind CSS, Basecoat, HTMX, Alpine.js et KaTeX sont vendorisés : aucun build Node.js.

---

## Aperçu

<table>
  <tr>
    <td width="50%"><img src="deliverables/screenshots_group/01-landing-hero.png" alt="Page d'accueil de ML Studio" width="100%"></td>
    <td width="50%"><img src="deliverables/screenshots_group/03-eda-correlation.png" alt="Matrice de corrélation dans le module EDA" width="100%"></td>
  </tr>
  <tr>
    <td align="center"><sub>Parcours guidé et vue d'ensemble</sub></td>
    <td align="center"><sub>Analyse exploratoire interactive</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="deliverables/screenshots_group/05-leaderboard.png" alt="Leaderboard comparant les modèles entraînés" width="100%"></td>
    <td width="50%"><img src="deliverables/screenshots_group/07-inference-result.png" alt="Résultat d'une prédiction en direct" width="100%"></td>
  </tr>
  <tr>
    <td align="center"><sub>Comparaison automatique des modèles</sub></td>
    <td align="center"><sub>Inférence en direct avec probabilités</sub></td>
  </tr>
</table>

D'autres captures sont disponibles dans [`deliverables/screenshots_group/`](deliverables/screenshots_group/).

---

## Fonctionnalités

| Module | Fonctionnalités clés |
| --- | --- |
| **Ingestion** | Upload CSV / TSV / TXT / JSON / XLSX / XLS, import par URL, 5 jeux de démonstration, détection automatique du séparateur et de l'encodage, profilage des colonnes. |
| **Analyse exploratoire** | Statistiques descriptives, distributions, valeurs manquantes, corrélations, nuages de points 2D/3D et pairplots Plotly interactifs. |
| **Prétraitement** | Choix de la cible et des variables, imputation, encodage, normalisation, suppression des valeurs aberrantes, découpage train/test stratifié, pipeline scikit-learn exportable. |
| **Entraînement** | 11 algorithmes, hyperparamètres éditables, validation croisée K-fold, métriques détaillées et leaderboard multi-modèles. |
| **Diagnostics** | ROC / AUC, matrice de confusion, résidus et Q-Q plot, projection PCA, frontière de décision, importance par permutation et courbe du coude. |
| **Export & inférence** | Pipeline complet `.joblib`, prédictions `.csv`, rapport PDF, formulaire d'inférence dynamique avec probabilités. |
| **Comptes** | Inscription, connexion, réinitialisation du mot de passe, profil, suppression de compte et gestion des utilisateurs par l'administrateur. |
| **Documentation** | Centre pédagogique intégré : fiches algorithmes, tutoriels guidés et formules mathématiques rendues avec KaTeX. |

---

## Stack technique

| Couche | Technologies |
| --- | --- |
| **Backend** | Django 5.x, SQLite (développement), sessions en base de données |
| **Data & ML** | pandas, NumPy, scikit-learn, SciPy, joblib, openpyxl, xlrd |
| **Visualisation** | Plotly, KaTeX 0.16 |
| **Frontend** | Tailwind CSS v4, Basecoat 1.4.5 (port vanilla de shadcn/ui), HTMX, Alpine.js |
| **Rapports** | xhtml2pdf, Pillow |
| **Qualité** | Tests Django (`manage.py test`) sur l'ensemble des applications |

Les composants frontend sont **vendorisés dans `static/vendor/`** : le projet se lance sans
`npm install` ni étape de compilation.

---

## Architecture

Le projet suit une architecture Django par domaines : chaque étape du parcours est une
application autonome qui expose ses vues, sa logique métier et ses tests.

| Application | Rôle |
| --- | --- |
| `apps/accounts/` | Authentification, profils, rôles et administration des utilisateurs. |
| `apps/core/` | Landing page, dashboard, session de projet et navigation. |
| `apps/datasets/` | Ingestion, validation, profilage et catalogue de jeux de données. |
| `apps/eda/` | Statistiques et graphiques Plotly interactifs. |
| `apps/preprocessing/` | Nettoyage, imputation, encodage, normalisation et artefacts scikit-learn. |
| `apps/ml_engine/` | Registre des algorithmes, entraînement, validation croisée et leaderboard. |
| `apps/model_viz/` | Visualisations diagnostiques du modèle entraîné. |
| `apps/export_inference/` | Exports `.joblib` / `.csv` / PDF et inférence en direct. |
| `apps/docs_tutorials/` | Documentation intégrée, fiches algorithmes et tutoriels. |

Chaque dataset possède un dossier unique `media/projects/<dataset_id>/` qui contient les
artefacts de prétraitement, les modèles entraînés et les exports.

---

## Démarrage rapide

### Prérequis

- **Python 3.11+** et `pip`
- **Git**
- Aucun runtime Node.js n'est nécessaire

### Installation

```bash
git clone https://github.com/ayadiyassib/project_ML.git
cd project_ML

python -m venv .venv

# Linux / macOS
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser   # aucun compte par défaut n'est livré
python manage.py runserver
```

L'application est disponible sur **[http://127.0.0.1:8000](http://127.0.0.1:8000)**.

> [!NOTE]
> Si le port 8000 est bloqué par le pare-feu Windows, utilisez `python manage.py runserver 127.0.0.1:8001`
> et autorisez `python.exe` dans **Windows Defender Firewall → Autoriser une application**.

---

## Configuration

La configuration se fait par variables d'environnement. Aucun secret n'est committé :
en développement, une clé non sécurisée est générée automatiquement.

| Variable | Valeur par défaut | Description |
| --- | --- | --- |
| `DJANGO_DEBUG` | `1` | Active le mode développement. |
| `DJANGO_SECRET_KEY` | clé de dev si `DEBUG=1` | **Obligatoire** dès que `DEBUG=0`. |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` | Liste d'hôtes séparés par des virgules. |
| `DJANGO_SECURE_SSL_REDIRECT` | `1` hors DEBUG | Redirige tout le trafic vers HTTPS. |
| `DJANGO_SESSION_COOKIE_SECURE` | `1` hors DEBUG | Cookie de session transmissible uniquement en HTTPS. |
| `DJANGO_CSRF_COOKIE_SECURE` | `1` hors DEBUG | Cookie CSRF transmissible uniquement en HTTPS. |
| `DJANGO_HSTS_SECONDS` | `31536000` hors DEBUG | Durée HSTS ; `0` en développement. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | vide | Origines de confiance pour CSRF (ex. `https://ml-studio.example.com`). |

Exemple de démarrage en production :

```bash
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
export DJANGO_DEBUG=0
export DJANGO_ALLOWED_HOSTS="ml-studio.example.com"
export DJANGO_CSRF_TRUSTED_ORIGINS="https://ml-studio.example.com"

python manage.py migrate
python manage.py collectstatic --noinput
# derrière un reverse proxy HTTPS : gunicorn ml_studio.wsgi:application
```

Sous PowerShell, remplacez `export NAME="valeur"` par `$env:NAME = "valeur"`.

> [!IMPORTANT]
> Hors DEBUG, HTTPS, HSTS, cookies sécurisés et redirection SSL sont activés
> automatiquement. La base SQLite et le dossier `media/` restent à sauvegarder.

---

## Modules et routes

| Module | URL locale | Accès |
| --- | --- | --- |
| **Landing / Dashboard** | [`/`](http://127.0.0.1:8000/) · [`/dashboard/`](http://127.0.0.1:8000/dashboard/) | Public / privé |
| **Ingestion de données** | [`/datasets/`](http://127.0.0.1:8000/datasets/) | Privé |
| **Analyse exploratoire (EDA)** | [`/eda/`](http://127.0.0.1:8000/eda/) | Privé |
| **Prétraitement** | [`/preprocessing/`](http://127.0.0.1:8000/preprocessing/) | Privé |
| **Entraînement & évaluation** | [`/models/`](http://127.0.0.1:8000/models/) | Privé |
| **Visualisations diagnostiques** | [`/diagnostics/`](http://127.0.0.1:8000/diagnostics/) | Privé |
| **Export & inférence** | [`/export/`](http://127.0.0.1:8000/export/) | Privé |
| **Centre pédagogique** | [`/docs/`](http://127.0.0.1:8000/docs/) | Public |
| **Authentification** | [`/auth/login/`](http://127.0.0.1:8000/auth/login/) · `/auth/register/` | Public |
| **Administration Django** | [`/admin/`](http://127.0.0.1:8000/admin/) | Superuser |

Les fichiers média ne sont **jamais** servis directement : les téléchargements passent par
des vues authentifiées qui contrôlent l'accès au projet.

<details>
<summary><strong>Endpoints du module Export et inférence</strong></summary>

| Action | Route |
| --- | --- |
| Télécharger le pipeline `.joblib` | `GET /export/download/model/` |
| Télécharger les prédictions `.csv` | `GET /export/download/predictions/` |
| Télécharger le rapport PDF | `GET /export/download/pdf/` |
| Prédiction en direct (HTMX / JSON) | `POST /export/predict/` |

</details>

---

## Moteur Machine Learning

Le module `apps/ml_engine/` expose **11 algorithmes** paramétrables depuis l'interface web.
Chaque entraînement est enregistré avec ses hyperparamètres, ses métriques et son fichier `.joblib`.

| # | Algorithme | Tâche |
| --- | --- | --- |
| 1 | Régression linéaire simple | Régression |
| 2 | Régression linéaire multiple | Régression |
| 3 | Régression polynomiale (degré 2–5) | Régression |
| 4 | Régression logistique (L1 / L2) | Classification |
| 5 | Arbre de décision | Classification / Régression |
| 6 | Forêt aléatoire — Random Forest | Classification / Régression |
| 7 | Machine à vecteurs de support — SVM / SVR | Classification / Régression |
| 8 | Naïve Bayes — GaussianNB / MultinomialNB | Classification |
| 9 | K plus proches voisins — KNN | Classification / Régression |
| 10 | K-Means | Clustering |
| 11 | Perceptron multicouche — MLP | Classification / Régression |

### Validation et métriques

- **Validation croisée** : `StratifiedKFold` (classification) et `KFold` (régression), 3, 5 ou 10 plis selon l'interface (bornée selon le nombre d'échantillons).
- **Classification** : accuracy, précision, rappel, F1-score (macro / weighted) et ROC-AUC.
- **Régression** : MAE, MSE, RMSE, R² et R² ajusté.
- **Clustering** : score de silhouette, indice de Davies-Bouldin et inertie WCSS.
- **Leaderboard** : classement automatique des modèles entraînés, badge **champion** inclus.

---

## Contrat de données

Les modules EDA, ML, Diagnostics et Export ne relisent **jamais** le fichier source
directement et ne refont jamais le prétraitement : ils passent par les services de
`apps/datasets` et consomment les artefacts de `apps/preprocessing`.

### 1. Dataset actif

```python
from apps.datasets.state import get_active_dataset
from apps.datasets import services

dataset = get_active_dataset(request)            # Dataset | None
frame   = services.load_dataframe(dataset)        # DataFrame brut (copie)
```

Sources prises en charge :

| Source | Formats | Détails |
| --- | --- | --- |
| Upload local | `.csv`, `.tsv`, `.txt`, `.json`, `.xlsx`, `.xls` | 50 Mo maximum ; séparateur et encodage (UTF-8, cp1252, latin-1) détectés automatiquement. |
| Jeux de démonstration | Iris, Titanic, Wine, California Housing, Mall Customers | Copiés par utilisateur : chaque compte possède ses propres fichiers et artefacts. |
| Lien direct (URL) | `.csv`, `.tsv`, `.json`, `.xlsx` | `http`/`https` uniquement, fichier public, 50 Mo maximum. Hôtes privés, redirections internes et URL avec identifiants refusés (protection SSRF) ; les liens GitHub `…/blob/…` sont convertis en liens bruts. |

Contrôles structurels à l'import : fichier vide, CSV mal formé, séparateur non détecté,
en-têtes vides ou dupliqués, plus de **500 colonnes**, **1 000 000 lignes** ou **1,5 Go**
estimés en mémoire. Les colonnes d'index anonymes (`Unnamed: 0`) sont retirées.

La session ne stocke que l'état du projet :

```python
request.session["project_state"] = {
    "dataset_id": "…", "dataset_name": "Titanic", "total_rows": 891, "total_cols": 12,
    "target_column": "Survived", "task_type": "classification",
    "preprocessing_done": True, "model_trained": False,
    "selected_model_name": None, "best_score": None, "active_step": 3,
}
```

### 2. Artefacts de prétraitement

Racine unique par projet : `media/projects/<dataset_id>/`.

| Fichier | Contenu |
| --- | --- |
| `prepared.joblib` | Objet `PreparedData` complet (matrices + métadonnées). |
| `pipeline.joblib` | `ColumnTransformer` ajusté, à réutiliser pour l'inférence. |
| `config.json` | `PreprocessingConfig` sérialisée (traçabilité). |

```python
from apps.preprocessing.services import load_prepared, load_pipeline, load_config

prepared = load_prepared(dataset)   # None si le prétraitement n'a pas encore tourné
pipeline = load_pipeline(dataset)   # None si absent
config   = load_config(dataset)

X_train, X_test = prepared.X_train, prepared.X_test   # numpy (ndarray)
y_train, y_test = prepared.y_train, prepared.y_test   # pandas Series (None en clustering)
```

`PreparedData` expose également : `feature_names`, `raw_features`, `numeric_features`,
`categorical_features`, `task_type`, `target`, `class_labels`, `class_distribution`,
`warnings`, `dropped_columns`, `dropped_rows`, `df_clean` et `to_summary()`.

> [!IMPORTANT]
> **Pas de fuite de données** : imputation, encodage, normalisation et bornes IQR sont
> ajustés sur `X_train` uniquement, puis appliqués à `X_test`. Le découpage train/test a
> lieu **avant** tout calcul statistique. La suppression des colonnes suit la même règle :
> le seuil de valeurs manquantes est mesuré sur le train, puis la même liste est retirée
> du test (`dropped_columns` le documente). Toute réutilisation doit passer par
> `pipeline.transform(...)`, jamais par un `fit` sur les données de test.

### 3. Entraînement et inférence

```python
# Entraînement supervisé
model.fit(prepared.X_train, prepared.y_train)

# Inférence sur une ligne utilisateur (catégories inconnues gérées)
import pandas as pd

row = pd.DataFrame([{"Pclass": 3, "Sex": "female", "Age": 28.0, "Fare": 9.5}])
X = pipeline.transform(row)   # même nombre de colonnes que prepared.n_features_out
```

### 4. Cycle de vie

- `POST /preprocessing/apply/` recalcule les artefacts, met `preprocessing_done=True` et réinitialise l'état du modèle.
- `POST /preprocessing/reset/` supprime `media/projects/<dataset_id>/` (prétraitement **et** modèles).
- La suppression d'un dataset efface son fichier, son dossier d'artefacts **et** ses lignes `TrainedModel` (signaux `post_delete`).

Maintenance des fichiers orphelins :

```bash
python manage.py prune_artifacts --dry-run   # liste les orphelins
python manage.py prune_artifacts             # supprime dossiers et lignes orphelines
```

### 5. Rechargement d'un modèle exporté

```python
import joblib
import pandas as pd

pipeline = joblib.load("model_export.joblib")
new_data = pd.DataFrame([{"feature_1": 5.1, "feature_2": "value"}])
predictions = pipeline.predict(new_data)
```

---

## Tests

```bash
python manage.py test                # suite complète
python manage.py test apps.ml_engine # une application ciblée
```

La suite compte **238 tests** couvrant l'ensemble des applications : ingestion et validations,
protections SSRF, absence de fuite dans le prétraitement, métriques et validation croisée,
génération des diagnostics, exports et authentification. Les tests utilisent une base SQLite
éphémère et isolent `MEDIA_ROOT` dans un dossier temporaire : ni `db.sqlite3` ni `media/` ne
sont modifiés.

---

## Structure du dépôt

```text
.
├── apps/
│   ├── accounts/            # Authentification, profils, administration
│   ├── core/                # Landing, dashboard, session de projet
│   ├── datasets/            # Ingestion, profilage, catalogue
│   ├── eda/                 # Statistiques et graphiques Plotly
│   ├── preprocessing/       # Nettoyage et pipeline scikit-learn
│   ├── ml_engine/           # Algorithmes, entraînement, leaderboard
│   ├── model_viz/           # Diagnostics du modèle
│   ├── export_inference/    # Exports et inférence
│   └── docs_tutorials/      # Documentation et fiches pédagogiques
├── deliverables/            # Rapport, slides et captures d'écran
├── planning/                # Conception et découpage par module
├── sample_data/             # Jeux de données de démonstration
├── static/                  # CSS, JS et librairies vendorisées
├── templates/               # Templates Django
├── ml_studio/               # Configuration du projet Django
├── design.md                # Contrat de design
├── manage.py
└── requirements.txt
```

---

## Sécurité

- **Espace de travail privé** : un middleware exige une authentification pour toutes les routes du studio ; seuls `/`, `/auth/`, `/docs/`, `/admin/` et `/static/` sont publics.
- **Protection SSRF** : les imports par URL refusent les hôtes locaux et privés, les redirections internes et les URL contenant des identifiants.
- **Limites d'import** : 50 Mo par fichier, 500 colonnes, 1 000 000 lignes et 1,5 Go estimés en mémoire.
- **Médias protégés** : aucun accès direct à `media/` ; les téléchargements passent par des vues authentifiées.
- **Durcissement Django** : CSRF, `X-Frame-Options: DENY`, cookies `HttpOnly` / `SameSite=Lax`, HTTPS, HSTS et redirection SSL hors DEBUG.
- **Secrets** : clé et hôtes uniquement par variables d'environnement, jamais dans le dépôt.

---

## Documentation

| Ressource | Description |
| --- | --- |
| [`design.md`](design.md) | Contrat de design : palette, composants, thèmes clair/sombre. |
| [`planning/`](planning/) | Conception fonctionnelle et répartition par module. |
| [`deliverables/`](deliverables/) | Rapport PDF, slides de présentation et captures d'écran. |
| [`sample_data/`](sample_data/) | Jeux de données prêts à l'emploi (Iris, Titanic, Wine, Housing, Mall). |
| [Centre pédagogique](http://127.0.0.1:8000/docs/) | Fiches algorithmes, tutoriels et formules KaTeX. |

---

<div align="center">
<sub>Projet de Master · ML Studio · Django · scikit-learn · Plotly · 2026</sub>
</div>
