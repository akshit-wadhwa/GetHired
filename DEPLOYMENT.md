# GetHired — 24/7 Free-Tier Cloud Deployment & Auto-Deploy Guide

This setup runs **24/7 at $0/month**, frees your laptop's RAM/SSD, and **automatically redeploys** whenever you push future changes to GitHub `main`.

## Architecture ($0 / Month Free Tiers)

| Component | Free Hosting | Auto-Deploy Trigger |
| :--- | :--- | :--- |
| **Source Code** | GitHub (Free Private/Public Repo) | `git push origin main` |
| **Web Dashboard (`/web`)** | **Vercel** (Hobby Free Tier) | Vercel GitHub integration auto-deploys `/web` on every push |
| **Backend + 24/7 Ingestor + Postgres** | **Oracle Cloud Always Free VM** (4 OCPU / 24 GB RAM / 200 GB SSD) | `.github/workflows/deploy.yml` auto-SSHs & runs `docker compose -f docker-compose.prod.yml up -d --build` |
| **HTTPS & WSS** | **Caddy** + **DuckDNS** (Free subdomain + Let's Encrypt SSL) | Built into `docker-compose.prod.yml` |
| **Mobile Alerts** | **Firebase Cloud Messaging** (Free Spark) + **Telegram Bot** (Free) | Configured via `.env` |

---

## Step 1: Push Project to GitHub
```bash
cd GetHired
git init
git add .
git commit -m "Initial GetHired production build"
git branch -M main
git remote add origin https://github.com/<your-username>/GetHired.git
git push -u origin main
```

---

## Step 2: Provision Free 24/7 Cloud VM (Oracle Cloud Always Free)
1. Create an **Oracle Cloud Free Tier** account and launch an **Ubuntu 22.04/24.04 VM** (Ampere `VM.Standard.A1.Flex` with 2–4 OCPU & 12–24 GB RAM, or `VM.Standard.E2.1.Micro`).
2. Open inbound ports **`22` (SSH)**, **`80` (HTTP)**, and **`443` (HTTPS)** in Oracle Cloud Security List + Ubuntu `ufw`/`iptables`.
3. Create a free subdomain at [duckdns.org](https://www.duckdns.org) (e.g., `GetHired.duckdns.org`) pointing to your VM's public IP.
4. SSH into the VM and install Docker + Clone repo:
   ```bash
   curl -fsSL https://get.docker.com | sh
   sudo usermod -aG docker $USER
   git clone https://github.com/<your-username>/GetHired.git ~/GetHired
   cd ~/GetHired
   cp .env.example .env
   ```
5. Edit `.env` on the VM with strong secrets:
   - `ENVIRONMENT=production`
   - `API_DOMAIN=GetHired.duckdns.org`
   - `POSTGRES_PASSWORD=<strong-random-password>`
   - `INTERNAL_INGEST_KEY=<strong-random-secret>`
   - `API_ACCESS_TOKEN=<strong-random-token>`
   - `CORS_ORIGINS=https://<your-vercel-app>.vercel.app`
   - `GEMINI_API_KEY=<your-gemini-key>`
6. Start everything 24/7:
   ```bash
   docker compose -f docker-compose.prod.yml up -d --build
   ```

---

## Step 3: Deploy Web Dashboard to Vercel (Free)
1. Go to [vercel.com](https://vercel.com) → **Add New Project** → import your GitHub repo.
2. Set **Root Directory** to `web`.
3. Add Environment Variables:
   - `NEXT_PUBLIC_API_URL=https://GetHired.duckdns.org`
   - `NEXT_PUBLIC_WS_URL=wss://GetHired.duckdns.org`
   - `NEXT_PUBLIC_USER_COLLEGE_NAME=NIT Trichy`
4. Click **Deploy**. Every future `git push` to `main` will automatically rebuild and deploy `/web`!

---

## Step 4: Enable Auto-Deploy for Backend & Ingestor on Every `git push`
In your GitHub repo → **Settings → Secrets and variables → Actions**, add:
- `VM_HOST`: Your Oracle VM public IP
- `VM_USER`: `ubuntu`
- `VM_SSH_KEY`: Your private SSH key

Now, whenever you push any change to `main`, [deploy.yml](file:///c:/Users/akshi/OneDrive/Desktop/GetHired/.github/workflows/deploy.yml) runs all tests, builds Next.js, and automatically updates the live 24/7 VM via Docker Compose.

---

## Step 5: Free Up Laptop Disk Space
Once pushed to GitHub and deployed, you can remove heavy local build/cache folders on your laptop while keeping the lightweight code:
```powershell
Remove-Item -Recurse -Force web\node_modules, web\.next, backend\__pycache__, backend\*.db, ingestor\__pycache__
```
