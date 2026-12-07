/* Notes Platform — Declarative CI/CD Pipeline
 * Flow: Checkout → Build Images → Push to Docker Hub → Deploy to Kubernetes → Verify
 * Each build produces a unique image tag equal to the Jenkins BUILD_NUMBER.
 */
pipeline {

    // Run on any available agent (the Jenkins controller itself, since no agents are configured)
    agent any

    environment {
        // Docker Hub username — read from the env var injected at container start
        HUB_USER = "${env.DOCKERHUB_USER}"
        // Unique tag per build; avoids overwriting the previous image
        TAG      = "${env.BUILD_NUMBER}"
    }

    stages {

        // ── Stage 1: Checkout ──────────────────────────────────────────────
        // Fetches the source from the Git repo defined in the job's SCM config
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        // ── Stage 2: Build Images ──────────────────────────────────────────
        // Builds Docker images on the host Docker daemon (via the mounted socket).
        // We build on host Docker so the images are immediately available to push.
        stage('Build Images') {
            steps {
                sh """
                    docker build --network=host -t ${HUB_USER}/notes-backend:${TAG}  -t ${HUB_USER}/notes-backend:latest  ./backend
                    docker build --network=host -t ${HUB_USER}/notes-frontend:${TAG} -t ${HUB_USER}/notes-frontend:latest ./frontend
                """
            }
        }

        // ── Stage 3: Push to Docker Hub ────────────────────────────────────
        // Uses the 'dockerhub-creds' credential defined in jenkins/casc/jenkins.yaml.
        // The token is never echoed; it flows only through stdin.
        stage('Push to Docker Hub') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub-creds',
                    usernameVariable: 'DH_USER',
                    passwordVariable: 'DH_PASS'
                )]) {
                    sh """
                        echo "\$DH_PASS" | docker login -u "\$DH_USER" --password-stdin
                        docker push ${HUB_USER}/notes-backend:${TAG}
                        docker push ${HUB_USER}/notes-backend:latest
                        docker push ${HUB_USER}/notes-frontend:${TAG}
                        docker push ${HUB_USER}/notes-frontend:latest
                        docker logout
                    """
                }
            }
        }

        // ── Stage 4: Deploy to Kubernetes ──────────────────────────────────
        // Applies manifests in the team contract order.
        // Backend and frontend get the new tag via sed (never edits the file on disk).
        stage('Deploy to Kubernetes') {
            steps {
                sh """
                    # Apply infra manifests that do not change between builds
                    kubectl apply -f k8s/00-namespace.yaml
                    kubectl apply -f k8s/01-db.yaml
                    kubectl apply -f k8s/02-config.yaml
                    kubectl apply -f k8s/05-ingress.yaml

                    # Swap the image tag on the fly and pipe straight into kubectl
                    sed "s|image: .*notes-backend.*|image: ${HUB_USER}/notes-backend:${TAG}|" \
                        k8s/03-backend.yaml | kubectl apply -f -

                    sed "s|image: .*notes-frontend.*|image: ${HUB_USER}/notes-frontend:${TAG}|" \
                        k8s/04-frontend.yaml | kubectl apply -f -

                    # Wait for both rolling updates to finish before declaring success
                    kubectl rollout status deployment/backend  -n webplatform --timeout=180s
                    kubectl rollout status deployment/frontend -n webplatform --timeout=180s
                """
            }
        }

        // ── Stage 5: Verify ────────────────────────────────────────────────
        // Confirms the cluster is healthy and the API endpoint responds through the Ingress.
        stage('Verify') {
            steps {
                sh """
                    kubectl get pods,svc,ingress -n webplatform

                    # Get the Minikube node IP (Jenkins runs in the minikube Docker network)
                    MINIKUBE_IP=\$(kubectl get node minikube -o jsonpath='{.status.addresses[?(@.type=="InternalIP")].address}')
                    echo "Ingress IP: \$MINIKUBE_IP"

                    # Fail the build if /api/health does not return HTTP 200
                    HTTP_CODE=\$(curl -sk -o /dev/null -w '%{http_code}' \
                        -H 'Host: platform.local' "https://\$MINIKUBE_IP/api/health")
                    echo "Health check HTTP code: \$HTTP_CODE"
                    [ "\$HTTP_CODE" = "200" ] || (echo "Health check FAILED" && exit 1)
                """
            }
        }
    }

    post {
        // Always clean up Docker login session regardless of build result
        always {
            sh 'docker logout || true'
        }
        success {
            echo "✅ Build ${env.BUILD_NUMBER} succeeded — images pushed to Docker Hub and cluster updated."
        }
        failure {
            echo "❌ Build ${env.BUILD_NUMBER} failed — check the stage output above for the root cause."
        }
    }
}

