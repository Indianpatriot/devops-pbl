#!/usr/bin/env bash
set -euo pipefail

# Delete the entire webplatform namespace (and all resources/PVCs inside it).
# Pass --yes (or -y) to skip the interactive confirmation prompt.

NAMESPACE="webplatform"
AUTO_YES=false

if [[ "${1:-}" == "--yes" || "${1:-}" == "-y" ]]; then
  AUTO_YES=true
fi

if [[ "$AUTO_YES" == false ]]; then
  read -r -p "This will permanently delete namespace '$NAMESPACE' and all its data (including db-pvc). Continue? [y/N] " REPLY
  if [[ ! "$REPLY" =~ ^[Yy]$ ]]; then
    echo "Aborted."
    exit 0
  fi
fi

echo "Deleting namespace '$NAMESPACE'..."
kubectl delete namespace "$NAMESPACE" --ignore-not-found=true
echo "Cleanup complete."
