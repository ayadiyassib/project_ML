# Audit et plan d'amélioration — ML Studio

**Date :** 10/12/2026
**Statut :** audit re-vérifié ligne par ligne contre le dépôt courant (code + exécution des tests le 10/12/2026).

## Objectif
Synthèse des défauts et améliorations, répartie selon les responsables du
planning puis les domaines transversaux. Les constats sont classés par
priorité et, lorsque c'est possible, reliés au fichier ou à la fonction
concernés pour faciliter la correction.

## Niveaux de priorité

| Niveau | Signification |
| --- | --- |
| **P0** | Bloquant pour une application exposée ou contenant des données privées. |
| **P1** | Important pour la fiabilité, la qualité scientifique ou la cohérence. |
| **P2** | Amélioration d'ergonomie, de performance ou de finition. |

## Vérifications effectuées

- `manage.py check` : aucune erreur (0 issue).
- `manage.py makemigrations --check --dry-run` : « No changes detected », aucune migration manquante.
- Suite Django : **178 tests exécutés, 178 réussis en 50,7 s** (`Ran 178 tests in 50.676s — OK`).
- Interpréteur utilisé : Python 3.13.17 dans le `.venv` du projet.
- Seuls avertissements observés : `xhtml2pdf` ignore la propriété CSS `border-collapse` dans le rapport PDF (cosmétique, sans échec de génération).

Ces résultats valident les contrôles existants, mais ne garantissent pas
l'absence de défauts : les vérifications d'accès anonyme ci-dessous montrent
des scénarios qui ne sont pas couverts par la suite actuelle.

## Corrections apportées à la version précédente de cet audit

La version initiale était globalement exacte. Les points suivants ont été
précisés ou corrigés après relecture du code :

1. **Nombre de cartes du catalogue.** Le catalogue documentaire ne contient pas
   « huit cartes » : il contient **10 entrées** (`ALGORITHMS_CATALOG`), rendues
   une par une par la boucle `{% for algo in algorithms %}`. L'écart réel est
   donc **10 fiches pour 11 choix du moteur**, la régression linéaire simple et
   la multiple étant fusionnées dans une seule fiche. Le chiffre « huit » de la
   version précédente provenait probablement d'une capture regroupant les
   familles ; il ne correspond pas au rendu actuel du template.
2. **Échantillonnage EDA.** L'échantillonnage des graphiques coûteux est déjà
   implémenté (`KDE_MAX_POINTS`, `SCATTER_MAX_POINTS`, `SPLOM_MAX_POINTS`, etc.
   dans `apps/eda/plot_factory.py`). Le manque n'est pas l'échantillonnage
   lui-même, mais l'**affichage explicite du taux d'échantillonnage** et la
   possibilité de le régler.
3. **Routes du README.** Les routes réellement exposées sont `/models/`,
   `/diagnostics/` et `/export/` (voir `ml_studio/urls.py`). Le README cite
   encore `/ml_engine/` et `/export_inference/`, ce qui est bien un écart.
4. **Tests.** Le chiffre de « 178 tests réussis » est confirmé, avec la durée et
   l'interpréteur. Les avertissements PDF doivent être connus mais ne font pas
   échouer la suite.

## Précision sur l'accès à `/media/`
La requête sur `/media/` seul renvoie une 404 car l'indexation du répertoire est
désactivée : Django ne liste pas le dossier. Cela ne protège pas les fichiers
individuels. Une requête anonyme à l'URL directe d'un fichier média existant a
renvoyé **HTTP 200** en local, car `ml_studio/urls.py` sert les médias via
`django.views.static.serve` lorsque `DEBUG=True`. Il faut donc distinguer
« impossible de lister le dossier » de « fichier direct inaccessible » : la
seconde affirmation serait fausse pour la configuration locale testée. En
production, le résultat dépend aussi du serveur web et du stockage ; les médias
privés ne doivent jamais être servis comme fichiers publics.

## Présentation des algorithmes et recommandations frontend
L'expression « 11 algorithmes Scikit-Learn » peut laisser croire que les
algorithmes ont été créés par Scikit-Learn ou implémentés de zéro. Formulations
recommandées :

> « 11 algorithmes de Machine Learning intégrés avec Scikit-learn »

ou :

> « 11 modèles de Machine Learning disponibles (bibliothèque Scikit-learn) »

Il s'agit des modèles de la plateforme, construits avec des estimateurs de
Scikit-learn, et non de 11 bibliothèques ni de 11 familles mathématiques
distinctes. Pour rendre le compte transparent, afficher les 11 choix et
préciser que les régressions linéaires simple et multiple sont comptées
séparément :
 1. Régression Linéaire Simple
 2. Régression Linéaire Multiple
 3. Régression Polynomiale
 4. Régression Logistique
 5. Arbre de Décision (classification/régression)
 6. Forêt Aléatoire (classification/régression)
 7. SVM / SVR
 8. Naïf Bayésien
 9. KNN
10. K-Means
11. Réseau de neurones MLP

Le registre ML (`apps/ml_engine/algorithms/registry.py`) contient bien 11 clés.
Le catalogue documentaire (`apps/docs_tutorials/services.py`) contient
**10 fiches** : `linear-regression` couvre à la fois la régression simple et la
multiple. Le template `docs_tutorials/index.html` affiche ces 10 fiches tout en
annonçant « 11 algorithmes ». Aligner le nombre affiché, le nombre de fiches et
les 11 choix du moteur : soit séparer les deux fiches linéaires, soit expliquer
explicitement le regroupement et la règle de comptage.

## Vérification de conformité à l'énoncé de la professeure

L'énoncé demande une application Python polyvalente avec huit fonctionnalités
principales. Le tableau ci-dessous compare ces attentes au code examiné.
« Présent » signifie que la fonctionnalité existe dans le dépôt ; cela ne
garantit pas à lui seul sa sécurité, sa qualité scientifique ou son
fonctionnement dans tous les cas.

