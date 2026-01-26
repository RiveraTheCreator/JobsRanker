# DIRECTIVES.md - Jobspy Scraper Local

## Project Overview
**Name:** Jobspy Scraper Local  
**Purpose:** A local job scraping portal built with FastAPI, Jobspy, and a static JavaScript frontend. Enables pre-configured job searches across multiple job boards, with CSV export and in-memory caching for fast results.  
**Target User:** Manual job seeker with strategic multi-market approach to employment opportunities  
**Tech Stack:** Python 3.11, FastAPI, Pandas, Jobspy 1.1.82, Docker, Vanilla JavaScript

---

## 1. ARCHITECTURE & INFRASTRUCTURE

### 1.1 Deployment
- **Container Runtime:** Docker + Docker Compose
- **Base Image:** `python:3.11-slim` (optimized for size)
- **Port Mapping:** Container port 8000 → Host port 8000
- **Volume Mounts:** `./output:/app/output` (CSV persistence)
- **Environment:** `PYTHONUNBUFFERED=1` (unbuffered stdout)
- **Build Context:** Single-stage build with requirements pinned

### 1.2 Server & API Framework
- **Framework:** FastAPI 0.115.5
- **ASGI Server:** Uvicorn 0.30.1 (standard extras: uvloop, httptools)
- **Host Binding:** 0.0.0.0:8000 (listens on all interfaces)
- **Static File Service:** StaticFiles middleware mounted at `/static`
- **Startup Hook:** Auto-runs scraping on server initialization (before accepting requests)
- **Concurrency:** `run_in_threadpool()` for async/sync bridge on `/api/run` endpoint

### 1.3 Data Storage
- **In-Memory Cache:** Single dictionary `state` with keys:
  - `last_run`: ISO 8601 timestamp of last scrape
  - `jobs`: List of job dictionaries
- **File Storage:** CSV files in `output/` directory
  - Per-profile CSVs: `{profile_name}_{timestamp}.csv`
  - Aggregate CSV: `all_jobs_{timestamp}.csv`
  - Timestamp format: `%Y%m%dT%H%M%SZ` (UTC)
  - Quoting: QUOTE_NONNUMERIC, escape character: backslash

### 1.4 Root Directories
- `ROOT_DIR`: Project root (parent of app/)
- `OUTPUT_DIR`: `{ROOT_DIR}/output` (auto-created if missing)
- `STATIC_DIR`: `{ROOT_DIR}/app/static` (HTML, JS, CSS)

---

## 2. API ENDPOINTS & CONTRACT

### 2.1 Frontend Routes (Non-Schema)
- **`GET /`** → Serves `index.html` (main job search portal)
- **`GET /ranking`** → Serves `ranking.html` (strategic ranking view)

### 2.2 API Endpoints (JSON)

#### `GET /api/jobs`
**Description:** Returns cached job results from last run (or startup).  
**Request:** None  
**Response:**
```json
{
  "last_run": "2025-01-12T15:30:45.123456+00:00",
  "count": 150,
  "jobs": [
    {
      "title": "Senior Python Developer",
      "company": "TechCorp",
      "location": "San Francisco, CA",
      "job_url": "https://...",
      "date_posted": "2025-01-11T08:00:00",
      "salary_min": 120000,
      "salary_max": 180000,
      "currency": "USD",
      "interval": "yearly",
      "job_type": "fulltime",
      "is_remote": true,
      "site": "indeed",
      "description": "Looking for...",
      "search_name": "11_NoCode_Automation_Specialist",
      ...
    }
  ]
}
```

#### `POST /api/run`
**Description:** Triggers full scraping cycle across ALL search profiles (blocking).  
**Request:** No body  
**Response:** Same structure as `GET /api/jobs` with new results  
**Behavior:** 
  - Runs sequentially through each of 15 search profiles
  - Skips profiles with errors (logs and continues)
  - Updates `state["last_run"]` with current UTC timestamp
  - Writes individual CSVs per profile + consolidated CSV
  - Updates in-memory cache before returning

