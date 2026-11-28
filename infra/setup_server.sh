#!/usr/bin/env bash
# ==============================================================================
# GreenPath Server Bootstrap Script for AWS EC2 (Ubuntu 24.04 LTS / t3.micro)
# Sets up Docker, Docker Compose, 2GB Swap Memory, and Firewall
# ==============================================================================

set -euo pipefail

echo "=================================================="
echo "🌿 Starting GreenPath EC2 Server Setup"
echo "=================================================="

# 1. Update OS Packages
echo "[1/5] Updating system packages..."
sudo apt-get update -y
sudo apt-get upgrade -y
sudo apt-get install -y apt-transport-https ca-certificates curl software-properties-common gnupg lsb-release ufw

# 2. Configure 2GB Swap File (Crucial for 1GB RAM t3.micro stability)
echo "[2/5] Configuring 2GB Swap Space..."
if [ ! -f /swapfile ]; then
    sudo fallocate -l 2G /swapfile
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile
    sudo swapon /swapfile
    echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
    # Tune swappiness
    sudo sysctl vm.swappiness=20
    echo 'vm.swappiness=20' | sudo tee -a /etc/sysctl.conf
    echo "✓ 2GB swap file enabled successfully."
else
    echo "✓ Swap file already exists."
fi

# 3. Install Docker Engine & Docker Compose Plugin
echo "[3/5] Installing Docker Engine..."
if ! command -v docker &> /dev/null; then
    sudo install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    sudo chmod a+r /etc/apt/keyrings/docker.gpg

    echo \
      "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
      $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

    sudo apt-get update -y
    sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

    sudo usermod -aG docker "$USER"
    sudo systemctl enable docker
    sudo systemctl start docker
    echo "✓ Docker installed and enabled."
else
    echo "✓ Docker is already installed."
fi

# 4. Configure Firewall (UFW)
echo "[4/5] Configuring Basic Firewall (UFW)..."
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp comment 'SSH'
sudo ufw allow 80/tcp comment 'HTTP'
sudo ufw allow 443/tcp comment 'HTTPS'
sudo ufw allow 8000/tcp comment 'GreenPath API Dev'
# Enable UFW without prompting
echo "y" | sudo ufw enable

# 5. Create deployment directories
echo "[5/5] Creating application directories..."
mkdir -p ~/greenpath/data
mkdir -p ~/greenpath/logs

echo "=================================================="
echo "✅ GreenPath Server Bootstrap Complete!"
echo "Please log out and log back in to apply Docker group permissions."
echo "=================================================="