| Exigence de l'énoncé | État | Éléments observés et écart restant |
| --- | --- | --- |
| Application polyvalente développée en Python | **Présent** | Application Django avec traitements Python, Pandas et Scikit-learn. |
| Analyser des données qualitatives et quantitatives | **Présent** | Import tabulaire, typage de colonnes et analyses numériques/catégorielles. Valider les formats et cas limites avec des datasets réels. |
| Interface conviviale pour créer, importer ou extraire des données de plateformes | **Partiel** | Upload, cinq jeux d'exemple intégrés (Iris, Titanic, Wine, California Housing, Mall Customers) et import par URL directe existent. Aucun connecteur dédié à une plateforme externe n'a été identifié ; les sources en ligne doivent fournir un lien direct vers un fichier. |
| Représenter les données clairement par des graphiques | **Présent** | EDA propose statistiques, aperçu, distributions, corrélations et graphiques Plotly interactifs. L'utilisabilité et l'accessibilité restent à tester sur tous les écrans. |
| Nettoyer, traiter les valeurs manquantes et normaliser | **Présent** | Configuration de prétraitement avec stratégies de valeurs manquantes, dédoublonnage, encodage, scalers et séparation train/test. Le pipeline est ajusté sur le train, mais le seuil de suppression de colonnes est calculé avant le split (voir Membre 2). |
| Mettre à disposition les algorithmes demandés | **Présent dans le moteur ; documentation à aligner** | Le registre contient 11 choix : régressions linéaire simple, multiple et polynomiale ; logistique ; arbre ; forêt aléatoire ; SVM ; Naïf Bayésien ; KNN ; K-Means ; MLP. Le catalogue pédagogique n'a que 10 fiches, car simple et multiple sont regroupées. |
| Évaluer les modèles pour des performances robustes et fiables | **Présent, fiabilité à renforcer** | Entraînement, métriques et validation croisée K-Fold/StratifiedKFold existent. Toutefois, le prétraitement est ajusté avant les folds et les erreurs CV sont silencieusement absorbées : les scores CV peuvent être biaisés ou absents sans explication. |
| Visualiser les performances avec graphiques et tableaux | **Présent** | Leaderboard, métriques et diagnostics Plotly existent. Vérifier les cas où certains graphiques/métriques ne s'appliquent pas. |
| Exporter les analyses, modèles entraînés et visualisations | **Partiel** | Pipeline Joblib, prédictions CSV et rapport PDF sont proposés. Plotly offre le téléchargement PNG individuel. Aucun export complet et groupé des résultats et visualisations n'a été identifié ; le contenu du PDF doit être vérifié visuellement. |
| Documentation du code et tutoriels expliquant chaque algorithme | **Partiel** | Dix fiches Markdown couvrent les algorithmes, avec simple/multiple linéaire regroupées, et trois guides pas-à-pas sont présents. Les guides sont surtout des tutoriels écrits ; la documentation technique du code n'est pas systématique et l'exhaustivité pédagogique doit être vérifiée. |

### Conclusion de conformité

