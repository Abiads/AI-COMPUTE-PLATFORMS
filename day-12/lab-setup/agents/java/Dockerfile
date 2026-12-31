FROM jenkins/ssh-agent:jdk17

USER root

# Install Maven, Docker CLI, and common build utilities (JDK 17 and git are already in base image)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
      ca-certificates \
      curl \
      gnupg \
      maven \
      unzip \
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

# Ensure agent workspace directory exists, is owned by jenkins, and jenkins can access docker.sock over SSH
RUN mkdir -p /home/jenkins/agent /home/jenkins/.m2 && \
    chown -R jenkins:jenkins /home/jenkins/agent /home/jenkins/.m2 && \
    usermod -aG root jenkins
# Note: setup-sshd entrypoint requires root to configure /etc/environment and start sshd