#### `GET /api/profiles`
**Description:** Lists all configured search profiles.  
**Response:**
```json
{
  "profiles": [
    {
      "name": "1_USA_Tech_Support_USD",
      "site_name": ["indeed", "zip_recruiter", "glassdoor"],
      "search_term": "...",
      "location": "United States",
      "country_indeed": "USA",
      "is_remote": true,
      "results_wanted": 25,
      "hours_old": 48,
      "distance": null
    }
  ]
}
```

#### `GET /api/jobs/ranked`
**Description:** Returns jobs sorted by strategic ranking score (0-100).  
**Response:** Same as `/api/jobs` but with added fields per job:
```json
{
  "ranking_score": 78,
  "strategy_label": "🔥 PRIORIDAD MÁXIMA",
  "strategy_rationale": "Top cashflow/fit. Aplícala ya...",
  "score_components": {
    "usd_salary": 25,
    "remoto": 15,
    "zona_polanco": 0,
    "pain_points": 15,
    "tech_skills": 10,
    "seniority_fit": 10,
    "red_flags": 0,
    "freshness": 8,
    "currency_match": 5
  },
  "detected_categories": ["💰 USD o MXN alto", "🏠 Remoto/Híbrido", "🎯 Automatizable"]
}
```

#### `GET /api/debug`
**Description:** Debug endpoint showing data structure.  
**Response:**
```json
{
  "count": 150,
  "sample": [
    { "title": "...", "company": "...", ... }
  ],
  "columns": ["title", "company", "location", ...]
}
```

---

## 3. SEARCH PROFILES CONFIGURATION

### 3.1 Profile Structure
Each profile is a dictionary with:
- **name** (str): Unique ID + description (used as `search_name` in output)
- **site_name** (list): Job board sources: `["indeed", "linkedin", "glassdoor", "zip_recruiter"]`
- **search_term** (str): Boolean query with quotes, OR, operators
- **location** (str): Geographic focus (e.g., "United States", "Mexico", "Miguel Hidalgo, Ciudad de Mexico")
- **country_indeed** (str): Country code for Indeed API: `"USA"`, `"Mexico"`
- **is_remote** (bool): Filters for remote positions
- **results_wanted** (int): Max results per profile (typically 10-30)
- **hours_old** (int): Max age of listings in hours (48=2 days, 168=7 days, 336=14 days)
- **distance** (int or None): Radius in km from location (for on-site roles, null for remote)

### 3.2 Profiles List (15 total)

#### FRENTE 1: CAPITALIZACIÓN RÁPIDA (USD & REMOTO)
Goal: Quick cashflow for "Escape to NY"

1. **1_USA_Tech_Support_USD**
   - Tech support roles in USA, remote
   - Sites: Indeed, ZipRecruiter, Glassdoor
   - 25 results, 48hrs old

2. **2_USA_Data_Entry_Ops**
   - Data entry/operations in USA, remote
   - Sites: Indeed, LinkedIn
   - 25 results, 72hrs old

3. **3_Global_Customer_Success**
   - SaaS customer success roles
   - Sites: LinkedIn, Indeed
   - 20 results, 72hrs old

4. **4_Executive_Assistant_HighTicket**
   - Executive/VA roles in tech/startup
   - Sites: LinkedIn, Indeed
   - 20 results, 168hrs old

#### FRENTE 2: RED DE SEGURIDAD (MX BILINGÜE)
Goal: Easy-to-obtain employment (1 week) for quick cash

5. **5_MX_Bilingual_Tech_Support**
   - Bilingual tech support in Mexico
   - Sites: Indeed, LinkedIn
   - 30 results, 48hrs old

6. **6_MX_Junior_Project_Coord**
   - Junior project coordination in Mexico
   - Sites: LinkedIn, Indeed
   - 15 results, 168hrs old

#### FRENTE 3: INFILTRACIÓN ESTRATÉGICA (CDMX - POLANCO/LOMAS)
Goal: Physical presence with high-net-worth individuals for business development