Le socle de l'énoncé est largement représenté dans l'application : les huit
fonctionnalités clés ont des composants existants et les 11 choix
d'algorithmes sont présents dans le registre. Les principaux écarts par rapport
au texte de la professeure sont la récupération de données depuis des
plateformes (au-delà d'un lien direct), l'export complet des visualisations,
la validation scientifique de la CV et l'alignement du catalogue documentaire
avec les 11 choix. La documentation technique et le caractère interactif des
tutoriels sont également à consolider.

## Membre 1 — Architecture, UI/UX, documentation et intégration

### [P0] Protection centrale des pages non appliquée
- `StudioAccessControlMiddleware` existe dans `apps/accounts/middleware.py`
  mais n'est **pas enregistré** dans `MIDDLEWARE` (`ml_studio/settings.py`).
- Vérification : l'accès anonyme à `/eda/` retourne **HTTP 200** au lieu d'une
  redirection de connexion. Les vues des modules ne sont pas protégées de
  manière uniforme par des décorateurs.
- Constat précis : seules les vues de `apps/accounts` et le dashboard
  (`apps/core/views.py`) utilisent `@studio_login_required`. Les vues de
  `eda`, `preprocessing`, `ml_engine`, `model_viz` et `export_inference` n'ont
  aucun décorateur d'authentification. `apps/datasets/views.py` importe
  `studio_login_required` mais ne l'applique à aucune vue. Un visiteur anonyme
  peut donc importer un fichier, entraîner un modèle et télécharger des
  artefacts.
- `apps/core/views.py::reset_session_view` n'a pas non plus de décorateur de
  connexion : il est seulement protégé par `@require_POST`.
- Ajouter et tester une politique cohérente. Accueil, connexion, inscription
  et réinitialisation de mot de passe peuvent rester publics ; workspace,
  données et opérations doivent être réservés aux utilisateurs authentifiés.
- Ne pas considérer le middleware actuel comme suffisant sans tests sur chaque
  route et vérification des règles admin. Le middleware exempte aujourd'hui
  `/media/` et tout le namespace `accounts` : à revoir.

### [P1] État du workflow et sessions
- La session porte un seul dataset actif. Mieux distinguer l'état de navigation
  temporaire et les projets/datasets persistants de l'utilisateur.
- `apps/datasets/state.py::get_active_dataset` récupère le dataset par
  `pk=dataset_id` **sans revérifier le propriétaire** ; seule la vue
  `activate_view` filtre les datasets accessibles. Tout endpoint qui consomme
  l'état de session fait donc confiance à un identifiant stocké. Ajouter un
  contrôle propriétaire/admin centralisé dans ce helper.
- Les indicateurs du dashboard et du stepper se fondent en partie sur la
  session sans vérifier que les artefacts correspondants existent et sont
  lisibles.
- Changer de dataset ou réinitialiser doit invalider les bons artefacts et
  refléter immédiatement cet état dans le stepper.
- Clarifier les contrats de session et supprimer les champs hérités devenus
  inutilisés ou contradictoires.

### [P1] Cohérence de la documentation
- Le catalogue annonce 11 algorithmes mais contient 10 fiches ; séparer les
  fiches de régression linéaire simple et multiple, ou expliquer leur
  regroupement et la règle de comptage.
- Vérifier que les capacités annoncées et noms de routes dans le README
  correspondent à l'application livrée.
- Le README est factuellement faux sur deux points : il indique
  `/ml_engine/` et `/export_inference/` alors que les routes sont `/models/`
  et `/export/` ; il mentionne aussi un compte `admin / 123456` (lignes 37 et
  65), ce qui ne doit jamais figurer dans un dépôt.
- Retirer toute mention d'un compte admin par défaut et de mot de passe connu ;
  documenter plutôt la création d'un superutilisateur.

### [P1] Rendu Markdown et documentation
- `apps/docs_tutorials/services.py::render_markdown_content` produit du HTML
  avec `markdown`, puis `tutorial_detail.html` et `algorithm_detail.html`
  l'insèrent via `{{ ...|safe }}` sans sanitisation. Le contenu est aujourd'hui
  local et maîtrisé, mais toute fiche future ou importée devient une porte
  d'injection HTML. Utiliser `bleach` (déjà 100 % Python) ou une liste blanche
  de balises, ou restreindre le rendu aux fichiers du dépôt avec un test.
- Ajouter une vérification automatique garantissant que chaque fiche et
  tutoriel du catalogue a son fichier et que liens/formules sont valides.
- Corriger les écarts entre le nombre de tutoriels affichés, leur contenu et
  les parcours réellement disponibles.

### [P1] UI — Cohérence visuelle et navigation
- Le catalogue utilise un mélange de classes claires et sombres
  (`bg-slate-50`/`dark:bg-...`) alors que le thème par défaut est sombre.
  Vérifier le rendu réel dans les deux modes et choisir un thème par défaut
  cohérent.
- Rendre les cartes d'algorithmes explicites : nom, famille, tâche supportée,
  avantages/inconvénients, difficulté et lien vers la fiche.
- Ajouter des filtres par tâche et famille ; ne pas se limiter à une recherche
  texte.
- Ajouter des états visibles « aucun résultat », chargement, erreur et contenu
  indisponible ; rendre le catalogue utilisable au clavier et sur mobile.
- Harmoniser titres, boutons, breadcrumbs, couleurs, formulaires, tableaux et
  notifications entre les pages métier.
- Tester mobile/tablette, accessibilité clavier, lecteurs d'écran, focus et
  contrastes WCAG.
- La recherche affiche `⌘K` mais aucun gestionnaire clavier n'est branché dans
  le template : implémenter le raccourci ou retirer l'indication.

## Membre 2 — Ingestion, datasets et prétraitement

### [P0] Import distant — Limiter les destinations réseau
- `apps/datasets/services.py::read_from_url` valide seulement le schéma
  HTTP/HTTPS, `Content-Length` et la taille lue. Aucune résolution DNS ni
  vérification d'adresse n'est faite : un utilisateur peut viser
  `http://127.0.0.1`, une IP privée ou un nom interne (SSRF).
- Bloquer loopback, IP privées, link-local et noms internes ; contrôler les
  redirections et revalider chaque destination après résolution DNS. Appliquer
  un timeout de lecture et une limite de taille sur le flux réellement lu.
- Ajouter des tests de refus pour localhost, plages privées, redirections vers
  une adresse privée et réponses dépassant la limite.

### [P0] Propriété, datasets partagés et isolation des artefacts
- Les datasets d'exemple sont partagés : `create_dataset_from_sample` réutilise
  **une seule ligne** `Dataset` (`source=SAMPLE`, `user=None`) pour tous les
  utilisateurs. Les artefacts étant rangés par identifiant de dataset dans
  `media/projects/<dataset_id>/`, deux utilisateurs qui chargent Iris
  partagent le même pipeline, le même `latest_model.joblib`, le même
  leaderboard et les mêmes exports. C'est une fuite de données entre comptes.
- Un compte standard, voire anonyme, peut supprimer ce dataset partagé :
  `delete_view` autorise explicitement `dataset.user is None`.
- `sample_view`, `upload_view` et `url_view` n'exigent pas de connexion : un
  visiteur anonyme peut importer des fichiers ou consommer du disque.
- Ne pas autoriser un membre à supprimer un dataset partagé. Réserver cette
  opération à un administrateur ou créer une copie par utilisateur avant
  activation/modification.
- Pour les jeux d'exemple, préférer un modèle « template en lecture seule » et
  des artefacts **namespacés par utilisateur** (ou une copie de la ligne
  `Dataset` par utilisateur), afin que prétraitement, modèles et leaderboard
  soient isolés.
- Appliquer systématiquement les règles propriétaire/admin à l'activation,
  l'affichage, la suppression, le téléchargement et tout endpoint utilisant un
  dataset.
- Ne jamais traiter la possession d'un identifiant ou son stockage en session
  comme une autorisation.

### [P0] Fichiers médias privés
- `/media/` seul retourne 404 car l'index est désactivé ; les URLs individuelles
  ne sont pas protégées par ce fait.
- Une requête anonyme au fichier média existant testé retourne HTTP 200 en
  local. Ne pas diffuser directement les uploads privés.
- En déploiement, stocker les données sensibles hors de la racine publique et
  servir les fichiers par endpoint authentifié avec contrôle propriétaire/admin
  ou URL signée à durée limitée. Le middleware actuel exempte `/media/`.

### [P1] Durée de vie des artefacts
- Supprimer un dataset supprime son fichier source mais ne supprime pas de
  manière complète son dossier `media/projects/<dataset_id>/`.
- Nettoyer de façon fiable les artefacts associés (prétraitement, modèles,
  exports et rapports) lors de la suppression, y compris les lignes
  `TrainedModel` associées.
- Prévoir la réconciliation des fichiers orphelins et traiter les erreurs de
  suppression au lieu de les masquer.

### [P1] Robustesse de l'ingestion et limites
- Couvrir formats, encodages, séparateurs, fichiers mal formés, colonnes
  dupliquées et formats JSON variés par des tests de parsing.
- Ne pas se fier uniquement à l'extension ou à `Content-Length` ; inspecter le
  contenu, limiter la mémoire et rejeter les fichiers trop grands.
- Pour les gros datasets, éviter de recalculer le DataFrame entier à chaque
  requête ; utiliser cache borné, streaming/traitement par lots et quotas.
- Afficher des erreurs de parsing utiles sans exposer de détails internes.

### [P1] Qualité du prétraitement
- Le `ColumnTransformer` (imputation, encodage, scalers) est bien ajusté sur
  `X_train` uniquement, ce qui est correct. En revanche, le **seuil de
  suppression des colonnes trop incomplètes** est calculé sur le DataFrame
  complet *avant* le `train_test_split` (`pipeline.py`, étape 1). Le taux de
  valeurs manquantes de la colonne est une information agrégée qui traverse
  ainsi le split. Calculer ce seuil sur le train (ou le documenter comme une
  décision pré-split sans conséquence sur les modèles).
- Tester dataset vide, une seule ligne/classe, cible constante, uniquement des
  colonnes catégorielles, catégories inconnues, valeurs infinies, dates, texte
  à forte cardinalité et données très rares.
- Expliquer les colonnes exclues et faire confirmer les décisions automatiques
  avant d'appliquer le pipeline.
- Valider que les données et labels restent alignés après suppression de lignes.

## Membre 3 — EDA et visualisations

### [P1] Exactitude et lisibilité des diagnostics
- Ajouter des tests numériques de référence pour statistiques, corrélations et
  diagnostics, pas seulement vérifier qu'une page répond.
- Indiquer unités, nombre de lignes utilisées, valeurs manquantes,
  transformations et limites d'interprétation de chaque graphique.
- Pour les classes déséquilibrées, proposer les courbes précision-rappel et
  matrices de confusion normalisées.
- Afficher un état approprié lorsqu'une visualisation ne s'applique pas au
  modèle, à la tâche ou au nombre d'échantillons.

### [P1] Taille des données et réactivité
- L'échantillonnage des points est déjà en place (`plot_factory.py`), mais le
  taux n'est pas affiché et n'est pas réglable. Afficher « n points sur N » et
  permettre de choisir les variables ou de réduire l'échantillon.
- Fixer des limites pour pairplots, nuages 3D, PCA et diagnostics ; éviter de
  bloquer la requête sur un dataset volumineux.
- Vérifier que les vues lazy (HTMX) appliquent les mêmes règles d'erreurs et de
  permissions que la page principale.
- Harmoniser thème, légendes, couleurs, infobulles et exports Plotly entre EDA
  et diagnostics.

### [P1] Interprétation et rigueur
- Documenter que corrélation n'implique pas causalité, que PCA est une
  projection et que l'importance des variables n'est pas une explication
  causale.
- S'assurer que les diagnostics utilisent le bon modèle et les bonnes données
  (train/test) ; afficher explicitement l'ensemble utilisé.
- Contrôler classes manquantes, ROC multi-classes, score Silhouette non défini
  et matrices contenant des valeurs non finies.
- Le cache EDA (30 min, clé par dataset) est correct pour des fichiers
  immuables, mais doit être invalidé si un dataset est remplacé ou réimporté.

### [P2] Data storytelling
- Ajouter un résumé initial des principales observations et avertissements de
  qualité avant les graphes.
- Ajouter légendes détaillées, téléchargement des graphiques et filtres
  accessibles sans surcharger les pages.

## Membre 4 — Algorithmes, évaluation, export et inférence

> **Statut au 10/12/2026 — Membre 4 :** les six actions de la checklist M4 ont
> été réalisées par **abajja**. Les points ci-dessous décrivent l'état initial
> de l'audit ; les mentions « ✅ Corrigé » indiquent ce qui a été traité dans le
> code, avec les tests de non-régression correspondants.

### [P1] Validation croisée sans fuite
- Le prétraitement est ajusté une fois sur tout `X_train` avant la validation
  croisée. `trainer.py` appelle ensuite
  `cross_val_score(self.model, X_tr, y_tr, cv=cv, ...)` sur des données **déjà
  transformées** : les folds réutilisent des imputations, encodages ou scalers
  qui ont vu les exemples de validation des folds. Le score CV peut être
  optimiste.
- Pour une évaluation CV fiable, faire tenir prétraitement et modèle dans un
  pipeline Scikit-learn évalué dans chaque fold, ou appliquer une stratégie
  équivalente où chaque transformation est ajustée seulement sur le
  sous-ensemble d'entraînement du fold.
- ✅ **Corrigé :** `PreparedData` expose `X_train_raw` / `X_test_raw` et
  `train_model_for_dataset` évalue un `Pipeline(ColumnTransformer, modèle)` sur
  la trame brute, réajusté dans chaque fold.
- Garder le jeu de test final isolé jusqu'à l'évaluation finale.

### [P1] Robustesse de l'entraînement
- `apps/ml_engine/views.py::train_view` exécute
  `cv_folds = int(request.POST.get("cv_folds", 5))` **avant** le bloc `try`.
  Une valeur non numérique provoque une erreur 500. Valider les paramètres et
  afficher une erreur de formulaire utile.
- Le `except (MLEngineError, ValueError, Exception)` est redondant (attraper
  `Exception` couvre le reste) et trop large. Distinguer avertissement, erreur
  attendue et échec réel ; journaliser la cause.
- ✅ **Corrigé :** `cv_folds` est validé avant le `try`, les `except` sont
  séparés et l'exception inattendue est journalisée. L'erreur CV est conservée
  dans `TrainingResult.cv_error` et affichée en avertissement.
- Les erreurs CV sont silencieusement transformées en absence de score
  (`except Exception:` dans `trainer.py`). Ne pas afficher de score CV comme
  fiable si l'évaluation a échoué ; exposer la cause ou un avertissement.
- Ne pas ignorer silencieusement les avertissements scikit-learn ; afficher
  ceux qui sont pertinents, notamment la convergence MLP.
- Tester hyperparamètres hors plage, données trop petites, classes absentes,
  modèles sans `predict_proba`, scores non finis et tâches incompatibles.

### [P1] Historique et persistance des modèles
- Le stockage du modèle « latest » par dataset remplace l'entraînement
  précédent ; le leaderboard ne conserve qu'une entrée par algorithme
  (`record_in_leaderboard` remplace l'entrée de même `algo_key`).
- Persister chaque exécution avec identifiant, utilisateur, dataset, paramètres,
  métriques, date, statut et chemin/version de l'artefact.
- `TrainedModel.joblib_path` n'est jamais renseigné : `train_view` crée la ligne
  sans chemin, alors que l'artefact est écrit dans `latest_model.joblib`. La
  base prétend donc enregistrer un modèle sans lien vers son fichier.
- ✅ **Corrigé :** chaque exécution écrit `model_<run_id>.joblib` /
  `result_<run_id>.json`, et `train_view` renseigne `joblib_path` avec
  `result.artifact_path`.
- `clear_models` supprime les fichiers du dossier mais **pas** les lignes
  `TrainedModel` ; la remise à zéro laisse des enregistrements orphelins. Il
  avale aussi toutes les exceptions (`except Exception: pass`).
- ✅ **Corrigé :** `clear_models` supprime les fichiers et les lignes
  `TrainedModel` (filtrées par utilisateur si fourni), avec journalisation des
  erreurs de suppression.
- Rendre les écritures atomiques et protéger les entraînements simultanés
  contre l'écrasement du modèle, des résultats ou du leaderboard.

### [P1] Qualité des métriques et comparateur
- Comparer les modèles avec une métrique sélectionnée selon le besoin métier,
  au lieu d'un score unique implicite. Montrer définition, sens et limites.
- Ajouter choix de stratégie CV, graines et distribution des résultats ; séparer
  entraînement, CV et test dans le rapport.
- Confirmer que les valeurs enregistrées sont finies et sérialisables en JSON.
- Documenter scores de classification multi-classe et cas ROC-AUC non calculable.

### [P1] Export et inférence
- Un export doit combiner prétraitement et modèle de la même exécution
  persistée, pas nécessairement les fichiers « latest » partagés.
  `get_standalone_pipeline` assemble `load_pipeline(dataset)` et
  `load_latest_model(dataset)` : si l'utilisateur a entraîné deux modèles, le
  pipeline exporté peut ne pas correspondre au dernier résultat affiché.
- Vérifier la compatibilité des versions Python/Scikit-learn au rechargement et
  inscrire versions de dépendances, schéma d'entrée et métadonnées.
- Ne jamais charger un fichier Joblib fourni par un utilisateur ou depuis un
  emplacement non fiable : Joblib repose sur la désérialisation Python.
- Les erreurs de prédiction ne doivent pas renvoyer directement une exception
  brute à l'écran. `predict_view` renvoie aujourd'hui `f"... : {exc}"` dans le
  HTML HTMX, et `download_model_view` / `download_predictions_view` /
  `download_pdf_view` insèrent `str(exc)` dans les messages. Valider les
  champs, échapper les messages et répondre avec un statut HTTP approprié.
- ✅ **Corrigé :** les vues distinguent `ExportError` (message métier) des
  exceptions inattendues (message générique + `logger.exception`), et le
  fragment HTMX est échappé.
- Corriger le CSV de clustering : l'expression
  `getattr(model, "labels_", model.predict(X_mat))` évalue son argument par
  défaut **avant** l'appel ; utiliser une branche explicite. Vérifier
  l'alignement colonnes/sorties.
- ✅ **Corrigé :** branche explicite `labels_` sinon `predict`, contrôle de
  longueur et test de non-régression.
- Générer CSV/PDF à partir d'un modèle et artefact précis, sans écraser les
  exports d'autres exécutions.
- ✅ **Corrigé :** chaque exécution produit son propre CSV de prédictions
  (`predictions_<run_id>.csv` / `clustering_predictions_<run_id>.csv`) en plus
  d'un raccourci « latest » pour le téléchargement ; le PDF rappelle le
  `run_id` et le chemin de l'artefact modèle.
- `xhtml2pdf` ignore `border-collapse` (avertissement observé dans les tests) :
  vérifier visuellement le rapport PDF et adapter le CSS supporté.
- ✅ **Corrigé :** la propriété non supportée a été retirée ; le rapport inclut
  désormais les avertissements de prétraitement, l'erreur CV éventuelle, une
  section « Visualisations & Réserves d'Interprétation » et le rappel des
  exports PNG Plotly.
- Aucun contrôle de cohérence n'empêchait d'exporter un modèle entraîné sur un
  prétraitement différent (nombre de variables désaligné).
- ✅ **Corrigé :** `get_standalone_pipeline` compare `n_features_in_` du modèle
  au nombre de variables produites par le `ColumnTransformer` et refuse l'export
  avec un message invitant à réentraîner.

### [P2] Expérience de modélisation
- Expliquer les hyperparamètres et proposer des valeurs initiales adaptées au
  volume et à la nature des données.
- Présenter durée, progression, avertissements et annulation pour les calculs
  longs.
- Permettre une comparaison côte à côte avec métriques cohérentes,
  visualisations et informations sur le jeu d'évaluation.

## Domaines transversaux — Responsabilité partagée

### Sécurité, confidentialité et RBAC — [P0]
- Appliquer l'authentification à toutes les routes privées (pages, HTMX,
  téléchargements, export, inférence, reset, upload et import URL). Aujourd'hui
  seules les vues `accounts` et le dashboard le font.
- Toute action doit vérifier le propriétaire ou le rôle admin, même si le
  dataset est actif dans la session. Un identifiant ou une URL n'est pas une
  autorisation. `get_active_dataset` doit revalider la propriété.
- Protéger les fichiers média privés contre l'accès direct anonyme ; le test
  local a confirmé HTTP 200 sur l'URL directe d'un média existant.
- Isoler les artefacts des datasets d'exemple par utilisateur : ils sont
  aujourd'hui partagés via une ligne `Dataset` commune.
- Protéger opérations sensibles par CSRF, méthodes HTTP appropriées,
  validation d'entrée, limites de débit et journalisation.
- Ajouter protection anti-brute-force pour connexion/récupération et limites
  de débit pour imports, entraînements et exports.
- Éviter de divulguer des détails internes via les messages d'erreur ou logs
  (plusieurs vues renvoient `str(exc)`).
- Faire une revue de sécurité dédiée avant déploiement ; les tests généraux
  actuels ne constituent pas une certification de sécurité.

### Configuration et déploiement — [P0]
- `SECRET_KEY` est codée en dur, `DEBUG=True`, `ALLOWED_HOSTS=['*']`, et les
  URLs servent les médias lorsque DEBUG est actif. Ces valeurs conviennent au
  développement local, pas à une exposition publique.
- Lire secrets et options de déploiement depuis l'environnement ; définir une
  configuration production séparée, hosts autorisés, HTTPS, cookies sécurisés,
  HSTS et politique CSRF.
- Ajouter un backend email réel pour les liens de récupération.
- Ne jamais utiliser un compte ou mot de passe admin partagé/prévisible ; le
  README mentionne encore `admin / 123456`.
- Définir un stockage privé des médias et des règles de sauvegarde.

### Architecture, base de données et fiabilité — [P1]
- Le projet utilise SQLite localement ; migrer vers PostgreSQL pour un usage
  multi-utilisateur concurrent et déployé.
- Centraliser les règles d'accès, services d'état et cycle de vie des fichiers
  pour éviter des règles différentes entre endpoints.
- Mettre entraînements et diagnostics lourds dans des tâches de fond avec état,
  progression, reprise/échec et annulation.
- Ajouter des sauvegardes testées, une politique d'expiration des fichiers et
  une tâche de nettoyage des artefacts orphelins (fichiers et lignes
  `TrainedModel`).
- Ajouter logs structurés, surveillance, métriques de durée et consommation
  mémoire/disque, et alertes d'erreurs.
- Épingler les dépendances de `requirements.txt` (aujourd'hui seulement des
  bornes minimales, ex. `scikit-learn>=1.4.0`, `pandas>=2.2.0`) pour garantir
  la reproductibilité des modèles sérialisés en Joblib.
- Ajouter une CI reproductible : installation, `manage.py check`, migrations,
  tests, contrôles qualité et vérification des fichiers documentaires.

### Tests et critères d'acceptation — [P1]
- Tester permissions pour visiteur, membre propriétaire, membre non
  propriétaire et administrateur, sur chaque endpoint.
- Tester anonymement accès direct aux médias, téléchargements, HTMX, upload,
  import URL, entraînement et endpoints de prédiction.
- Tester l'isolation de deux utilisateurs activant ou entraînant sur le même
  jeu de démonstration (artefacts, leaderboard et exports séparés).
- Tester nettoyage des fichiers et des lignes `TrainedModel` lors des
  suppressions et remises à zéro.
- Tester erreurs de paramètres, imports mal formés, gros fichiers, échecs
  d'entraînement et exports sans artefact.
- Ajouter des tests navigateur responsive et accessibilité pour le parcours
  upload > EDA > prétraitement > entraînement > export.

## Ordre de réalisation conseillé
1. [P0] Verrouiller routes, permissions et accès données/médias ; corriger la
   suppression et le partage des datasets d'exemple.
2. [P0] Séparer paramètres locaux/production, protéger secrets et sécuriser
   l'import distant (SSRF).
3. [P1] Corriger la CV pour éviter la fuite entre folds et conserver les
   entraînements distincts avec leurs artefacts (`joblib_path`, lignes
   `TrainedModel`).
4. [P1] Fiabiliser suppression/nettoyage, erreurs d'entraînement, exports et
   prédictions (ne plus exposer `str(exc)`).
5. [P1] Aligner catalogue des 11 modèles, documentation et URLs/identifiants du
   README.
6. [P1/P2] Améliorer workflow, catalogue, thèmes, accessibilité et pages métier.
7. [P1] Mettre en place CI, logs, monitoring, sauvegardes et tests de sécurité.

## Checklist de mise en œuvre

Cochez une tâche en remplaçant `[ ]` par `[x]` après vérification. Inscrivez
le nom de la personne qui l'a réalisée sur la ligne correspondante.

### Priorité P0 — Sécurité et accès

- [x] **M1 — Activer une protection cohérente des routes privées** (middleware
  ou décorateurs) et vérifier les parcours visiteur, membre et administrateur.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** middleware `apps/accounts/middleware.py`
    (`StudioLoginRequiredMiddleware`) enregistré dans `settings.MIDDLEWARE` ;
    tout est privé par défaut, seuls `/`, `/auth/`, `/admin/`, `/docs/` et
    `/static/` restent publics. Les requêtes HTMX reçoivent un `401` +
    `HX-Redirect` vers la connexion. Tests visiteur/membre/admin ajoutés dans
    `apps/accounts/tests.py`.
- [x] **M1 — Protéger `reset_session_view`** et les endpoints d'import,
  d'entraînement et d'export par une authentification explicite.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** couverts par le middleware (reset de session, upload,
    import URL, entraînement, exports, prédiction). Test dédié
    `test_anonymous_cannot_reset_session`.
- [x] **M2 — Appliquer le contrôle propriétaire/admin à chaque opération sur
  un dataset**, et empêcher un membre de supprimer les datasets partagés.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** `datasets_for(user)` centralise le queryset autorisé
    (propriétaire, admin ou jeu de démonstration partagé) et
    `get_active_dataset` revalide la propriété à chaque appel. La suppression
    est réservée au propriétaire ou à un administrateur (les jeux partagés ne
    sont plus supprimables par un membre). Tests ajoutés.
- [x] **M2 — Isoler les artefacts des datasets d'exemple par utilisateur**
  (copie par utilisateur ou espace de stockage namespacé) pour empêcher le
  partage de modèles, leaderboards et exports entre comptes.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** `create_dataset_from_sample(slug, user=...)` crée une
    copie par compte (ligne, fichier et donc dossier d'artefacts
    `projects/<dataset_id>` distincts) au lieu de réutiliser une ligne
    partagée. La vue d'import passe l'utilisateur courant. Test d'isolation
    ajouté (deux comptes, suppression de l'un sans impact sur l'autre).
- [x] **M2 — Protéger les fichiers média privés** contre l'accès direct anonyme,
  y compris téléchargement et export.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** la route `MEDIA_URL` n'est plus exposée (même en DEBUG) ;
    les fichiers ne sortent que par des vues `FileResponse` authentifiées.
    Test : anonyme redirigé, membre authentifié obtient 404 sur une URL média.
- [x] **M2 — Sécuriser l'import par URL** contre l'accès aux hôtes locaux/privés,
  les redirections dangereuses et les téléchargements trop volumineux.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** `read_from_url` valide le schéma (http/https), refuse les
    identifiants embarqués, résout le nom d'hôte et rejette les IP privées,
    loopback, link-local et réservées. Un `HTTPRedirectHandler` dédié revalide
    chaque redirection. Timeout 20 s et plafond de taille conservés. Tests
    ajoutés (`127.0.0.1`, `localhost`, `192.168.x`, `169.254.169.254`,
    `file://`, identifiants dans l'URL). Deux faux positifs corrigés le
    11/12/2026 (IPv6 NAT64, liens de page GitHub) : détail dans la checklist
    Membre 2.
- [x] **M1 — Préparer une configuration de production sûre** : secrets dans
  l'environnement, `DEBUG=False`, hôtes autorisés, HTTPS et cookies sécurisés.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** `settings.py` lit `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`,
    `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` et les options de
    durcissement. Aucun secret n'est versionné ; `DEBUG=False` exige une clé
    (sinon `ImproperlyConfigured`). HTTPS/HSTS/cookies sécurisés activés
    automatiquement hors DEBUG, `X_FRAME_OPTIONS=DENY`,
    `SECURE_CONTENT_TYPE_NOSNIFF` et référent `same-origin`.

### Membre 1 — Architecture, UI/UX et documentation

- [x] **M1 — Aligner le catalogue UI et les fiches documentaires** pour présenter
  clairement les 11 choix du moteur (10 fiches actuellement, simple/multiple
  fusionnées).
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** chaque fiche déclare `engine_keys` ; l'en-tête du catalogue
    affiche « 10 fiches couvrant les 11 choix du moteur » et les fiches
    concernées listent leurs variantes. Tests `apps/docs_tutorials/tests.py` :
    `engine_choice_count() == 11`, unicité des clés et égalité exacte avec
    `ModelRegistry.all_algorithms()`.
- [x] **M1 — Ajouter filtres par tâche/famille et états UI** (chargement, erreur,
  aucun résultat) au catalogue d'algorithmes.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** filtres par famille (régression, arbres, noyaux, ensemble,
    voisinage, clustering, deep learning) + recherche instantanée, compteur
    `aria-live` des fiches affichées, état vide avec bouton de réinitialisation,
    panneaux `x-cloak` pour éviter le flash avant initialisation et repli
    `<noscript>` listant toutes les fiches.
- [x] **M1 — Harmoniser thème, responsive et accessibilité** : contraste,
  navigation clavier, focus visibles et petits écrans.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** lien d'évitement « Aller au contenu principal »
    (`#main-content` avec `tabindex="-1"`), anneau de focus `:focus-visible`
    global, respect de `prefers-reduced-motion`, `role="tablist"`/`role="tab"` +
    `aria-selected` et `aria-pressed` sur les filtres, grilles
    `grid-cols-1 md:grid-cols-2 lg:grid-cols-3` conservées sur petit écran.
- [x] **M1 — Mettre à jour le README** : routes exactes (`/models/`, `/export/`),
  démarrage sûr et suppression des comptes/mots de passe par défaut.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** README corrigé (`/models/`, `/diagnostics/`, `/export/`,
    `/docs/`), compte `admin / 123456` supprimé au profit de
    `createsuperuser`, section variables d'environnement (`DJANGO_SECRET_KEY`,
    `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`) et rappel des routes privées.
