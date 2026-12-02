# Compte rendu — Lab 3 : Manipulation avec Helm

**Réalisé par :** Syrine Guesmi  
**Date :** 2 décembre 2026  
**Dépôt GitHub :** <https://github.com/Syrine0806/helm-lab3>  
**Outils :** Helm v4.3.2 · kubectl v1.37.3 · kind v0.33.0 · Kubernetes v1.37.0 · macOS (Colima)

Toutes les captures de ce compte rendu montrent la sortie réelle des commandes, exécutées sur un cluster
Kubernetes local. Chaque sortie est enregistrée telle quelle dans [`docs/logs/`](docs/logs/), puis mise en image
dans [`docs/screenshots/`](docs/screenshots/).

---

## 1. Objectifs et environnement

L'objectif du TP est de :

1. comprendre l'architecture de Helm : chart, release, values, repository ;
2. utiliser un chart public (Bitnami NGINX) : installation, upgrade, rollback, suppression ;
3. personnaliser un déploiement avec un fichier `values.yaml` ;
4. écrire sa propre charte, la déployer sur deux environnements (dev, production), puis la publier dans un dépôt local.

### Adaptations par rapport à l'énoncé

L'énoncé est écrit pour Windows et date d'avant certains changements de Bitnami et de Helm 4. Voici les adaptations faites :

| Énoncé | Réalisé | Raison |
|---|---|---|
| `choco install kubernetes-helm` | `brew install helm` | Poste sous macOS |
| `Remove-Item mychart/templates/*.yaml` | `rm mychart/templates/*.yaml …` | Équivalent shell macOS |
| `--set image.tag=1.25` (Bitnami) | Exécuté tel quel, ce qui a fait échouer l'upgrade (puis rollback) | Depuis le 28/08/2025, `docker.io/bitnami/nginx` ne publie plus que le tag `latest` |
| `tag: 1.25` dans `custom-values.yaml` | Image épinglée par **digest** `sha256:…` | Le tag 1.25 n'existe plus ; le digest garantit une image identique à chaque déploiement |
| `helm upgrade … --set image.tag=1.25` | Ajout de `--reuse-values` | Sans ce flag, Helm repart des valeurs par défaut et perd `service.type=ClusterIP` |
| Repo local sur `localhost:8080` | `localhost:18080` | Le port 8080 était déjà utilisé sur le poste |

---

## 2. Partie 1 : Architecture Helm

| Concept | Définition |
|---|---|
| **Chart** | Paquet Helm : templates YAML et métadonnées (`Chart.yaml`, `values.yaml`, `templates/`) |
| **Release** | Instance d'un chart installée dans un cluster. Chaque install, upgrade ou rollback crée une nouvelle *révision* |
| **Values** | Paramètres injectés dans les templates (`values.yaml`, `-f fichier.yaml`, `--set clé=valeur`) |
| **Repository** | Registre distant (HTTP ou OCI) qui distribue des charts empaquetés (`.tgz` + `index.yaml`) |

Helm 4 est un client seul : il n'utilise pas de composant côté serveur comme Tiller dans Helm 2. Il parle
directement à l'API Kubernetes avec le kubeconfig, et stocke l'état de chaque release dans des Secrets du namespace.

**Installation et cluster** : Helm a été installé avec Homebrew. Un cluster kind `helm-lab` a été créé dans une VM
Colima dédiée.

![Version de Helm](docs/screenshots/01-helm-version.png)

![Cluster kind](docs/screenshots/02-cluster.png)

---

## 3. Partie 2 : Manipulation des repos et charts

### 3.1 Ajouter le repo Bitnami

`helm repo add` enregistre le dépôt, `helm repo update` télécharge son index.

![helm repo add](docs/screenshots/03-repo-add.png)

### 3.2 Chercher un chart

![helm search repo](docs/screenshots/04-search.png)

### 3.3 Installer une release

La release `my-nginx` est installée avec un Service de type `ClusterIP`. Le chart affiche ses NOTES, dont un
avertissement Bitnami sur le tag mouvant `latest`.

![helm install](docs/screenshots/05-install.png)

### 3.4 Lister les releases

![helm list](docs/screenshots/06-list.png)

### 3.5 Voir les valeurs par défaut

Le `values.yaml` du chart fait 1 310 lignes. L'extrait ci-dessous montre les sections utilisées dans ce TP.

![helm show values](docs/screenshots/07-show-values.png)

### 3.6 Upgrader la release

![helm upgrade](docs/screenshots/08-upgrade.png)

Helm indique `Upgrade complete`, pourtant le nouveau pod est en `ErrImagePull` : le tag `bitnami/nginx:1.25`
n'existe pas. L'ancien pod reste en `Running` grâce au *rolling update*, donc le service n'est pas coupé.
**Leçon** : par défaut, Helm ne vérifie pas que les pods démarrent.

![Upgrade raté](docs/screenshots/09-upgrade-failed.png)

