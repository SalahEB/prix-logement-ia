> Historique du projet de Hamel82, conservé comme référence. Ce déploiement est celui du projet initial.

# Prix logement IA : API de prédiction déployée dans le Cloud

Application d'intelligence artificielle qui estime le prix d'un logement à partir de
9 caractéristiques, exposée par une API FastAPI, conteneurisée avec Docker et
déployée sur AWS (Amazon ECR + ECS Express Mode, région `eu-north-1`).

## Données

« House Sales in King County, USA » : 21 613 ventes de maisons du comté de King
(Seattle, États-Unis), mai 2014 à mai 2015, licence CC0.
Source : https://www.kaggle.com/datasets/harlfoxem/housesalesprediction

Le fichier `data/kc_house_data.csv` doit être placé dans le dossier `data/`.

Variables du modèle (calculées à partir des colonnes réelles du fichier) :
surface habitable en m² (sqft_living × 0,0929), chambres, salles de bain, niveaux,
âge du bâtiment à la vente, distance au centre de Seattle (calculée à partir de la
latitude et de la longitude), bord de l'eau, état (1 à 5), qualité de construction (1 à 13).
Prix en dollars américains.

## Résultats du modèle

Nettoyage : 21 613 lignes, puis 21 436 après suppression des reventes, puis 21 418
après nettoyage ; 17 134 lignes pour l'entraînement et 4 284 pour le test.

| Modèle                  | MAE (USD) | RMSE (USD) | R²     |
|-------------------------|-----------|------------|--------|
| Régression linéaire     | 120 707   | 309 809    | 0,4182 |
| Gradient boosting (retenu) | 99 383 | 178 802    | 0,8062 |

## Installation locale (Windows PowerShell, Python 3.11)

Ce projet a été réalisé avec Python 3.11.9 et un environnement virtuel nommé `CC_venv`.
Les versions exactes des bibliothèques sont figées dans `requirements.txt`.

    python -m venv CC_venv
    .\CC_venv\Scripts\Activate.ps1
    python -m pip install -r requirements-dev.txt

À chaque nouvelle fenêtre PowerShell, il faut se replacer dans le dossier du projet et
réactiver l'environnement avec la deuxième commande.

## Entraîner le modèle

    python training/explorer.py      # exploration du jeu de données
    python training/train.py         # produit model/model.joblib et model/metadata.json

La version du modèle est la constante `VERSION_MODELE` de `training/train.py`
(1.0.0, puis 1.1.0 avec `max_iter=600`). L'empreinte SHA-256 du fichier est écrite
dans `metadata.json` et contrôlée par l'API.

## Lancer et tester l'API

    uvicorn app.main:app --reload --port 8000
    # Interface Web : http://127.0.0.1:8000/   Documentation : http://127.0.0.1:8000/docs
    python -m pytest -v
    python outils/tester_url.py http://127.0.0.1:8000

Les 12 tests automatiques doivent réussir.

## Docker

    docker build -t prix-logement-api:1.0.0 .
    docker run -d --name api-logement -p 8080:8000 prix-logement-api:1.0.0
    python outils/tester_url.py http://127.0.0.1:8080

L'image est basée sur `python:3.11-slim` (la même version que le poste de travail),
s'exécute avec un utilisateur non root (uid 10001) et contient une sonde de santé.

## Routes

| Méthode | Route         | Rôle                                         |
|---------|---------------|----------------------------------------------|
| GET     | `/`           | Interface Web                                |
| GET     | `/health`     | Sonde de santé (200 si le modèle est chargé) |
| GET     | `/model-info` | Version, métriques et empreinte du modèle    |
| POST    | `/predict`    | Prix estimé à partir d'un JSON de 9 champs   |

## Variables d'environnement

| Variable    | Rôle                                                   | Défaut  |
|-------------|--------------------------------------------------------|---------|
| `MODEL_DIR` | Dossier contenant model.joblib et metadata.json        | `model` |
| `API_KEY`   | Si définie, POST /predict exige l'en-tête `X-API-Key`  | (vide)  |
| `LOG_LEVEL` | Niveau de journalisation                               | `INFO`  |

## Déploiement sur AWS (région eu-north-1, Stockholm)

