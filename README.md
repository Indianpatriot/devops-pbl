# Notes Platform on Kubernetes

A 3-layer **Notes Platform** deployed on a local Kubernetes cluster (Minikube), demonstrating containerized microservices, persistent database storage, ConfigMaps/Secrets, ResourceQuotas, health probes, rolling updates, and Ingress routing with TLS termination.

## Architecture

```text
+--------+      HTTPS / HTTP       +-----------------------+
| Client | ----------------------> |  Ingress (nginx+TLS)  |
|        |    platform.local       |  platform-ingress     |
+--------+                         +-----------+-----------+
                                               |
                       +-----------------------+-----------------------+
                       | path: /                                       | path: /api
                       v                                               v
           +-----------------------+                       +-----------------------+
           |  Service: frontend-svc|                       |  Service: backend-svc |
           |  ClusterIP :80        |                       |  ClusterIP :80 -> 8000|
           +-----------+-----------+                       +-----------+-----------+
                       |                                               |
                       v                                               v
           +-----------------------+                       +-----------------------+
           |  Deployment: frontend |                       |  Deployment: backend  |
           |  (React + Nginx, x2)  |                       |  (API Pods + probes)  |
           +-----------------------+                       +-----------+-----------+
                                                                       |
                                                                       | DB_HOST=db-svc:5432
                                                                       v
                                                           +-----------------------+
                                                           |   Service: db-svc     |
                                                           |   ClusterIP :5432     |
                                                           +-----------+-----------+
                                                                       |
                                                                       v
                                                           +-----------------------+
                                                           |    Deployment: db     |
                                                           |  postgres:16-alpine   |
                                                           +-----------+-----------+
                                                                       |
                                                                       v
                                                           +-----------------------+
                                                           |   PVC: db-pvc (1Gi)   |
                                                           |   StorageClass: std   |
                                                           +-----------------------+
```

## Team Ownership

| Member | Layer | Responsibilities | Key Files |
| :--- | :--- | :--- | :--- |
| **Nitin** | Entry Layer | React frontend, Nginx container, Ingress routing, TLS secret | `frontend/`, `k8s/04-frontend.yaml`, `k8s/05-ingress.yaml` |
| **Pankaj** | Application Layer | Backend API, ConfigMap, liveness/readiness probes, rolling updates | `backend/`, `k8s/02-config.yaml`, `k8s/03-backend.yaml` |
| **Syed** | Data & Platform Layer | Namespace, ResourceQuota, Postgres + PVC, Secret, deploy/cleanup scripts, README | `k8s/00-namespace.yaml`, `k8s/01-db.yaml`, `scripts/`, `README.md` |

## Team Contract