- [x] **M1 — Vérifier l'échappement/sanitisation du contenu Markdown** rendu via
  `|safe`, et que chaque fiche et tutoriel déclaré dispose bien de son contenu.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** `apps/docs_tutorials/sanitizer.py` (pur stdlib,
    `HTMLParser`) applique une liste blanche de balises/attributs, filtre les
    URL (`http`, `https`, `mailto`, relatif) et supprime `<script>`, `<style>`,
    `<iframe>` et gestionnaires `on*`. `render_markdown_content` sanitise
    désormais sa sortie. Tests : XSS neutralisé, Markdown légitime préservé,
    `catalog_health()` sans fichier manquant, contenu non placeholder pour les
    10 fiches et 3 tutoriels.
- [x] **M1 — Implémenter ou retirer l'indication de raccourci `⌘K`** du catalogue.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** le raccourci est réellement implémenté
    (`@keydown.window.prevent.meta.k` / `.ctrl.k` focalise la recherche),
    l'indication devient `Ctrl K` avec `aria-keyshortcuts="Control+K Meta+K"`
    et le champ porte `type="search"` + `aria-label`.

### Membre 2 — Ingestion et prétraitement

- [x] **M2 — Définir et implémenter les sources de données externes attendues** :
  connecteurs de plateformes ou prise en charge documentée des liens directs.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** les sources sont désormais explicites (README, section
    « Sources de données prises en charge ») et l'UI d'import affiche les
    formats, la limite de 50 Mo et les refus de sécurité. Le lien direct
    accepte `.csv/.tsv/.json/.xlsx` publics en http/https ; les connecteurs
    propriétaires (Google Sheets, Kaggle) ne sont pas prétendus supportés.
