#!/usr/bin/env bash
# ==============================================================================
# GreenPath Server Bootstrap Script for AWS EC2
# Auto-detects Amazon Linux (dnf/yum) or Ubuntu (apt)
# Configures 2GB Swap Memory, Docker, Docker Compose, and Firewalls
# ==============================================================================

set -euo pipefail

echo "=================================================="
echo "🌿 Starting GreenPath EC2 Server Setup"
echo "=================================================="

# 1. Configure 2GB Swap File (Crucial for 1GB RAM t3.micro stability)
echo "[1/4] Configuring 2GB Swap Space..."
if [ ! -f /swapfile ]; then
    sudo fallocate -l 2G /swapfile || sudo dd if=/dev/zero of=/swapfile bs=1M count=2048
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile
    sudo swapon /swapfile
    echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
    sudo sysctl vm.swappiness=20 || true
    echo "✓ 2GB swap file enabled successfully."
else
    echo "✓ Swap file already exists."
fi

# 2. Detect Package Manager & Install Docker
echo "[2/4] Installing Docker & Git..."
CURRENT_USER="${USER:-$(whoami)}"

if command -v dnf &> /dev/null; then
    echo "Detected Amazon Linux / Fedora (dnf)..."
    sudo dnf update -y
    sudo dnf install -y docker git
    sudo systemctl enable --now docker
    sudo usermod -aG docker "$CURRENT_USER"
elif command -v yum &> /dev/null; then
    echo "Detected Amazon Linux / CentOS (yum)..."
    sudo yum update -y
    sudo yum install -y docker git
    sudo systemctl enable --now docker
    sudo usermod -aG docker "$CURRENT_USER"
elif command -v apt-get &> /dev/null; then
    echo "Detected Ubuntu / Debian (apt)..."
    sudo apt-get update -y
    sudo apt-get install -y ca-certificates curl gnupg git
    sudo install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg || true
    sudo chmod a+r /etc/apt/keyrings/docker.gpg || true
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
    sudo apt-get update -y
    sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    sudo systemctl enable --now docker
    sudo usermod -aG docker "$CURRENT_USER"
fi

# 3. Ensure Docker Compose & Buildx Plugins are installed
echo "[3/4] Configuring Docker Compose & Buildx..."
DOCKER_CONFIG="${HOME}/.docker"
mkdir -p "$DOCKER_CONFIG/cli-plugins"
sudo mkdir -p /usr/local/lib/docker/cli-plugins

# Install Buildx
curl -SL https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64 -o "$DOCKER_CONFIG/cli-plugins/docker-buildx"
chmod +x "$DOCKER_CONFIG/cli-plugins/docker-buildx"
sudo cp "$DOCKER_CONFIG/cli-plugins/docker-buildx" /usr/local/lib/docker/cli-plugins/docker-buildx

# Install Docker Compose
if ! docker compose version &> /dev/null; then
    curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 -o "$DOCKER_CONFIG/cli-plugins/docker-compose"
    chmod +x "$DOCKER_CONFIG/cli-plugins/docker-compose"
    sudo cp "$DOCKER_CONFIG/cli-plugins/docker-compose" /usr/local/lib/docker/cli-plugins/docker-compose
fi

# 4. Clone and run GreenPath
echo "[4/4] Setting up GreenPath application..."
if [ ! -d "$HOME/greenpath" ]; then
    git clone https://github.com/Gpr2056/greenpath.git "$HOME/greenpath"
else
    cd "$HOME/greenpath" && git pull origin main || true
fi

cd "$HOME/greenpath"
if [ ! -f .env ] && [ -f .env.example ]; then
    cp .env.example .env
    sed -i 's/your_electricity_maps_api_key_here/em_hfSB47PZTAy722b2batEsyqA5NJEbJUQ/g' .env
    sed -i 's/APP_MODE=DEMO/APP_MODE=LIVE/g' .env
    echo "✓ Initialized .env with live Electricity Maps configuration."
fi

echo "=================================================="
echo "✅ GreenPath Server Bootstrap Complete!"
echo "Now run:"
echo "  cd ~/greenpath && docker compose up -d --build"
echo "=================================================="