### 3.7 Rollback

`helm rollback my-nginx 1` crée une **nouvelle révision (3)** dont le contenu est celui de la révision 1.
L'historique est conservé.

![helm rollback](docs/screenshots/10-rollback.png)

**Bonne pratique (Helm 4)** : `--rollback-on-failure` (nommé `--atomic` dans Helm 3) attend que les ressources soient
prêtes. En cas d'échec, Helm revient automatiquement en arrière : révision 4 `failed`, puis révision 5 `Rollback to 3`.

![Rollback automatique](docs/screenshots/11-rollback-auto.png)

### 3.8 Supprimer la release

Le dernier pod est en cours d'arrêt au moment de la capture.

![helm uninstall](docs/screenshots/12-uninstall.png)

---

## 4. Partie 3 : Jouer avec `values.yaml`

### 4.1 Fichier `custom-values.yaml`

Fichier : [`partie3/custom-values.yaml`](partie3/custom-values.yaml). L'image est épinglée par digest et les ressources
du conteneur sont fixées explicitement, au lieu du `resourcesPreset` que Bitnami déconseille en production.

![custom-values.yaml](docs/screenshots/13-custom-values.png)

### 4.2 Installer avec ce fichier

La version du chart est fixée (`--version 25.2.20`) pour que le déploiement soit reproductible. Résultat : 3 réplicas,
un Service ClusterIP et un Ingress pour `nginx.local`. Le cluster n'a pas d'Ingress Controller, donc l'Ingress n'a pas
d'adresse.

![Install avec -f](docs/screenshots/14-install-values.png)

### 4.3 Vérifier le rendu final

`helm get manifest` affiche les objets réellement appliqués. On y retrouve `replicas: 3`, `type: ClusterIP` et l'image
référencée par son digest. `helm get values` liste les valeurs fournies par l'utilisateur.

![helm get manifest](docs/screenshots/15-get-manifest.png)

---

## 5. Partie 4 : Créer une charte Helm from scratch

### 5.1 Créer la structure

Avec Helm 4, `helm create` génère aussi `hpa.yaml`, `httproute.yaml`, `serviceaccount.yaml` et un test.

![helm create](docs/screenshots/16-helm-create.png)

### 5.2 Nettoyer les templates par défaut

`_helpers.tpl` et `NOTES.txt` sont conservés, puis réécrits.

![Nettoyage](docs/screenshots/17-clean.png)

### 5.3 Créer les templates

Les templates de l'énoncé ont été écrits en appliquant les bonnes pratiques Helm (voir la section 7).

![Structure de la charte](docs/screenshots/18-tree.png)

![service.yaml et configmap.yaml](docs/screenshots/19-templates.png)

![deployment.yaml](docs/screenshots/19b-deployment.png)

Points notables :

- Dans l'énoncé, la **ConfigMap n'est jamais montée** dans le pod : la page « Bonjour depuis … » ne serait donc jamais
  servie. Ici, elle est montée dans `/usr/share/nginx/html`.
- L'annotation `checksum/config` change quand la ConfigMap change. Les pods sont alors **recréés automatiquement**
  lors d'un upgrade : c'est ce qui affiche « production » à l'étape 8.
- L'énoncé utilise `containerPort: {{ .Values.service.port }}`. Ici, le conteneur expose `service.targetPort` sous le
  nom `http`, et le Service cible ce nom.
- L'énoncé sélectionne les pods avec le label `app: {{ .Chart.Name }}` : deux releases de la même charte se
  mélangeraient. Ici, le sélecteur utilise aussi `app.kubernetes.io/instance` (le nom de la release).

### 5.4 Modifier `values.yaml`

Fichier : [`mychart/values.yaml`](mychart/values.yaml). Le tag est écrit entre guillemets (`"1.25"`). Sans eux,
YAML lit un nombre, et une valeur comme `1.20` deviendrait `1.2`.

![values.yaml](docs/screenshots/20-values.png)

**Validation** : `helm lint --strict` passe. Le fichier [`values.schema.json`](mychart/values.schema.json) refuse
les valeurs invalides avant tout déploiement :

![helm lint et schéma](docs/screenshots/21-lint.png)

### 5.5 Tester le rendu sans installer

![helm install --dry-run --debug](docs/screenshots/22-dry-run.png)

### 5.6 Installer la charte

Le `NOTES.txt` réécrit indique comment accéder à l'application et comment la tester.

![helm install my-app](docs/screenshots/23-install-chart.png)

### 5.7 Vérifier dans Kubernetes

![kubectl get](docs/screenshots/24-kubectl-get.png)

La page servie par NGINX contient bien la valeur `env.name` :

![curl dev](docs/screenshots/25-curl-dev.png)

`helm test` lance le pod de test défini dans `templates/tests/`. Ce pod vérifie que le Service répond avec le bon
contenu.

![helm test](docs/screenshots/26-helm-test.png)

### 5.8 Upgrader avec un nouvel environnement

