#!/usr/bin/env bash
# Live demo script for Notes Platform on Kubernetes + Jenkins CI/CD
# Walks the teacher through each viva requirement with a "Press Enter to continue" pause.
# Usage: bash scripts/demo.sh
set -euo pipefail

pause() { read -rp "
=== $1 — press Enter to continue ===" _; }

MINIKUBE_IP=$(kubectl get node minikube -o jsonpath='{.status.addresses[?(@.type=="InternalIP")].address}' 2>/dev/null || minikube ip)
NS=webplatform

# ── 1. Full cluster state ────────────────────────────────────────────────────
pause "STEP 1: kubectl get all,ingress,pvc"
kubectl get all,ingress,pvc -n "$NS"

# ── 2. Ingress rules ─────────────────────────────────────────────────────────
pause "STEP 2: kubectl describe ingress"
kubectl describe ingress -n "$NS"

# ── 3. Path and host routing ─────────────────────────────────────────────────
pause "STEP 3: Path routing via curl"
echo "--- / -> frontend-svc (HTML) ---"
curl -sk -H "Host: platform.local" "https://$MINIKUBE_IP/" | head -6
echo ""
echo "--- /api/notes -> backend-svc (JSON) ---"
curl -sk -H "Host: platform.local" "https://$MINIKUBE_IP/api/notes"
echo ""
echo "--- api.platform.local/api/health (second Ingress host) ---"
curl -sk -H "Host: api.platform.local" "http://$MINIKUBE_IP/api/health"
echo ""

# ── 4. NGINX config proof ─────────────────────────────────────────────────────
pause "STEP 4: nginx.conf grep for platform.local"
kubectl exec -n ingress-nginx deploy/ingress-nginx-controller \
    -- grep -A 8 "platform.local" /etc/nginx/nginx.conf | head -25

# ── 5. Default 404 for unknown host ──────────────────────────────────────────
pause "STEP 5: Unknown host -> 404 from default backend"
curl -sk -o /dev/null -w "HTTP %{http_code}\n" -H "Host: unknown.host" "http://$MINIKUBE_IP/"

# ── 6. Jenkins pipeline and Docker Hub ───────────────────────────────────────
pause "STEP 6: Jenkins UI and Docker Hub"
echo "Open http://localhost:8080 in browser (admin / see jenkins/.admin-password)"
DUSER=${DOCKERHUB_USER:-"<your-dockerhub-user>"}
echo "Docker Hub tags: https://hub.docker.com/r/$DUSER/notes-backend/tags"
echo "Docker Hub tags: https://hub.docker.com/r/$DUSER/notes-frontend/tags"

# ── 7. Rolling update and rollback ───────────────────────────────────────────
pause "STEP 7: Rolling update + rollback"
kubectl rollout history deploy/backend -n "$NS"
echo "(Trigger a new Jenkins build to perform a rolling update, then:)"
echo "  kubectl rollout undo deploy/backend -n $NS"

# ── 8. Pod self-healing ───────────────────────────────────────────────────────
pause "STEP 8: Delete one backend pod — Kubernetes replaces it"
POD=$(kubectl get pod -l app=backend -n "$NS" -o jsonpath='{.items[0].metadata.name}')
echo "Deleting pod: $POD"
kubectl delete pod "$POD" -n "$NS"
kubectl rollout status deploy/backend -n "$NS" --timeout=60s
kubectl get pods -l app=backend -n "$NS"

# ── 9. DB persistence ────────────────────────────────────────────────────────
pause "STEP 9: DB persistence — delete Postgres pod, data must survive"
BEFORE=$(curl -sk -H "Host: platform.local" "https://$MINIKUBE_IP/api/notes")
echo "BEFORE: $BEFORE"
kubectl delete pod -l app=db -n "$NS"
kubectl rollout status deploy/db -n "$NS" --timeout=120s
AFTER=$(curl -sk -H "Host: platform.local" "https://$MINIKUBE_IP/api/notes")
echo "AFTER:  $AFTER"
[ "$BEFORE" = "$AFTER" ] && echo "✅ PASS: data survived" || echo "❌ FAIL: data differs"

