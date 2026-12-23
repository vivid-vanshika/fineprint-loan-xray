# FinePrint

**Know what a loan really costs before you sign.**

FinePrint reads a loan agreement or loan-app terms and shows the real cost, the hidden charges and the risky clauses. It also checks health-insurance policies. Every number comes with the exact sentence and page it was taken from, and the whole app works in English and Hindi.

![Built at PU Digital Hackathon 2.0](https://img.shields.io/badge/Built%20at-PU%20Digital%20Hackathon%202.0-4353EA) ![Python](https://img.shields.io/badge/Python-FastAPI-1FA58A) ![React](https://img.shields.io/badge/React-TypeScript-8B7CFF)

Built by a team of five at **PU Digital Hackathon 2.0** (Parul University, December 2026).

![FinePrint loan cost overview](docs/screenshots/overview.png)

---

## Why

A ₹10,000 instant loan sounds cheap. After upfront fees you get ₹8,600, you repay ₹11,400 in 60 days, and the real yearly cost works out to **about 198%**. None of that is obvious from the agreement. The fees, late charges and permissions are buried in long English legal text.

*(Figures from QuickRupee, one of the fictional sample agreements in `samples/`.)*

FinePrint is for students and first-time borrowers, small business owners, Hindi-first families, and the colleges and NGOs that teach people to check a loan before signing.

## Features

| | |
|---|---|
| **Real cost overview** | Advertised vs received vs repaid, plus the true APR worked out from the cash flows |
| **Terms with proof** | 21 key terms, each marked *found*, *low confidence* or *not found*; nothing is guessed |
| **Clause impact graph** | Shows how one missed payment sets off other charges |
| **Scenario simulator** | Pay late, miss an EMI, prepay, or a rate change, using the agreement's own formulas |
| **Ask the agreement** | Answers in English or Hindi that quote the clause, or "This document doesn't say" |
| **Red-flag checks** | Based on RBI digital-lending guidelines, with separate checks for health-insurance policies |
| **Reads PDFs and photos** | pdf.js for text PDFs and Tesseract.js OCR for scans, both inside the browser |
| **Private by design** | PAN, Aadhaar, phone and account numbers are masked; nothing is stored |
| **Fast** | The first result appears in under a second; the AI double-check runs in the background |

Full feature notes are in [`docs/FEATURES.md`](docs/FEATURES.md), and the design system is in [`docs/DESIGN.md`](docs/DESIGN.md).

## Screenshots

| Clause impact graph | Scenario simulator |
|---|---|
| ![Clause graph](docs/screenshots/graph_edge.png) | ![Simulator](docs/screenshots/sim_late.png) |
| **Terms with proof** | **Ask the agreement** |
| ![Terms](docs/screenshots/terms.png) | ![Ask](docs/screenshots/ask.png) |
| **Hindi** | **Home** |
| ![Hindi](docs/screenshots/overview_hi.png) | ![Home](docs/screenshots/landing.png) |

## How it works

```
 Browser                          Backend (FastAPI)
 ───────                          ─────────────────
 PDF  → pdf.js        ┐
 Photo→ Tesseract.js  ┘──pages──▶ 1. Mask PAN / Aadhaar / phone / email
                                   2. Split into clauses (C01, C02 … with page numbers)
                                   3. Rules + APR maths (Python)   ──▶ first result, under a second
                                   4. Gemini double-checks in the background
                                   5. Every AI value verified against the text (RapidFuzz)
                                      → kept, marked low confidence, or dropped
```

- **The maths is done by code, not AI.** APR, totals and every simulator result come from formulas in Python and TypeScript.
- **The AI only reads.** Each value Gemini returns must match a real line of the document (RapidFuzz, 90+ similarity) and contain the same number, or it is thrown out.
- **No database.** Documents are never saved.

## Tech stack

| Area | Tools |
|---|---|
| Frontend | TypeScript, React 19, Vite 7, HTML/CSS, hand-built SVG charts, Lucide icons |
| Backend | Python 3.10+, FastAPI, Uvicorn, Pydantic, httpx |
| AI and verification | Google Gemini API (3.5 Flash Lite → 3.5 Flash → 2.5 Flash fallback), RapidFuzz |
| Documents | pdf.js, Tesseract.js (OCR) |
| Testing | pytest (29 tests), Playwright |

## Project structure

```
backend/
  app/
    main.py            API routes; also serves the built website
    engine.py          runs the whole analysis
    clauses.py         splits the agreement into numbered clauses
    extract_offline.py rule-based term extraction (no AI needed)
    llm.py             Gemini / Anthropic calls with model fallback
    verify.py          checks every AI value against the document (RapidFuzz)
    redact.py          masks personal details
    calc.py            APR (IRR), totals, repayment schedule
    rules.py           red-flag rules
    charges.py         reads late-fee, penal and foreclosure formulas
    graph.py           builds the clause impact graph
    terms.py           the 21-term table
    qa.py              Ask the agreement
    i18n.py            English / Hindi / Gujarati text
  tests/               29 pytest tests over all 7 samples
web/
  src/
    App.tsx            upload → analysing → dashboard
    reader.ts          PDF reading (pdf.js) and OCR (Tesseract.js)
    sim.ts             simulator maths
    charts/            waterfall, APR scale, repayment and line charts
    components/        Overview, Terms, ClauseMap, Scenarios, Ask, Evidence …
    styles.css         design system
    i18n.ts            English / Hindi interface text
samples/               7 fictional agreements (PDF + JSON) and the script that makes them
docs/                  feature notes, design system, screenshots
```

## Run it locally

### Get the code
```bash
git clone https://github.com/vivid-vanshika/fineprint-loan-xray.git
cd fineprint-loan-xray
```

### Windows (one click)
1. Install **Python 3.11+** (tick "Add to PATH") and **Node.js 20+**.
2. Build the website once:
   ```bash
   cd web
   npm install
   npm run build
   ```
3. Double-click **`setup.bat`**. It installs the Python packages, starts the server and opens `http://localhost:8000`.

### Any OS
```bash
# website
cd web && npm install && npm run build && cd ..

# backend
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                    # optional: add your Gemini key
uvicorn app.main:app --port 8000 --env-file .env
```
Open **http://localhost:8000**. Without an API key everything still works on the built-in rules; the AI double-check is just switched off.

To use it on a phone, connect the phone to the same Wi-Fi and open `http://<laptop-ip>:8000`. If the phone can't connect, run `allow_firewall.bat` once.

### Docker
```bash
docker build -t fineprint .
docker run -p 8000:8000 --env-file backend/.env fineprint
```

### Tests
```bash
cd backend && python -m pytest -q
```

## Team

| Member | Role | Contribution |
|---|---|---|
| **Divya Sinha** | Team Lead and Product Lead | Led the team, problem choice and roadmap; made the presentation and demo |
| **Vanshika Solanki** | Product Strategy and UI/UX | Decided the features and how to build them; designed the UI/UX; rules engine |
| **Aryan Singh Bhati** | Backend Developer | FastAPI server, Gemini AI checks, PDF analysis, OCR, privacy masking |
| **Satyajeet Kumar** | Frontend Developer | React website, charts, simulator, Ask chat and evidence panel |
| **Patel Aabid Abdullah** | Research and Testing | Wrote the 7 sample agreements; RBI rules research; testing and APR checks |

### Who built what in this repo
- **Aryan:** `backend/` (API, engine, AI, verification, masking, extraction, APR maths, Q&A, tests), `web/src/reader.ts` (PDF and OCR), Docker and the Windows scripts
- **Vanshika:** `backend/app/rules.py`, `charges.py`, `graph.py`, `i18n.py`, `web/src/styles.css`, `web/src/i18n.ts`, `docs/`
- **Satyajeet:** `web/` (React app, components, charts, simulator, Ask, build setup)
- **Aabid:** `samples/` (sample agreements) and testing
- **Divya:** product direction, roadmap, presentation and demo

## Notes
- All sample agreements are fictional. Names like QuickRupee and Sahyog Bank are made up for testing.
- The lending-app list in `backend/data/dla_directory.json` is demo data, not RBI's live list.
- FinePrint explains what an agreement says. It is **not legal or financial advice**.
