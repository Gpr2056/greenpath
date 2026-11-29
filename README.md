# 🌿 GreenPath: Carbon & Water Aware Internal Developer Platform on AWS

> **Cloud Computing Semester-5 Project**  
> A real, production-ready Platform Engineering solution deployed on AWS EC2 (`t3.micro` free-tier), featuring closed-loop CI/CD scheduling, SRE carbon & water SLO budgets, and a custom React dark-mode portal.

---

## 🌟 Key Capabilities

1. **Closed-Loop CI/CD Gate:** Evaluates incoming GitHub Actions pipeline jobs against real-time grid carbon and water intensity. Critical workloads execute immediately; batch/standard jobs defer to clean solar/wind windows.
2. **Scope 1 & Scope 2 Water Accounting:** Implements ISO/IEC 30134-9 and The Green Grid standards to track on-site cooling water ($W_{\text{site}}$) and off-site power generation water ($W_{\text{source}}$).
3. **SRE Carbon & Water Budget SLOs:** Teams receive monthly carbon ($\text{gCO}_2\text{e}$) and water (Liters) budgets with automated burn-rate alert thresholds.
4. **Custom React UI:** Modern dark-mode dashboard built with React 18, Tailwind CSS, Lucide icons, and live charts (no default Streamlit).
5. **AWS Free-Tier Optimized:** Engineered to run on a single `t3.micro` instance (1 GB RAM + 2 GB Swap) with just 2 Docker containers (FastAPI + Nginx).

---

## 🏗️ Architecture

```
                                  [Developer]
                                       │
                               git push / PR
                                       ▼
                             [GitHub Repository]
                                       │
                              [GitHub Actions]
                                       │
                ┌──────────────────────┴──────────────────────┐
                │                                             │
      1. Quality & Lint Tests                      2. Carbon & Water Gate Step
                │                                             │
                │                                    POST /api/gate/check
                │                                             │
                ▼                                             ▼
        [Pass Tests] ◄─────────────────────────────── [RUN_NOW / DEFER]
                │
                ▼
        [SSH Deploy] ──────► [AWS EC2 (t3.micro - Free Tier)]
                             ├── Docker: Nginx (React Web SPA) :80
                             └── Docker: FastAPI Backend API   :8000
                                  ├── SQLite Database
                                  ├── Water Calculator
                                  └── Electricity Maps Engine
```

---

## 🚀 Step-by-Step Deployment Guide

### Step 1: Bootstrap your AWS EC2 Instance
1. Launch an Ubuntu 24.04 LTS instance on AWS EC2 (`t3.micro`, 30GB gp3 storage, key pair `greenpath-key.pem`).
2. SSH into your instance from your terminal:
   ```bash
   ssh -i greenpath-key.pem ubuntu@<YOUR_EC2_PUBLIC_IP>
   ```
3. Run the bootstrap script to configure 2GB swap, install Docker, and set up firewall rules:
   ```bash
   curl -sSL https://raw.githubusercontent.com/YOUR_GITHUB_USERNAME/greenpath/main/infra/setup_server.sh | bash
   ```

---

### Step 2: Push this Project to GitHub
On your local machine, open PowerShell in this directory:
```bash
git init
git add .
git commit -m "feat: complete GreenPath carbon & water aware platform"
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/greenpath.git
git push -u origin main
```

---

### Step 3: Configure GitHub Secrets for CI/CD
In your GitHub repository, navigate to **Settings** → **Secrets and variables** → **Actions** → **New repository secret**:

| Secret Name | Value |
|---|---|
| `EC2_HOST` | Your EC2 Public IPv4 address (e.g. `3.88.120.45`) |
| `EC2_SSH_KEY` | The full contents of your `greenpath-key.pem` private key |
| `ELECTRICITY_MAPS_API_KEY` | Your Electricity Maps API key |
| `GREENPATH_TELEMETRY_TOKEN` | A private random token shared by GitHub Actions and the EC2 telemetry collector |
| `SECRET_KEY` | A private random signing key for production JWTs |

Add each value under **Settings → Secrets and variables → Actions → New repository secret**. Generate `GREENPATH_TELEMETRY_TOKEN` and `SECRET_KEY` privately (for either, PowerShell can generate 32 random bytes with `[Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))`) and paste each output as its secret value. Do not send the values in chat or commit them. The deployment workflow transfers all three application secrets over SSH stdin and writes them to the server's ignored `.env` file; never put them in tracked files. `GREENPATH_TELEMETRY_TOKEN` authenticates GitHub Actions and EC2 telemetry submissions; `SECRET_KEY` signs production JWTs.

GitHub-hosted runner region is not inferred from the suggested execution region. If you can establish the actual runner grid region, add it as an Actions **variable** named `GITHUB_RUNNER_REGION`; otherwise the platform records the region as unknown and labels grid intensity as fallback. The next EC2 deployment installs a systemd collector that samples host CPU each minute and records Docker container CPU snapshots and uptime.

Workload duration and CPU utilization are measured inputs. Carbon and water values remain estimates from the instance power profile, grid intensity, PUE, site WUE, and EWIF coefficients. Each run records whether its grid data was live or fallback. In `LIVE` mode, demo seeding is disabled and pre-existing `run_hist_*` samples are excluded from production run, metric, and budget responses.

Every time code is pushed or a PR is created:
- GitHub Actions automatically runs the quality tests.
- Evaluates the **Carbon & Water Gate**.
- Deploys the latest containers to your AWS EC2 instance.
- Ingests measured run telemetry into the platform.

---

### Step 4: Access Your Live Platform
Once deployed, open your browser and navigate to:
- **React Web Portal:** `http://<YOUR_EC2_PUBLIC_IP>`
- **API Swagger Documentation:** `http://<YOUR_EC2_PUBLIC_IP>:8000/docs`

---

## 🧪 Running Local Verification Tests
To run the automated water formula & carbon model verification suite:
```bash
python tests/evaluation_experiment.py
```
This will run the 20-run simulation and generate `EVALUATION_REPORT.md` showcasing empirical carbon and water savings.
