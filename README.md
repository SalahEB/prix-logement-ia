# Habitat IA — TP2 Cloud Native

Application de prédiction du prix d’un logement : scikit-learn, FastAPI, interface Web et Docker. Les données concernent le comté de King (Seattle) en 2014–2015 ; les estimations sont en USD.

## Origine et adaptations

Base de travail : https://github.com/Hamel82/prix-logement-ia, réalisée par mon camarade pour le même TP. Cette adaptation conserve son modèle 1.1.0 et apporte :

- des chemins de données indépendants du poste de travail ;
- une interface Habitat IA bleu et ambre, des libellés plus clairs et un état de calcul ;
- un contrôle d’intégrité avant chargement du modèle et des tests des échecs de chargement ;
- un outil de test compatible avec API_KEY et les erreurs textuelles, avec un code de sortie non nul en cas d’échec.

Les captures PNG à la racine et `validation_cloud.txt` proviennent du dépôt initial. Elles ne constituent pas des preuves de mon propre déploiement.
Le [README d’origine](docs/README_ORIGINE.md) conserve les notes AWS et l’historique comme référence ; ces instructions Cloud n’ont pas été revalidées ici.

## Installation et lancement — PowerShell

Depuis le dossier du projet :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload --port 8000
```

Interface : http://127.0.0.1:8000/ ; documentation : http://127.0.0.1:8000/docs.
Le modèle livré permet de lancer l’API sans réentraînement. Le projet d’origine et le Dockerfile utilisent Python 3.11 ; cette adaptation a été testée localement sous Python 3.12, disponible sur ce poste. La version scikit-learn est conservée.

## Vérifications locales

```powershell
python training/explorer.py
python training/train.py --help
python -m pytest -v
python outils/tester_url.py http://127.0.0.1:8000
```

Vérifié le 28 novembre 2026 : **16 tests pytest réussis**, exploration du CSV (21 613 lignes, 21 colonnes), aide du script d’entraînement et syntaxe JavaScript.
Un avertissement de dépréciation httpx/Starlette apparaît sans faire échouer les tests. L’affichage n’a pas été vérifié dans un navigateur réel.

Pour réentraîner : `python training/train.py`. Cette commande remplace les fichiers du dossier `model`. Utiliser `--data` et `--out` pour choisir d’autres chemins.
Métriques du modèle **hérité**, sans nouvel entraînement : MAE = 99 383 USD, RMSE = 178 802 USD, R² = 0,8062.
Source : https://www.kaggle.com/datasets/harlfoxem/housesalesprediction.

## Routes et configuration

| Route | Rôle |
|---|---|
| GET / | Interface Web |
| GET /health | 200 si prêt, 503 sinon |
| GET /model-info | Version, métriques et intégrité |
| POST /predict | Prédiction à partir de neuf caractéristiques |

`MODEL_DIR` choisit le dossier du modèle et `LOG_LEVEL` le niveau des journaux. Si `API_KEY` est définie, les prédictions exigent l’en-tête `X-API-Key`. L’interface accepte cette clé dans les options avancées ; l’outil de test la lit depuis la variable d’environnement `API_KEY`.

## Docker — à vérifier sur ce poste

```powershell
docker build -t habitat-ia:1.1.0 .
docker run -d --name habitat-ia -p 8080:8000 habitat-ia:1.1.0
python outils/tester_url.py http://127.0.0.1:8080
```

## Travail restant pour le rendu

- Construire et tester personnellement le conteneur Docker.
- Déployer sur son compte Azure ou AWS, tester l’URL et relever les journaux.
- Comparer les empreintes et conserver la preuve de suppression des ressources.
- Réaliser le PDF de 4 à 6 pages demandé : réponses aux questions, métriques, captures 200/422, tests local/Docker/Cloud, architecture et trajet d’une requête.
- Publier cette adaptation sur son propre dépôt GitHub.

Aucun déploiement Cloud ni push n’a été effectué pour cette adaptation.
