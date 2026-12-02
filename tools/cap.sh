#!/usr/bin/env bash
# Exécute une commande, affiche sa sortie et l'enregistre dans docs/logs/<id>.txt
# (ligne 1 = titre de la capture, ligne 2 = commande, puis la sortie réelle).
# Usage : tools/cap.sh <id> "<titre>" "<commande>"
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
id="$1"; title="$2"; cmd="$3"
out="$ROOT/docs/logs/$id.txt"
cd "$ROOT"
{
  echo "# $title"
  echo "\$ $cmd"
  bash -c "$cmd" 2>&1
} | tee "$out"
