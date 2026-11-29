# Notes Platform — Entry Layer (Frontend, Ingress & TLS)

This component is the **Entry Layer** for the **Notes Platform on Kubernetes** (`webplatform` namespace). It provides:
- A minimal Vite + React single-page UI (`frontend/`) that fetches `GET /api/notes` and submits `POST /api/notes` using relative URLs.
- A multi-stage Nginx container (`frontend:v1`) with SPA `try_files` fallback.
- Kubernetes `Deployment` (`frontend`, 2 replicas) and `ClusterIP` `Service` (`frontend-svc:80`) in `k8s/04-frontend.yaml`.
- NGINX `Ingress` (`platform-ingress`) with TLS termination (`platform-tls`) routing `/api` to `backend-svc:80` and `/` to `frontend-svc:80` in `k8s/05-ingress.yaml`.

## Build & Deploy Commands

```bash
# 1. Build the Docker image and load it into Minikube
docker build -t frontend:v1 ./frontend
minikube image load frontend:v1

# 2. Deploy the frontend Deployment and Service
kubectl apply -f k8s/04-frontend.yaml

# 3. Generate a self-signed TLS certificate and Secret (do not commit tls.key)
openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout tls.key -out tls.crt -subj "/CN=platform.local"
kubectl create secret tls platform-tls --cert=tls.crt --key=tls.key -n webplatform

# 4. Deploy the Ingress
kubectl apply -f k8s/05-ingress.yaml

# 5. Map platform.local to Minikube IP in /etc/hosts
echo "$(minikube ip) platform.local" | sudo tee -a /etc/hosts
```

## Viva Screenshot Checklist

- [ ] `kubectl get ingress -n webplatform` showing `ADDRESS` and `80, 443`
- [ ] `curl -k https://platform.local/` and `curl -k https://platform.local/api/notes`
- [ ] Scaled pods (`kubectl scale deployment/frontend -n webplatform --replicas=4` and `kubectl get pods -n webplatform`)
- [ ] Browser page at `http://platform.local` / `https://platform.local` showing the Notes UI
- [ ] HTTPS lock / certificate prompt in browser confirming TLS termination

