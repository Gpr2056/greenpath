#!/usr/bin/env bash
# ==============================================================================
# GreenPath Server Bootstrap Script for AWS EC2
# Auto-detects Amazon Linux (dnf/yum) or Ubuntu (apt)
# Configures 2GB Swap Memory, Docker, Docker Compose, and Firewalls
# ==============================================================================

set -euo pipefail

# The GitHub Actions deploy job sends this value through SSH stdin so it never
# needs to appear in the repository, SSH command line, or workflow logs.
if [[ "${1:-}" == "--read-deploy-secrets-stdin" ]]; then
    if ! IFS= read -r ELECTRICITY_MAPS_API_KEY; then
        echo "ERROR: Expected Electricity Maps API key on stdin." >&2
        exit 1
    fi
    if ! IFS= read -r TELEMETRY_INGEST_TOKEN; then
        echo "ERROR: Expected telemetry ingest token on stdin." >&2
        exit 1
    fi
    if ! IFS= read -r SECRET_KEY; then
        echo "ERROR: Expected JWT signing key on stdin." >&2
        exit 1
    fi
    if [[ -z "$ELECTRICITY_MAPS_API_KEY" ]]; then
        echo "ERROR: Electricity Maps API key is empty." >&2
        exit 1
    fi
    if [[ -z "$TELEMETRY_INGEST_TOKEN" ]]; then
        echo "ERROR: Telemetry ingest token is empty." >&2
        exit 1
    fi
    if [[ -z "$SECRET_KEY" ]]; then
        echo "ERROR: JWT signing key is empty." >&2
        exit 1
    fi
fi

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

if command -v apt-get &> /dev/null; then
    echo "Detected Ubuntu / Debian (apt)..."
    sudo apt-get update -y
    sudo apt-get install -y ca-certificates curl gnupg git ufw
    sudo install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg || true
    sudo chmod a+r /etc/apt/keyrings/docker.gpg || true
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
    sudo apt-get update -y
    sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    sudo systemctl enable --now docker
    sudo usermod -aG docker "$CURRENT_USER"
elif command -v dnf &> /dev/null; then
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
fi

# 3. Ensure Docker Compose is working
echo "[3/4] Verifying Docker Compose..."
if ! docker compose version &> /dev/null; then
    echo "Installing Docker Compose standalone binary..."
    DOCKER_CONFIG="${HOME}/.docker"
    mkdir -p "$DOCKER_CONFIG/cli-plugins"
    curl -SL "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64" -o "$DOCKER_CONFIG/cli-plugins/docker-compose"
    chmod +x "$DOCKER_CONFIG/cli-plugins/docker-compose"
    sudo mkdir -p /usr/local/lib/docker/cli-plugins
    sudo cp "$DOCKER_CONFIG/cli-plugins/docker-compose" /usr/local/lib/docker/cli-plugins/docker-compose || true
fi
docker compose version || true

# 4. Clone and configure GreenPath
echo "[4/4] Setting up GreenPath application..."
if [ ! -d "$HOME/greenpath" ]; then
    git clone https://github.com/Gpr2056/greenpath.git "$HOME/greenpath"
fi

if [[ -n "${GREENPATH_DEPLOY_COMMIT_SHA:-}" ]]; then
    git -C "$HOME/greenpath" fetch origin "$GREENPATH_DEPLOY_COMMIT_SHA"
    git -C "$HOME/greenpath" checkout --detach FETCH_HEAD
else
    cd "$HOME/greenpath" && git pull origin main || true
fi

cd "$HOME/greenpath"
if [ ! -f .env ] && [ -f .env.example ]; then
    cp .env.example .env
fi
sed -i 's/APP_MODE=.*/APP_MODE=LIVE/g' .env || true

if [[ -n "${ELECTRICITY_MAPS_API_KEY:-}" ]]; then
    # Use a mode-restricted temporary file so the key is not placed in argv.
    umask 077
    secret_file=$(mktemp)
    trap 'rm -f "$secret_file"' EXIT
    printf '%s\n%s\n%s\n' "$ELECTRICITY_MAPS_API_KEY" "$TELEMETRY_INGEST_TOKEN" "$SECRET_KEY" > "$secret_file"
    python3 - "$secret_file" "$HOME/greenpath/.env" <<'PY'
import json
import pathlib
import sys

secret_path = pathlib.Path(sys.argv[1])
env_path = pathlib.Path(sys.argv[2])
secret_values = secret_path.read_text(encoding="utf-8").splitlines()
if len(secret_values) != 3:
    raise SystemExit("Expected Electricity Maps API key, telemetry token, and JWT signing key.")
api_key, telemetry_token, jwt_signing_key = secret_values
lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
for key, value in {
    "ELECTRICITY_MAPS_API_KEY": api_key,
    "TELEMETRY_INGEST_TOKEN": telemetry_token,
    "SECRET_KEY": jwt_signing_key,
}.items():
    entry = f"{key}={json.dumps(value)}"
    for index, line in enumerate(lines):
        if line.startswith(f"{key}="):
            lines[index] = entry
            break
    else:
        lines.append(entry)
env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
env_path.chmod(0o600)
PY
    unset ELECTRICITY_MAPS_API_KEY
    unset TELEMETRY_INGEST_TOKEN
    unset SECRET_KEY
fi

# Start Docker Compose
sudo docker compose down || docker compose down || true
sudo docker compose up -d --build || docker compose up -d --build

if [[ -n "${GREENPATH_DEPLOY_COMMIT_SHA:-}" ]]; then
    git checkout main
    git pull origin main || true
fi

# Collect one-minute EC2 host CPU samples and per-container CPU/runtime snapshots.
echo "Installing GreenPath EC2 telemetry collector..."
sudo tee /etc/systemd/system/greenpath-telemetry.service > /dev/null <<EOF
[Unit]
Description=GreenPath EC2 workload telemetry collector
After=docker.service
Requires=docker.service

[Service]
Type=simple
User=$CURRENT_USER
WorkingDirectory=$HOME/greenpath
ExecStart=/usr/bin/python3 $HOME/greenpath/infra/ec2_telemetry_collector.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable greenpath-telemetry.service
sudo systemctl restart greenpath-telemetry.service || sudo systemctl start greenpath-telemetry.service

echo "=================================================="
echo "✅ GreenPath Server Bootstrap Complete!"
echo "Your live platform is running at: http://$(curl -s http://checkip.amazonaws.com || echo 'YOUR_EC2_IP')"
echo "=================================================="