- [x] **M2 — Corriger l'import distant refusé à tort et les liens de page GitHub**
  (correctif du 11/12/2026, après un signalement d'utilisateur).
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** deux causes distinctes derrière le message « Les adresses
    locales ou privées ne sont pas autorisées ».
    1. **Faux positif SSRF :** sur les réseaux équipés d'une passerelle NAT64,
    `socket.getaddrinfo("github.com", …)` renvoie `64:ff9b::8c52:7904`, bloc
    que Python 3.13 marque `is_reserved` ; le contrôle refusait donc *toutes*
    les adresses encapsulées, donc tout import depuis GitHub. `_is_public_ip`
    déballe désormais les IPv6 d'encapsulation (`64:ff9b::/96` NAT64 et
    `::ffff:0:0/96` IPv4-mapped) et applique le contrôle à l'IPv4 contenue :
    `64:ff9b::8c52:7904` est acceptée, `64:ff9b::127.0.0.1` et
    `::ffff:192.168.1.10` restent refusées.
    2. **Mauvaise URL :** `github.com/<owner>/<repo>/blob/<ref>/<fichier>` est
    une page HTML, pas le fichier. `_normalise_remote_url` réécrit
    `/blob/`, `/raw/` et `/blame/` vers `raw.githubusercontent.com`, donc coller
    l'adresse de la barre d'adresse suffit. Une réponse HTML (en-tête ou
    contenu) est refusée avec un message explicite invitant à utiliser « Raw »
    au lieu d'être parsée comme du CSV.
    Aide sous le champ URL et README mis à jour. Tests :
    `test_public_ipv6_wrappers_are_not_mistaken_for_private_hosts`,
    `test_github_blob_urls_are_rewritten_to_the_raw_file`,
    `test_html_page_is_refused_with_an_explicit_message`.
    Vérifié de bout en bout sur le lien signalé → `Leads.csv` (208 Ko,
    1 265 × 13).