| Resource / Setting | Value | Owner |
| :--- | :--- | :--- |
| **Namespace** | `webplatform` | Syed |
| **ResourceQuota** | `webplatform-quota` (20 pods, 2/4 CPU, 2Gi/4Gi RAM, 2 PVCs) | Syed |
| **Frontend Service** | `frontend-svc` (port `80` -> `80`) | Nitin |
| **Backend Service** | `backend-svc` (port `80` -> `8000`) | Pankaj |
| **Database Service** | `db-svc` (port `5432` -> `5432`) | Syed |
| **Database Secret** | `db-secret` (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`) | Syed |
| **App ConfigMap** | `app-config` (`APP_ENV`, `DB_HOST=db-svc`) | Pankaj |
| **TLS Secret** | `platform-tls` (host `platform.local`) | Nitin |
| **Image Tags** | `frontend:v1`, `backend:v1`, `postgres:16-alpine` | Nitin / Pankaj / Syed |
| **Apply Order** | `00-namespace` -> `01-db` -> `02-config` -> `03-backend` -> `04-frontend` -> `05-ingress` | All |

## Prerequisites & Deployment Steps

### Prerequisites
- Docker Engine
- `kubectl`
- `minikube` (Docker driver)
- `openssl` (for generating the local self-signed TLS certificate)

### 1. Start Minikube and Enable Ingress
```bash
minikube start --driver=docker --cpus=2 --memory=4096
minikube addons enable ingress
```

### 2. Build Local Images & Load into Minikube
```bash
docker build -t backend:v1 ./backend
docker build -t frontend:v1 ./frontend
minikube image load backend:v1
minikube image load frontend:v1
```
*(Note: `eval $(minikube docker-env)` is experimental on Minikube's `containerd` runtime and can fail with BuildKit 404 errors, so host `docker build` + `minikube image load` is recommended.)*

### 3. Deploy the Platform
```bash
./scripts/deploy.sh
```
*(Note: `deploy.sh` applies `00-namespace` through `05-ingress` in order, waits for Deployment rollouts, and skips manifests that do not exist yet.)*

### 4. Create the Self-Signed TLS Secret (if using HTTPS Ingress)
```bash
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout tls.key -out tls.crt -subj "/CN=platform.local"
kubectl create secret tls platform-tls --cert=tls.crt --key=tls.key -n webplatform
```

### 5. Map `platform.local` in `/etc/hosts`
```bash
echo "$(minikube ip) platform.local" | sudo tee -a /etc/hosts
```

### 6. Clean Up (Optional)
```bash
./scripts/cleanup.sh
# Or skip confirmation prompt:
./scripts/cleanup.sh --yes
```

## Request Flow

When a user accesses `https://platform.local/api/notes` in a browser or `curl`, the OS first resolves `platform.local` via `/etc/hosts` to the Minikube node IP. The request reaches the NGINX Ingress Controller running in the cluster, which terminates TLS using the `platform-tls` Secret and evaluates the rules in `platform-ingress`: requests matching `/api` are forwarded to `backend-svc:80` (which load-balances to `backend` Pods on container port `8000`), while all other paths (`/`) go to `frontend-svc:80` (which routes to the `frontend` Nginx/React Pods). Inside the backend Pod, the application reads `DB_HOST=db-svc` from `app-config` and credentials from `db-secret` to connect to `db-svc:5432`, which routes traffic to the PostgreSQL Pod backed by the `db-pvc` PersistentVolume. PostgreSQL executes the SQL query, persists any writes to the mounted volume, and returns the rows back up through the backend Pod, `backend-svc`, and the Ingress Controller to the client.

## Screenshot Checklist (All 3 Team Members)

### Syed (Data & Platform Layer)
- [ ] `kubectl get pvc,pv -n webplatform` showing `db-pvc` in `Bound` state
- [ ] `kubectl describe resourcequota -n webplatform` showing enforced limits and current usage
- [ ] Persistence demo: `SELECT * FROM notes;` BEFORE deleting the `db` pod, deleting the pod, waiting for `Recreate` rollout, and `SELECT * FROM notes;` AFTER showing data survived
- [ ] Quota enforcement demo: `kubectl run quota-test --image=nginx --restart=Never -n webplatform` rejected for missing `requests`/`limits`
- [ ] `kubectl get all -n webplatform` showing healthy `db` Deployment, Pod, and `db-svc`

### Pankaj (Application Layer)
- [ ] `kubectl describe configmap app-config -n webplatform` showing `APP_ENV` and `DB_HOST=db-svc`
- [ ] `kubectl rollout status deployment/backend -n webplatform` and `kubectl rollout history deployment/backend -n webplatform` demonstrating rolling update
- [ ] `kubectl describe pod -l app=backend -n webplatform` showing `Liveness` and `Readiness` probes passing
- [ ] `curl` / logs proving backend reads and writes notes to Postgres via `db-svc`

### Nitin (Entry Layer)
- [ ] `kubectl get ingress -n webplatform` showing `ADDRESS` populated and ports `80, 443`
- [ ] `curl -k https://platform.local/` and `curl -k https://platform.local/api/notes` returning valid responses
- [ ] `kubectl scale deployment/frontend -n webplatform --replicas=4` and `kubectl get pods -n webplatform`
- [ ] Browser screenshot of `https://platform.local` showing the Notes UI and TLS certificate details

## Troubleshooting

- **No `ADDRESS` on the Ingress (`kubectl get ingress -n webplatform`)**:
  Ensure the Ingress addon is enabled (`minikube addons enable ingress`) and wait 30–60 seconds for the `ingress-nginx-controller` pod in `ingress-nginx` to become `Ready` (`kubectl get pods -n ingress-nginx`).
- **404 from NGINX**:
  Verify the `Host` header matches `platform.local` (check `/etc/hosts` or test with `curl -k -H "Host: platform.local" https://$(minikube ip)/`), confirm `k8s/05-ingress.yaml` `ingressClassName: nginx` matches the controller, and check path prefixes (`/` and `/api`).
- **`ImagePullBackOff` or `ErrImageNeverPull`**:
  Confirm the image was built inside Minikube's Docker daemon (`eval $(minikube docker-env)` before `docker build`) or loaded via `minikube image load <image>:v1`, and verify `imagePullPolicy: Never` matches the exact local tag (`frontend:v1` / `backend:v1`).
- **Empty `Endpoints` (`kubectl get endpoints -n webplatform`)**:
  The Service `selector` labels do not match the Pod template labels (`app=db`, `app=backend`, `app=frontend`), or the Pod is failing its `readinessProbe`. Run `kubectl describe pod <pod> -n webplatform` and `kubectl logs <pod> -n webplatform` to inspect probe failures.
- **Pod stuck in `Pending` (ResourceQuota or PVC issue)**:
  - *Quota*: Every Pod in `webplatform` **must** declare `resources.requests` and `resources.limits` for CPU and memory, or the API server immediately rejects it (`403 Forbidden`). If a ReplicaSet/Deployment fails to create a Pod, check `kubectl describe rs -n webplatform` or `kubectl get events -n webplatform`.
  - *PVC*: Check `kubectl describe pvc db-pvc -n webplatform` and `kubectl get storageclass`. A default `StorageClass` (`standard`) must exist and `storage-provisioner` must be running in `kube-system`.

## CI/CD Pipeline

The `cicd-setup` branch adds an automated CI/CD pipeline using **Jenkins**, **Docker Hub**, and **Kubernetes**:

```text
Git commit (cicd-setup)
       |
       v
Jenkins Pipeline (http://localhost:8080)
  1. Checkout       -> Pulls code from the Git repo
  2. Build Images   -> Builds $DOCKERHUB_USER/notes-backend:<BUILD_NUMBER>
                       and $DOCKERHUB_USER/notes-frontend:<BUILD_NUMBER>
  3. Push to Hub    -> Pushes versioned tags + :latest to Docker Hub
  4. Deploy to K8s  -> Updates Deployment images on the fly & waits for rollout
  5. Verify         -> Checks pod status and /api/health via Ingress
       |
       v
Kubernetes Pods (webplatform namespace) -> NGINX Ingress (platform.local, api.platform.local)
```

### Jenkins Setup & Credentials
- **Jenkins URL**: `http://localhost:8080` (user: `admin`, password stored locally in `jenkins/.admin-password`, which is gitignored).
- **Required Host Environment Variables**:
  ```bash
  export DOCKERHUB_USER="<your-dockerhub-username>"
  export DOCKERHUB_TOKEN="<your-dockerhub-access-token>"
  ```
- **Rebuild & Restart Jenkins**:
  ```bash
  docker build -t notes-jenkins ./jenkins
  docker rm -f jenkins
  JENKINS_PASS=$(cat jenkins/.admin-password)
  docker run -d --name jenkins --restart unless-stopped \
    --user root --network minikube -p 8080:8080 \
    -v jenkins_home:/var/jenkins_home \
    -v /var/run/docker.sock:/var/run/docker.sock \
    -v "$HOME/.kube:/root/.kube:ro" \
    -v "$HOME/.minikube:$HOME/.minikube:ro" \
    -v "$(pwd):/workspace/notes-platform" \
    -v "$(pwd)/jenkins/casc:/var/jenkins_home/casc:ro" \
    -e DOCKERHUB_USER -e DOCKERHUB_TOKEN \
    -e JENKINS_ADMIN_PASSWORD="$JENKINS_PASS" \
    notes-jenkins
  ```
- **Pod Management**: Kubernetes Deployments (`backend`, `frontend`, `db`) manage ReplicaSets and Pods automatically—handling rolling updates (`kubectl rollout status/undo`), self-healing when a pod is deleted, and horizontal scaling (`kubectl scale deployment/frontend --replicas=4 -n webplatform`).
- **Demo Script**: Run `./scripts/demo.sh` for an interactive step-by-step walkthrough during a viva or presentation.