Fichier : [`environments/prod-values.yaml`](environments/prod-values.yaml). Avant l'upgrade, on compare le rendu des
deux environnements avec `helm template` et `diff`. Les différences sont : 5 réplicas, le texte « production » et un
nouveau checksum.

![prod-values et diff](docs/screenshots/27-prod-values.png)

![helm upgrade prod](docs/screenshots/28-upgrade-prod.png)

![Vérification prod](docs/screenshots/29-prod-check.png)

### 5.9 Rollback

Le retour à la révision 1 remet 2 réplicas et l'environnement `dev`. Dans cette première capture, le curl a été lancé
avant que les nouveaux pods soient prêts et n'a rien renvoyé. La page est donc vérifiée dans la capture suivante.

![helm rollback my-app 1](docs/screenshots/30-rollback-chart.png)

![Vérification après rollback](docs/screenshots/31-rollback-check.png)

### 5.10 Supprimer

![helm uninstall my-app](docs/screenshots/32-uninstall-chart.png)

![Vérification suppression](docs/screenshots/32b-uninstall-check.png)

---

## 6. Bonus : Publier la charte dans un repo local

1. `helm package` crée l'archive `mychart-0.1.0.tgz`. `helm repo index` génère l'`index.yaml` du dépôt.
2. Le dossier est servi en HTTP (`python3 -m http.server 18080`).
3. Le dépôt est ajouté à Helm, puis la charte est installée depuis ce dépôt.

![helm package](docs/screenshots/33-package.png)

![helm repo add local-repo](docs/screenshots/34-local-repo.png)

![Install depuis le repo local](docs/screenshots/35-install-from-repo.png)

Pour un dépôt distant, Helm 4 permet aussi de publier dans un registre OCI :
`helm push mychart-0.1.0.tgz oci://<registre>/charts`.

---

## 7. Bonnes pratiques appliquées

| Domaine | Pratique |
|---|---|
| **Nommage** | Noms générés par `mychart.fullname` (`<release>-<chart>`, 63 caractères au maximum) ; surcharge possible avec `nameOverride` et `fullnameOverride` |
| **Labels** | Labels standard `app.kubernetes.io/*` et `helm.sh/chart` ; sélecteur limité à `name` + `instance`, qui ne changent pas d'une version à l'autre |
| **Valeurs** | `values.yaml` commenté ; surcharges par environnement dans `environments/` ; chaînes entre guillemets ; `required` sur `env.name` |
| **Validation** | `values.schema.json`, `helm lint --strict`, `helm template` et `--dry-run` avant chaque install, `helm test` après |
| **Fiabilité** | Probes liveness et readiness, `requests`/`limits`, `revisionHistoryLimit`, redémarrage des pods via `checksum/config`, `--wait` et `--rollback-on-failure` |
| **Sécurité** | `seccompProfile: RuntimeDefault`, `allowPrivilegeEscalation: false`, `automountServiceAccountToken: false`, ConfigMap montée en lecture seule, valeur échappée avec `html` |
| **Reproductibilité** | Version du chart fixée (`--version`), image épinglée par digest, version de la charte en SemVer, `appVersion` séparée |
| **Isolation** | Cluster et kubeconfig dédiés au lab, sans modifier `~/.kube/config` ni les autres environnements du poste |

---

## 8. Difficultés rencontrées et solutions

| Problème | Solution |
|---|---|
| La VM Colima partagée était saturée (load ≈ 100, 388 Mo libres) par d'autres labs : l'API server du cluster ne répondait plus | Création d'une VM Colima séparée (`colima start -p helmlab --cpu 2 --memory 3`) pour le cluster kind du lab |
| Le tag `bitnami/nginx:1.25` n'existe plus (catalogue Bitnami réduit depuis août 2025) | Upgrade raté utilisé pour démontrer le rollback ; image épinglée par digest dans la Partie 3 |
| Le port local 8081 était déjà utilisé : le premier `curl` a reçu la page d'une autre application | Vérification avec `lsof`, passage aux ports 18081 et 18080, puis réinstallation pour des captures cohérentes |
| Changements de Helm 4 : `--atomic` devient `--rollback-on-failure`, `helm list --all` n'existe plus | Utilisation des nouvelles options ; par défaut, `helm list` affiche déjà tous les statuts |

---

## 9. Conclusion

Ce TP a couvert tout le cycle de vie d'une application avec Helm :

- consommer un chart public ;
- le personnaliser avec des values ;
- écrire une charte, la valider, la déployer sur deux environnements, revenir en arrière et la publier.

Points à retenir :

- un `helm upgrade` réussi ne garantit pas que l'application fonctionne : il faut utiliser `--wait` ou
  `--rollback-on-failure` ;
- les valeurs doivent être validées par un schéma ;
- une charte réutilisable s'appuie sur des helpers, des labels standard et des surcharges par environnement, plutôt
  que sur des valeurs écrites en dur.
