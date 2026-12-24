# GetHired

Near-real-time job, internship, and walk-in drive aggregator tailored exclusively for an **MCA final-year student in India** (All-India + Remote).

## Monorepo Architecture

```text
GetHired/
├── docker-compose.yml          # Postgres, Redis, Backend, Ingestor, Web
├── .env.example                # API keys, IMAP creds, Telethon session, FCM, Referral profile
├── backend/                    # FastAPI + SQLAlchemy (Postgres/SQLite) + WebSocket + FCM + Poster OCR + Referral AI/CRM
├── ingestor/                   # 24/7 Async Engine: JobSpy, Direct ATS JSON, Telethon, IMAP + 2-Stage MCA Pipeline
├── web/                        # Next.js 15 + React 19 + Tailwind CSS (3-tab dashboard, live WS, Referral Drawer)
└── android/                    # Flutter Android app (3-tab bottom nav, FCM push, Poster OCR upload, Referral Sheet)
```

---

## 1. Quick Start (Local Development — Zero Docker Required)

### Step 1: Configure `.env`
```bash
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY, USER_COLLEGE_NAME, USER_RESUME_URL, etc.
```

### Step 2: Start Backend (FastAPI + SQLite)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Step 3: Start 24/7 Ingestion Engine
```bash
cd ingestor
python -m venv .venv
pip install -r requirements.txt
python main.py
```

### Step 4: Start Web Dashboard (Next.js)
```bash
cd web
npm install
npm run dev
# Open http://localhost:3000
```

---

## 2. Full Stack with Docker Compose

```bash
cp .env.example .env
# Set DATABASE_URL=postgresql+asyncpg://GetHired:GetHired_secret@postgres:5432/gethired in .env
docker compose up --build -d
```

- **Web Dashboard**: `http://localhost:3000`
- **Backend API & Swagger Docs**: `http://localhost:8000/docs`
- **Live WebSocket Feed**: `ws://localhost:8000/ws/feed`

---

## 3. Collector Setup Notes

- **Collector A (`python-jobspy`)**: Runs India-wide and separate Remote queries (`hours_old=2`, `results_wanted=20`, jitter + optional proxies). Never combines `hours_old` with `is_remote`/`job_type` on Indeed calls.
- **Collector B (Direct ATS JSON)**: Polls Greenhouse, Lever, Ashby, SmartRecruiters, and Workday from `ingestor/companies.yaml`. Auto-discover new slugs from Google Alerts RSS:
  ```bash
  cd ingestor
  python discover_ats.py --rss "https://www.google.com/alerts/feeds/YOUR_FEED_ID"
  ```
- **Collector C (Telethon Real-Time Telegram)**: Set `TELETHON_ENABLED=true`, `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, and `TELEGRAM_CHANNELS` in `.env`. On first run, Telethon prompts for your phone OTP once and persists the session in `ingestor/sessions/`.
- **Collector D (Gmail IMAP)**: Create a dedicated Gmail + 16-char App Password, subscribe to instant alerts on Naukri, LinkedIn, Indeed, Foundit, Internshala, Unstop, Cutshort, and Google Alerts (`site:greenhouse.io OR site:lever.co ("MCA" OR "fresher" OR "intern") ("India" OR "remote")`), and set `IMAP_ENABLED=true`.
- **Collector E (Poster OCR)**: Upload walk-in hoardings/notices from the Web header (**Scan Poster**) or Android AppBar camera icon (`POST /api/v1/ingest/poster`).

---

## 4. Free / Low-Cost Production Deployment

1. **Backend + Ingestor + Postgres**: Deploy on **Oracle Cloud Always Free VM** (Ampere A1 4 OCPU / 24 GB RAM) using `docker compose up -d`. Put **Cloudflare Tunnel** or **Caddy** in front for automatic HTTPS (`wss://` + `https://`).
2. **Web Dashboard**: Deploy `/web` to **Vercel** (Hobby Free tier) with `NEXT_PUBLIC_API_URL=https://api.yourdomain.com` and `NEXT_PUBLIC_WS_URL=wss://api.yourdomain.com`.
3. **Firebase Cloud Messaging (FCM)**:
   - Create a free Firebase project, download `firebase-service-account.json` to the repo root (mounted into `backend`), and download `google-services.json` into `android/android/app/`.
4. **Build Android Release APK**:
   ```bash
   cd android
   flutter pub get
   flutter build apk --release --dart-define=API_BASE_URL=https://api.yourdomain.com --dart-define=USER_COLLEGE_NAME="NIT Trichy"
   # Output: android/build/app/outputs/flutter-apk/app-release.apk
   ```