- [x] **M2 — Nettoyer les artefacts et lignes `TrainedModel` associés à la
  suppression d'un dataset** et ajouter un contrôle des fichiers orphelins.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** `pre_delete` supprime les lignes `TrainedModel` (le
    `SET_NULL` les laissait orphelines) et le `post_delete` existant efface
    `media/projects/<id>/`. Nouveau module `apps/datasets/maintenance.py` +
    commande `python manage.py prune_artifacts [--dry-run]` qui détecte les
    dossiers sans dataset et les modèles dont le `.joblib` a disparu. Tests :
    suppression dataset → lignes et dossier disparus ; prune dry-run/rel.
- [x] **M2 — Renforcer les limites d'import et la validation des fichiers** :
  taille, encodage, séparateur, contenu, fichiers mal formés et mémoire.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** séparateur et encodage détectés puis contrôlés ;
    guillemets non fermés et séparateur non détecté rejetés avec un message
    explicite ; en-têtes vides/dupliqués nettoyés ou refusés ; limites
    structurelles (500 colonnes, 1 000 000 lignes, 1,5 Go estimés) et 50 Mo
    pour l'upload comme pour l'URL. Tests ajoutés pour chaque refus.
- [x] **M2 — Calculer le seuil de suppression des colonnes sur le train** ou
  documenter explicitement la décision pré-split.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** le seuil de valeurs manquantes n'est plus mesuré sur le
    DataFrame complet : `build_and_fit_transform` calcule les ratios sur
    `X_train` (après découpage) puis retire la même liste de colonnes du test,
    avec une note « seuil calculé sur le train ». Test discriminant : colonne à
    33 % de manquants au global mais 25 % sur le train conservée à 30 %.