7. **7_Polanco_Ops_Manager**
   - Office/ops roles in Polanco/Lomas area
   - On-site only (distance: 5km)
   - 20 results, 168hrs old

8. **8_Polanco_IT_TrojanHorse**
   - Corporate IT support in Polanco (entry vehicle)
   - On-site, 5km radius
   - 15 results, 168hrs old

9. **9_Legal_Finance_Admin**
   - Admin/finance in law firms, consultancy
   - Lomas de Chapultepec focus, on-site
   - 15 results, 168hrs old

10. **10_Real_Estate_Assistant**
    - Real estate coordination with CRM
    - Polanco area, on-site
    - 15 results, 168hrs old

#### FRENTE 4: TU ZONA DE GENIO (SKILLS & NICHO)
Goal: Jobs teaching skills for future agency

11. **11_NoCode_Automation_Specialist**
    - Zapier, Make, Automation roles
    - Sites: LinkedIn, Indeed
    - 20 results, 168hrs old

12. **12_Python_Data_Junior**
    - Python/data analyst entry-level
    - Mexico, remote
    - 15 results, 72hrs old

13. **13_Ecommerce_Logistics_Ops**
    - E-commerce (Shopify, MercadoLibre)
    - CDMX on-site, 15km radius
    - 15 results, 168hrs old

14. **14_Hospitality_Tech_Admin**
    - IT for hotels/tourism in CDMX
    - On-site, 20km radius
    - 10 results, 336hrs old (older acceptable due to niche)

15. **15_Web3_AI_Interest**
    - Web3, Blockchain, AI Trainer, Prompt Engineer
    - Remote (USA)
    - 15 results, 168hrs old

---

## 4. JOB RANKING ALGORITHM

### 4.1 Purpose
Strategically rank opportunities by alignment with user's multi-market approach:
1. Quick USD cashflow (Frente 1)
2. Fallback employment in MX (Frente 2)
3. Network-building in Polanco/Lomas (Frente 3)
4. Skill-building for future agency (Frente 4)

### 4.2 Scoring System
**Final Score:** Sum of weighted components, clamped to [0, 100]

#### Component Weights
| Component | Weight | Description |
|-----------|--------|-------------|
| usd_salary | 25 | Salary ≥ annual or MXN ≥ 600k |
| remoto | 15 | Remote/hybrid detected |
| zona_polanco | 15 | Polanco/Lomas/Miguel Hidalgo geo-match |
| pain_points | 15 | Automatable processes mentioned |
| tech_skills | 10 | Python, SQL, Zapier, Make, Notion, Power BI |
| seniority_fit | 10 | Junior match (+), Senior without junior (-10) |
| red_flags | -25 | Shifts, pressure, weekends, commission-only |
| freshness | 8 | Posted ≤72hrs (+8), ≤14 days (+4) |
| currency_match | 5 | USD currency detected |

#### Salary Parsing Logic
- Extract `min_amount`, `max_amount`, `currency`, `interval` from job
- Normalize to annual salary: hourly×2080, daily×260, weekly×52, monthly×12
- Average min+max for final salary value
- Score if: USD + any salary, OR MXN ≥ 600,000

#### Keyword Detection
**Polanco Zone:** `polanco`, `lomas de chapultepec`, `miguel hidalgo`, `plaza carso`, `miyana`, `virreyes`  
**Pain Points:** `excel manual`, `captura de datos`, `reportes manuales`, `whatsapp`, `agenda`, `inventarios`, `conciliac`  
**Tech Skills:** `python`, `sql`, `zapier`, `make`, `n8n`, `airtable`, `notion`, `power bi`, `automation`  
**Remote:** `remote`, `remoto`, `home office`, `híbrido`, `hybrid`  
**Senior:** `senior`, `sr`, `manager`, `lead`  
**Junior:** `junior`, `jr`, `entry level`, `trainee`  
**Red Flags:** `rolar turnos`, `turnos`, `bajo presión`, `fines de semana`, `disponibilidad total`, `commission only`

