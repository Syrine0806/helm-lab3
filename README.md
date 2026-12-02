# Lab 3 — Manipulation avec Helm

Réalisé par **Syrine Guesmi**. Le compte rendu complet, avec les captures d'écran, est disponible en deux formats :
[COMPTE-RENDU.md](COMPTE-RENDU.md) et [PDF](docs/Compte-rendu-Lab3-Helm-Syrine-Guesmi.pdf).

## Contenu du dépôt

```
.
├── COMPTE-RENDU.md              # Compte rendu du TP
├── partie3/custom-values.yaml   # Partie 3 : valeurs personnalisées pour bitnami/nginx
├── mychart/                     # Partie 4 : charte Helm écrite from scratch
│   ├── Chart.yaml
│   ├── values.yaml              # valeurs par défaut (environnement dev)
│   ├── values.schema.json       # validation des valeurs
│   └── templates/               # deployment, service, configmap, NOTES, helpers, tests
├── environments/prod-values.yaml  # surcharges pour la production
├── docs/
│   ├── logs/                    # sortie brute de chaque commande exécutée
│   └── screenshots/             # captures d'écran générées à partir des logs
└── tools/                       # scripts de capture et de génération du compte rendu
```

## Reproduire le TP

Prérequis : Helm 4, kubectl et un cluster Kubernetes (ici kind).

```bash
kind create cluster --name helm-lab

# Partie 2 et 3 : chart Bitnami
helm repo add bitnami https://charts.bitnami.com/bitnami && helm repo update
helm install my-nginx bitnami/nginx --version 25.2.20 -f partie3/custom-values.yaml --wait

# Partie 4 : charte maison
helm lint ./mychart --strict
helm install my-app ./mychart --wait && helm test my-app
helm upgrade my-app ./mychart -f environments/prod-values.yaml --wait --rollback-on-failure
helm rollback my-app 1
helm uninstall my-app

# Bonus : dépôt local
helm package mychart -d charts-repo/charts
helm repo index charts-repo/charts --url http://localhost:18080/charts
python3 -m http.server 18080 -d charts-repo &
helm repo add local-repo http://localhost:18080/charts
```

## Régénérer les captures et le PDF

```bash
pip install playwright markdown          # utilise le Google Chrome installé
tools/cap.sh <id> "<titre>" "<commande>"  # exécute une commande et enregistre sa sortie
python tools/render_screenshots.py       # docs/logs/*.txt -> docs/screenshots/*.png
python tools/build_report.py             # COMPTE-RENDU.md -> docs/*.pdf
```