- [x] **M2 — Ajouter des tests de cas limites du prétraitement** et vérifier
  l'alignement features/cible après filtrage de lignes.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** tests ajoutés pour cible entièrement manquante, sélection
    de features inexistantes, colonne constante (scaling), et alignement
    `X_train_raw`/`y_train` (index identiques) après suppression des cibles
    manquantes et des outliers IQR. `df_clean` exclut les colonnes retirées.

### Membre 3 — EDA et visualisations

- [x] **M3 — Vérifier les graphiques et diagnostics sur les cas limites** :
  classes absentes, valeurs non finies et métriques non définies.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** `finite_numeric()` écarte les ±inf dans l'histogramme, la
    boîte à moustaches, le violon, les nuages 2D/3D et le pair plot ;
    `numeric_stats` n'utilise que les valeurs finies ; une cible à classe
    unique produit un graphique lisible + l'avertissement « Classe unique » ;
    une cible entièrement manquante n'affiche aucun graphique ; les colonnes
    constantes sont exclues de la corrélation et une matrice vide renvoie un
    état vide au lieu d'une erreur. Tests dans `EDAEdgeCaseTests`.
- [x] **M3 — Indiquer sur les graphiques les données utilisées**, unités,
  transformations, taux d'échantillonnage et avertissements d'interprétation.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** `Chart.provenance` (rendu sous chaque figure) indique le
    nombre de lignes/valeurs tracées sur le total, les lignes écartées
    (manquantes ou non finies), l'absence de conversion d'unité, le budget
    d'échantillonnage et un avertissement contextuel (« corrélation ≠
    causalité », « effectif < 30 », bornes IQR…). Le badge « échantillon »
    n'apparaît que lorsqu'un sous-échantillon est réellement appliqué.
- [x] **M3 — Rendre l'échantillonnage réglable et invalider le cache EDA** si le
  dataset change.
  - **Réalisation par (nom) :** abajja
  - **Commentaire :** sélecteur « Points affichés » (500 → 20 000, borné entre
    200 et 20 000 par `clamp_sample`) sur les trois formulaires ; la clé de
    cache inclut désormais le nom du fichier, sa date de modification et les
    dimensions du dataset, donc tout remplacement invalide les statistiques.