1. Se connecter avec la CLI sans clé permanente, en utilisant un profil dédié :

        aws login --profile tp-cloud
        $env:AWS_PROFILE = "tp-cloud"
        aws configure set region eu-north-1 --profile tp-cloud
        aws sts get-caller-identity

2. Préparer les variables, puis créer le dépôt ECR et publier l'image :

        $REGION = "eu-north-1"
        $COMPTE = aws sts get-caller-identity --query Account --output text
        $REGISTRE = "$COMPTE.dkr.ecr.$REGION.amazonaws.com"
        $IMAGE = "$REGISTRE/prix-logement-api:1.0.0"
        aws ecr create-repository --repository-name prix-logement-api --region $REGION --image-scanning-configuration scanOnPush=true
        aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $REGISTRE
        docker tag prix-logement-api:1.0.0 $IMAGE
        docker push $IMAGE

3. Créer le service dans la console : **Amazon ECS, Express mode, Create**, avec l'image
   publiée, le port du conteneur **8000** (et non 80), le chemin de santé `/health`,
   0,5 vCPU, 1 Go de mémoire et 1 à 2 tâches.
4. Tester l'URL publique fournie par ECS :

        python outils/tester_url.py https://<url-du-service>

5. Consulter les journaux dans CloudWatch :

        aws logs describe-log-groups --log-group-name-prefix /aws/ecs/ --region $REGION --query "logGroups[].logGroupName" --output text
        aws logs tail "<nom-du-groupe>" --since 30m --region $REGION

### Problèmes rencontrés et solutions

- **`aws login` refuse de s'exécuter** (« Profile 'default' is already configured with Access
  Key credentials ») : le profil `default` contient une ancienne clé d'accès qui pointe vers
  un autre compte. Solution : utiliser un profil séparé, `aws login --profile tp-cloud`, puis
  `$env:AWS_PROFILE = "tp-cloud"`, et comparer le champ `Account` de
  `aws sts get-caller-identity` avec l'identifiant de compte affiché dans la console.
- **`docker login` échoue sur Windows** (« Error saving credentials ... The stub received bad
  data ») : le gestionnaire d'identifiants de Docker refuse le jeton ECR, trop long. Solution :
  copier `~\.docker` vers `~\.docker-ecr`, y remplacer `config.json` par
  `{"auths": {"exemple.invalide": {}}, "currentContext": "desktop-linux"}`, puis définir
  `$env:DOCKER_CONFIG = "$HOME\.docker-ecr"` avant `docker login`. Supprimer ce dossier en fin
  de séance.
- **Commande collée sur une seule ligne dans PowerShell** : les variables doivent être
  définies ligne par ligne.
- **URL de test avec `https://https://`** : une seule occurrence de `https://` est attendue.
- **Les variables `$REGION`, `$IMAGE` et `$env:AWS_PROFILE` disparaissent** quand la fenêtre
  PowerShell est fermée : les redéfinir dans chaque nouvelle fenêtre.

### Versions du modèle

| Version | Empreinte SHA-256 (début) | Remarque                                  |
|---------|---------------------------|-------------------------------------------|
| 1.0.0   | `69d8df88c45c55b1...`     | Première version déployée                 |
| 1.1.0   | `616af200040c7440...`     | `max_iter=600` ; métriques identiques     |

Les métriques sont identiques entre les deux versions : le modèle s'arrête avant d'atteindre
le nombre maximal d'itérations. Le déploiement de la version 1.1.0 s'est fait avec la
commande Update d'ECS Express Mode, sans reconstruire de service ; l'image 1.0.0 restait
disponible dans ECR pour un retour arrière.

### Suppression des ressources

Le service ECS Express Mode a été supprimé depuis la console, puis le dépôt d'images :

    aws ecr delete-repository --repository-name prix-logement-api --region $REGION --force
    aws ecr describe-repositories --region $REGION --query "repositories[].repositoryName"

La seconde commande renvoie une liste vide (`[]`). En local : `docker stop api-logement`,
`docker rm api-logement`, `docker image prune`.

## URL de déploiement

Service déployé et testé le 21 novembre 2026 sur AWS (ECS Express Mode, région `eu-north-1`),
puis supprimé à la fin de la séance pour ne pas consommer de crédits. Pour le recréer, suivre
la section « Déploiement sur AWS » ci-dessus.

