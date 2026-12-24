# GetHired

**GetHired** is a near-real-time job, internship, walk-in drive, and startup opportunity aggregator built for **MCA final-year students in India** (All-India + Remote).

## Key Features

- **4 Dedicated Feeds:**
  - **Internships:** Software, backend, full-stack, data, AI/ML, and 6-month final-semester internships.
  - **Jobs:** Full-time fresher, trainee, GET, Associate Software Engineer, and SDE-1 roles (0 years prior experience required).
  - **Walk-In Drives:** In-person/virtual walk-ins, off-campus drives, and pooled campus drives across India.
  - **Startups:** Early-stage, seed-funded, and YC/startup software roles & internships.
- **2-Stage Eligibility & Quality Pipeline:**
  - **Stage 1 (Fast Regex Pre-Filter):** Filters out senior/experienced roles (1+ years), unpaid internships, and non-software roles (sales, support, marketing, HR/talent acquisition, accounting).
  - **Stage 2 (Structured AI Classification):** Classifies category, final-year eligibility (`FINAL YEAR ELIGIBLE`, `CHECK JD / UNCLEAR`, `GRADUATED ONLY`), work mode (`REMOTE`, `HYBRID`, `ONSITE`), stipend/salary, and matched tech stack.
- **Deduplication & Official ATS Priority:** Merges duplicate postings across sources via canonical `SHA256` hashing and prioritizes direct company ATS links.
- **Split-Pane Triage UI & Filters:** Quick tech-stack pills, stipend range filter, location/source filters, match scoring, duplicate city grouping, keyboard shortcuts (`J`/`K`, `S`, `X`, `Enter`), and live feed updates.
- **Smart Referral Outreach & CRM:** One-tap LinkedIn X-Ray contact discovery, AI-drafted connection notes (`<= 300` chars) and cold pitches, plus a referral follow-up tracker.
- **Poster / Notice OCR:** Upload a photo or screenshot of a physical walk-in notice to extract details directly into the **Walk-In Drives** feed.
- **Web + Android:** Responsive Next.js web dashboard and Flutter Android app with push notifications.

## Monorepo Structure

```text
GetHired/
├── backend/       # FastAPI REST + WebSocket API, SQLAlchemy models, deduplication & referral AI
├── ingestor/      # Async multi-layer collectors & 2-stage MCA eligibility pipeline
├── web/           # Next.js + React + Tailwind CSS dashboard
└── android/       # Flutter Android application
```

## Local Development

1. Copy `.env.example` to `.env` and configure your local values:
   ```bash
   cp .env.example .env
   ```
2. **Backend (FastAPI):**
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```
3. **Ingestion Engine:**
   ```bash
   cd ingestor
   pip install -r requirements.txt
   python main.py
   ```
4. **Web Dashboard (Next.js):**
   ```bash
   cd web
   npm install
   npm run dev
   ```