- [x] **M3 — Vérifier les exports Plotly PNG et spécifier les exports groupés**
  de visualisations attendus dans le rapport ou le téléchargement.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** export PNG 2× conservé sur chaque figure
    (`toImageButtonOptions`) ; nouveau bouton « Exporter les figures (PNG) » et
    fonction `mlCharts.downloadAll()` qui enregistre séquentiellement toutes
    les figures visibles avec un nom de fichier dérivé du titre. Test sur la
    configuration du rendu (`static/js/ml_charts.js`).

### Membre 4 — Modèles, évaluation et export

> **Suivi :** cocher la case `[x]` quand la tâche est terminée, puis compléter
> le nom et le commentaire. Les six tâches ci-dessous ont été réalisées par
> **abajja** le 10/12/2026.

- [x] **M4 + M2 — Corriger la validation croisée pour ajuster le prétraitement
  dans chaque fold**, sans fuite de données.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** `PreparedData` conserve désormais `X_train_raw` /
    `X_test_raw`. `train_model_for_dataset` construit un
    `Pipeline(ColumnTransformer, modèle)` évalué sur les données brutes :
    imputation, encodage et scaling sont réajustés dans chaque fold. Tests
    ajoutés dans `apps/ml_engine/tests.py`.
- [x] **M4 — Valider les paramètres d'entraînement** (dont `cv_folds` avant le
  `try`) et rendre les erreurs CV explicites au lieu de les convertir
  silencieusement en absence de score.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** `cv_folds` est converti et validé avant le `try` (message
    clair, plus de 500). Les exceptions CV sont capturées dans
    `TrainingResult.cv_error`, journalisées et affichées en avertissement ;
    les `except` trop larges de `train_view` ont été séparés
    (`MLEngineError`, `ValueError`, exception inattendue journalisée).
- [x] **M4 — Persister chaque exécution de modèle** avec ses métriques et son
  artefact, renseigner `joblib_path`, et synchroniser la remise à zéro avec la
  base de données.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** chaque entraînement écrit `model_<run_id>.joblib` et
    `result_<run_id>.json` (en plus des fichiers `latest_*`), avec `run_id` et
    `artifact_path` dans le résultat. `TrainedModel.joblib_path` est renseigné
    à la création. `clear_models` supprime les fichiers **et** les lignes
    `TrainedModel` (filtrées par utilisateur si fourni).
- [x] **M4 — Corriger et tester l'export CSV de clustering**, puis vérifier la
  cohérence entre prétraitement, modèle exporté et résultats téléchargés.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** remplacement de
    `getattr(model, "labels_", model.predict(X_mat))` par une branche explicite
    (`labels_` sinon `predict`), avec contrôle de longueur. `get_standalone_pipeline`
    vérifie désormais que le modèle et le prétraitement produisent le même
    nombre de variables (sinon `ExportError` invitant à réentraîner). Deux tests
    ajoutés dans `apps/export_inference/tests.py`.
- [x] **M4 — Vérifier le contenu du rapport PDF** et la possibilité d'exporter
  les résultats et visualisations utiles ensemble.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** le rapport inclut désormais les colonnes/lignes
    supprimées, les avertissements de prétraitement, l'éventuelle erreur CV,
    la moyenne/écart-type CV, le `run_id` et le chemin de l'artefact modèle,
    une section « Visualisations & Réserves d'Interprétation » et le rappel des
    exports PNG Plotly. La propriété CSS `border-collapse` (ignorée par
    xhtml2pdf) a été retirée pour supprimer l'avertissement. Les CSV de
    prédictions sont datés par exécution (`predictions_<run_id>.csv`) sans
    écraser ceux des autres exécutions, avec un raccourci « latest ».
- [x] **M4 — Corriger le rapport PDF qui décrivait le dernier modèle entraîné
  au lieu du champion** (correctif du 11/12/2026, après un signalement
  d'utilisateur).
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** l'en-tête lisait le classement (champion) mais les
    sections 3 (hyperparamètres) et 4 (métriques) lisaient `latest_result.json`,
    fichier unique réécrit à chaque entraînement : après un MLP puis un KNN, le
    rapport affichait « champion MLP » avec les hyperparamètres du KNN.
    `record_in_leaderboard` enregistre désormais `run_id` et `artifact_path` par
    entrée ; `_report_model()` recharge `result_<run_id>.json` du champion et
    les sections 3 et 4 le décrivent. Si l'artefact d'exécution manque
    (classements antérieurs), les hyperparamètres et métriques de test
    proviennent du classement avec un encart « Traçabilité incomplète » et des
    tirets pour les scores d'entraînement. Une mention « Dernière exécution de
    l'atelier : X » signale tout écart au lieu de le masquer. Tests :
    identité d'exécution dans le classement, description du champion quand le
    dernier run diffère, repli explicite quand le fichier de résultats manque.
    Vérifié sur le dataset Coffee_Chain : champion MLP décrit, KNN cité comme
    dernière exécution (réentraîner le MLP une fois complète son `run_id`).
- [x] **M4 — Ne plus renvoyer d'exceptions brutes** dans l'HTML HTMX ni dans les
  messages de téléchargement.
  - **Réalisé par (nom) :** abajja
  - **Commentaire :** `predict_view` et les vues de téléchargement distinguent
    `ExportError` (message métier) des exceptions inattendues (message générique
    + `logger.exception`). Le fragment HTMX est échappé via `escape()`. Test
    ajouté pour vérifier qu'un détail technique ne fuit pas.

### Tâches transversales — Équipe

- [ ] **Équipe — Ajouter des tests d'autorisation par rôle/propriétaire** pour
  chaque page, endpoint HTMX, téléchargement, export et prédiction.
  - **Réalisé par (nom) :** ______________________________
- [ ] **Équipe — Tester l'isolation de deux utilisateurs** sur un même dataset
  d'exemple et vérifier qu'ils ne partagent pas modèles ou artefacts privés.
  - **Réalisé par (nom) :** ______________________________
- [ ] **Équipe — Déplacer les entraînements longs en tâches de fond** avec état
  de progression, échec explicite et possibilité d'annulation.
  - **Réalisé par (nom) :** ______________________________
- [ ] **Équipe — Épingler les dépendances** et mettre en place CI, sauvegardes
  et observabilité : checks, migrations, tests, logs structurés et surveillance
  du stockage.
  - **Réalisé par (nom) :** ______________________________

## Note
Les constats sont basés sur le dépôt et les tests exécutés le 10/12/2026 :
`manage.py check` sans erreur, `makemigrations --check` sans changement,
178 tests réussis en 50,7 s. Une amélioration proposée n'est pas
nécessairement un défaut présent ; les éléments confirmés sont signalés par
des vérifications observables, notamment les routes anonymes, l'accès média
direct, le partage des datasets d'exemple, la CV sur données déjà
transformées et les erreurs renvoyées à l'écran.
