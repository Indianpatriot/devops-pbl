# Jenkins image for Notes Platform CI/CD
# Based on official LTS with Docker CLI and kubectl for deploying to Kubernetes
FROM jenkins/jenkins:lts-jdk17

# Switch to root to install Docker CLI and kubectl (git and curl are already in the base image)
USER root

# Install Docker CLI static binary (host architecture: amd64)
# Using the static binary avoids installing the full Docker Engine inside the container
RUN curl -fsSL "https://download.docker.com/linux/static/stable/x86_64/docker-27.3.1.tgz" \
    | tar -xz --strip-components=1 -C /usr/local/bin docker/docker

# Install kubectl (matches the cluster version: v1.37.3)
RUN KUBECTL_VER=$(curl -L -s https://dl.k8s.io/release/stable.txt) && \
    curl -fsSL "https://dl.k8s.io/release/${KUBECTL_VER}/bin/linux/amd64/kubectl" \
         -o /usr/local/bin/kubectl && \
    chmod +x /usr/local/bin/kubectl

# Install Jenkins plugins via the bundled plugin CLI tool
# workflow-aggregator  → enables Declarative Pipeline
# git                  → allows SCM checkout from Git repos
# credentials-binding  → withCredentials() block for secrets
# configuration-as-code→ loads jenkins.yaml at startup
# job-dsl              → defines jobs as Groovy DSL in CASC
# pipeline-stage-view  → shows the stage UI in the Jenkins UI
RUN jenkins-plugin-cli --plugins \
    workflow-aggregator:latest \
    git:latest \
    credentials-binding:latest \
    configuration-as-code:latest \
    job-dsl:latest \
    pipeline-stage-view:latest

# Skip the interactive setup wizard and allow local file:// git checkout; config comes from CASC
ENV JAVA_OPTS="-Djenkins.install.runSetupWizard=false -Dhudson.plugins.git.GitSCM.ALLOW_LOCAL_CHECKOUT=true"
# Tell CASC where to find its config file (mounted at runtime)
ENV CASC_JENKINS_CONFIG="/var/jenkins_home/casc/jenkins.yaml"

# Allow root (container runtime user) to read bind-mounted git workspaces owned by host user
RUN git config --system --add safe.directory /workspace/notes-platform && \
    git config --system --add safe.directory /workspace/notes-platform/.git

# Switch back to the jenkins user for runtime
USER jenkins

