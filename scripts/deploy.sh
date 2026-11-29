#!/usr/bin/env bash
set -euo pipefail

# Deploy the Notes Platform in the agreed team order:
# 00-namespace -> 01-db -> 02-config -> 03-backend -> 04-frontend -> 05-ingress

NAMESPACE="webplatform"

apply_if_exists() {
  local file="$1"
  if [[ -f "$file" ]]; then
    echo "Applying $file..."
    kubectl apply -f "$file"
    return 0
  else
    echo "Skipping $file (file does not exist yet)."
    return 1
  fi
}

echo "=== Step 1: Namespace and ResourceQuota ==="
kubectl apply -f k8s/00-namespace.yaml

echo "=== Step 2: Database layer (Secret, PVC, Postgres Deployment, db-svc) ==="
kubectl apply -f k8s/01-db.yaml
kubectl rollout status deployment/db -n "$NAMESPACE" --timeout=120s

echo "=== Step 3: Backend configuration (ConfigMap) ==="
apply_if_exists "k8s/02-config.yaml" || true

echo "=== Step 4: Backend Deployment and Service ==="
if apply_if_exists "k8s/03-backend.yaml"; then
  kubectl rollout status deployment/backend -n "$NAMESPACE" --timeout=120s
fi

echo "=== Step 5: Frontend Deployment and Service ==="
if apply_if_exists "k8s/04-frontend.yaml"; then
  kubectl rollout status deployment/frontend -n "$NAMESPACE" --timeout=120s
fi

echo "=== Step 6: Ingress ==="
if [[ -f tls.crt && -f tls.key ]]; then
  kubectl create secret tls platform-tls --cert=tls.crt --key=tls.key -n "$NAMESPACE" --dry-run=client -o yaml | kubectl apply -f -
fi
apply_if_exists "k8s/05-ingress.yaml" || true

echo "=== Cluster status in namespace '$NAMESPACE' ==="
kubectl get all,ingress,pvc -n "$NAMESPACE"