### 4.3 Strategy Labels
| Score | Label | Rationale |
|-------|-------|-----------|
| ≥70 | 🔥 PRIORIDAD MÁXIMA | Top cashflow/fit. Apply immediately + personalized outreach |
| 55-69 | ⭐ ALTA PRIORIDAD | Well-aligned. Invest time in tailored CV/cover letter |
| 35-54 | ✅ CONSIDERAR | Good signals but compare against better options |
| 1-34 | ⚪ NEUTRAL | Doesn't stand out. Use only for volume |
| 0 | ❌ EVITAR | Low pay, red flags, or misaligned |

### 4.4 Implementation Details
- **Date Parsing:** Handles datetime objects, timestamps, ISO strings, NaN, None
- **Sorting:** Primary by ranking_score DESC, secondary by date_posted DESC
- **Output Fields Added to Job:**
  - `ranking_score` (0-100)
  - `score_components` (dict with all weights)
  - `strategy_label` (emoji + text)
  - `strategy_rationale` (action guidance)
  - `detected_categories` (list of matched keywords with emojis)

---

## 5. FRONTEND ARCHITECTURE

### 5.1 Main Portal (index.html + app.js)
**Purpose:** Browse and filter live job results

#### Static Structure
- **Hero Header:** Title, description, action buttons
- **Dashboard:** 4 stat cards (total jobs, profiles, last update, visible count)
- **Filters Section:**
  - Text search (title, company, location, description)
  - Profile dropdown (auto-populated)
  - Job type dropdown (hardcoded: fulltime, parttime, contract, internship)
  - Site dropdown (auto-populated from data)
  - Clear filters button
- **Cards Grid:** Job listings rendered as article cards
- **Empty State:** Message when no results match

#### Key JavaScript Functions
- **`formatDate(iso)`**: Returns locale string "2-digit, short month, 2-digit hour:minute" (es-MX)
- **`formatDateShort(iso)`**: Relative time ("Hace 2h", "Hace 3d", etc.)
- **`updateDashboard(jobs, visibleCount)`**: Updates stat cards
- **`populateFilters()`**: Reads unique profiles and sites from cache, builds dropdowns
- **`renderJobs(list)`**: Maps jobs to HTML cards with salary formatting, badges
- **`applyFilters()`**: Client-side filtering by search term + dropdowns (AND logic)
- **`fetchJobs(endpoint, method)`**: GET/POST to API, updates cache, renders
- **`fetchProfiles()`**: Loads profiles list
- **`setBusy(isBusy)`**: Disables button, shows "🔄 Buscando..."

#### Card Rendering
Each card displays:
- Title (bold)
- Company name (subtitle)
- Profile tag + job type badge
- Location badge (📍)
- Salary formatted: `CURRENCY min-max / interval` or "Sin sueldo"
- Date posted (relative time, 🕒)
- Footer with site and clickable "Ver Oferta →" link to `job_url`

#### Event Listeners
- **searchInput**: Real-time filtering on `input`
- **profileFilter, jobTypeFilter, siteFilter**: Filtering on `change`
- **clearFilters**: Reset all inputs and re-apply filters
- **runBtn**: POST to `/api/run`, setBusy during request

#### Load Flow
1. On page load: `fetchProfiles()` → `fetchJobs("/api/jobs", "GET")`
2. On "Buscar ahora" click: `fetchJobs("/api/run", "POST")` (runs scraper)
3. Filtering happens client-side (no API calls)

### 5.2 Ranking Portal (ranking.html)
**Purpose:** Strategic view of ranked opportunities  
**Status:** File exists (`ranking.html`, `ranking.js`, `ranking.css`) but details not fully specified in this analysis. Assume similar structure to main portal but displaying `ranking_score`, `strategy_label`, and `detected_categories` prominently.

