FROM jenkins/ssh-agent:jdk17

USER root

# Install Python 3, pip, venv, Docker CLI, and build essentials for native Python packages
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
      ca-certificates \
      curl \
      gnupg \
      python3 \
      python3-pip \
      python3-venv \
      python3-dev \
      build-essential \
      jq && \
    install -m 0755 -d /etc/apt/keyrings && \
    curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg && \
    chmod a+r /etc/apt/keyrings/docker.gpg && \
    . /etc/os-release && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian ${VERSION_CODENAME} stable" > /etc/apt/sources.list.d/docker.list && \
    apt-get update && \
    apt-get install -y --no-install-recommends docker-ce-cli && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Ensure agent workspace and pip cache directories exist, are owned by jenkins, and jenkins can access docker.sock over SSH
RUN mkdir -p /home/jenkins/agent /home/jenkins/.cache/pip && \
    chown -R jenkins:jenkins /home/jenkins/agent /home/jenkins/.cache/pip && \
    usermod -aG root jenkins
# Note: setup-sshd entrypoint requires root to configure /etc/environment and start sshd