### 5.3 Styling
- **Font:** Space Grotesk (Google Fonts, weights 400/500/600)
- **Layout:** Grid/flexbox (see `style.css`, `ranking.css`)
- **Responsive:** Viewport meta tag present
- **Localization:** Español (es-MX) for date formatting, button labels, filter labels

---

## 6. JOBSPY INTEGRATION

### 6.1 Scrape Function Call
```python
df = scrape_jobs(
    site_name=["indeed", "linkedin", ...],
    search_term='"exact phrase" OR keyword',
    location="City, Country",
    country_indeed="USA" | "Mexico",
    is_remote=bool,
    results_wanted=int,
    hours_old=int,
    distance=int or None,
)
```

### 6.2 Expected DataFrame Columns
(From Jobspy 1.1.82)
- `title`, `company`, `location`, `job_url`, `job_type`
- `salary_min`, `salary_max`, `currency`, `interval`
- `is_remote`, `site`, `date_posted`
- `description` (job body text)
- Additional fields depend on source (may vary by site)

### 6.3 Error Handling
- Try/except per profile with logging (continues on error)
- Empty dataframes skipped (warning logged)
- Logs include column names and first record for debugging

### 6.4 Output Format
- DataFrame → CSV via pandas `to_csv()`
  - Quoting: `csv.QUOTE_NONNUMERIC` (strings quoted, numbers not)
  - Escape char: backslash (`\\`)
  - Index: False

---

## 7. LOGGING & DEBUGGING

### 7.1 Logger Configuration
```python
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.DEBUG)
```

### 7.2 Log Messages (Startup)
```
============================================================
INICIANDO SCRAPING AUTOMÁTICO AL STARTUP
============================================================
[1/15] Iniciando: 1_USA_Tech_Support_USD
    Sitio: indeed, zip_recruiter, glassdoor
    Término: "Technical Support" OR "IT Support" OR "Help Desk" -Senior -Manager
    Ubicación: United States
------------------------------------------------------------
✓ 1_USA_Tech_Support_USD: 24 trabajos encontrados
   Columnas disponibles: [title, company, ...]
   Primer registro: {...}
💾 CSV guardado: 1_USA_Tech_Support_USD_20250112T153045Z.csv
...
💾 CSV consolidado guardado: all_jobs_20250112T153045Z.csv
📊 Total de trabajos agregados: 350
============================================================
✓ SCRAPING COMPLETADO: 350 trabajos encontrados
============================================================
Servidor listo en http://0.0.0.0:8000
============================================================
```

### 7.3 Error Logging
- Profile errors: `✗ Error en {profile_name}: {exception}`
- Debug info: Column names, first record, empty results

---

## 8. DEPLOYMENT & RUNTIME

### 8.1 Docker Build & Run
```bash
docker compose up --build
```

### 8.2 Without Docker
```bash
python -m venv .venv
. .venv/Scripts/activate  # Windows
source .venv/bin/activate # Unix
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 8.3 Dependencies
- **fastapi** 0.115.5: Web framework
- **uvicorn** 0.30.1: ASGI server
- **python-jobspy** 1.1.82: Web scraping library
- **pandas** 2.2.3: DataFrame manipulation (CSV I/O)

### 8.4 Minimum Requirements
- Python ≥ 3.10 (Jobspy requirement), deployed with 3.11-slim
- 50MB+ disk for output CSVs (depends on volume)
- Network access to job boards: indeed.com, linkedin.com, glassdoor.com, ziprecruiter.com

---

## 9. DATA FLOW DIAGRAM

```
[User visits localhost:8000] 
         ↓
   [GET /] → index.html
         ↓
   [app.js loads] → fetchProfiles() + fetchJobs("/api/jobs", "GET")
         ↓
   [state cache loaded in memory]
         ↓
   [Filters applied client-side]
         ↓
   [User clicks "🔍 Buscar ahora"]
         ↓
   [POST /api/run] → _run_scrapes() on threadpool
         ↓
   [For each profile 1-15:] 
         ├─ scrape_jobs(params)
         ├─ DataFrame → CSV
         ├─ Append to aggregated list
         ├─ Log progress
         └─ Continue on error
         ↓
   [Consolidate all_jobs_*.csv]
         ↓
   [Update state["last_run"] + state["jobs"]]
         ↓
   [Return JSON to frontend]
         ↓
   [Frontend re-renders cards]
```

---

## 10. CONFIGURATION & CUSTOMIZATION

### 10.1 Modifying Search Profiles
Edit `app/main.py` in `SEARCH_PROFILES` list:
- Add/remove dictionary entries
- Adjust `search_term` with boolean operators (AND, OR, NOT)
- Change `location`, `hours_old`, `results_wanted`, `distance`
- Add/remove sites from `site_name`

### 10.2 Adjusting Ranking Weights
Edit `rank_opportunities()` function:
- `weights` dict: Increase/decrease component importance
- `keywords` dict: Add/remove detection patterns
- `strategy_label` logic: Change score thresholds

### 10.3 Styling Customization
- `app/static/style.css`: Main portal styles
- `app/static/ranking.css`: Ranking portal styles
- `app/static/index.html`: Hero section, dashboard, filter layout
- `app/static/ranking.html`: Ranking page structure

### 10.4 API Response Format
All JSON endpoints return consistent structure:
```json
{
  "last_run": "ISO 8601 timestamp",
  "count": integer,
  "jobs": [...]
}
```

---

## 11. KNOWN LIMITATIONS & NOTES

1. **In-Memory Cache:** State lost on server restart. Persists in CSV files.
2. **Jobspy Rate Limiting:** May throttle requests if running too many profiles. Add delays if needed.
3. **Job Board Changes:** HTML structure changes on job sites may break scraping. Jobspy library updates required.
4. **Startup Blocking:** Initial scrape on startup blocks request acceptance (by design).
5. **CSV Naming:** Non-alphanumeric characters in profile names converted to underscores.
6. **Timezone:** All timestamps in UTC (ISO 8601 with +00:00 suffix).
7. **No Authentication:** Portal is public; protect with reverse proxy/firewall in production.
8. **Single Server Instance:** No load balancing or horizontal scaling considered.

---

## 12. STRATEGIC CONTEXT

This scraper is designed for a **multi-market job hunting strategy**:

| Frente | Goal | Timeframe | Target |
|--------|------|-----------|--------|
| 1 | Quick USD cashflow ("Escape to NY") | Immediate | Remote USA tech support/ops |
| 2 | Fallback employment ("Red de Seguridad") | 1 week | Bilingual roles in Mexico |
| 3 | Network with high-net-worth individuals ("Infiltración") | 6-12 months | Polanco/Lomas on-site roles |
| 4 | Skill-building for future automation agency ("Zona de Genio") | Ongoing | Python, NoCode, e-commerce, Web3 |

The ranking algorithm reflects this by heavily weighting USD salary, remote work, Polanco location, and technical skill alignment.

---

## 13. PRODUCTION READINESS CHECKLIST

- [ ] Environment variables for API keys (if job boards require auth)
- [ ] CORS configuration if frontend served from different origin
- [ ] Rate limiting middleware to prevent abuse
- [ ] Database instead of in-memory state (for persistence/scalability)
- [ ] Authentication/authorization for `/api/run` endpoint
- [ ] Celery/RQ for async scraping (don't block POST requests)
- [ ] Monitoring/alerting for scrape failures
- [ ] Data retention policy for output CSVs (auto-delete old files)
- [ ] SSL/TLS in production
- [ ] Reverse proxy (nginx) for load balancing and static caching
- [ ] Health check endpoint (`GET /health`)

---

## 14. VERSION & METADATA

- **Created:** 2025-01-12
- **Last Modified:** 2025-01-12
- **Project Status:** MVP (Minimum Viable Product)
- **Maintainer Context:** Single developer, strategic job search use case
- **License:** Not specified (add if applicable)

---

**END OF DIRECTIVES.MD**
