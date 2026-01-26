import csv
import logging
import re
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from jobspy import scrape_jobs

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.DEBUG)

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "output"
STATIC_DIR = ROOT_DIR / "app" / "static"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SEARCH_PROFILES: List[Dict[str, Any]] = [
    # =========================================================================
    # FRENTE 1: CAPITALIZACIÓN RÁPIDA (USD & REMOTO)
    # Objetivo: Conseguir flujo de caja fuerte para "Escapar a NY".
    # =========================================================================
    {
        "name": "1_USA_Tech_Support_USD",
        "site_name": ["indeed", "zip_recruiter", "glassdoor"],
        "search_term": '"Technical Support" OR "IT Support" OR "Help Desk" -Senior -Manager',
        "location": "United States",
        "country_indeed": "USA",
        "is_remote": True,
        "results_wanted": 25,
        "hours_old": 48, # Ofertas muy frescas
        "distance": None
    },
    {
        "name": "2_USA_Data_Entry_Ops",
        "site_name": ["indeed", "linkedin"],
        "search_term": '"Data Entry" OR "Data Specialist" OR "Operations Assistant" (Remote) -Senior',
        "location": "United States",
        "country_indeed": "USA",
        "is_remote": True,
        "results_wanted": 25,
        "hours_old": 72,
        "distance": None
    },
    {
        "name": "3_Global_Customer_Success",
        "site_name": ["linkedin", "indeed"],
        "search_term": '"Customer Success" OR "Onboarding Specialist" OR "Client Success" (SaaS OR Software)',
        "location": "United States", # Muchas empresas contratan Latam pero publican en USA/Global
        "country_indeed": "USA",
        "is_remote": True,
        "results_wanted": 20,
        "hours_old": 72,
        "distance": None
    },
    {
        "name": "4_Executive_Assistant_HighTicket",
        "site_name": ["linkedin", "indeed"],
        "search_term": '"Executive Assistant" OR "Virtual Assistant" OR "Founder Associate" (Tech OR Startup)',
        "location": "United States",
        "country_indeed": "USA",
        "is_remote": True,
        "results_wanted": 20,
        "hours_old": 168,
        "distance": None
    },

    # =========================================================================
    # FRENTE 2: RED DE SEGURIDAD (MX BILINGÜE)
    # Objetivo: Empleo fácil de obtener (1 semana) si urge el dinero.
    # =========================================================================
    {
        "name": "5_MX_Bilingual_Tech_Support",
        "site_name": ["indeed", "linkedin"],
        "search_term": '"Soporte Técnico" OR "IT Support" OR "Service Desk" English Bilingüe',
        "location": "Mexico",
        "country_indeed": "Mexico",
        "is_remote": True,
        "results_wanted": 30, # Mucho volumen aquí
        "hours_old": 48,
        "distance": None
    },
    {
        "name": "6_MX_Junior_Project_Coord",
        "site_name": ["linkedin", "indeed"],
        "search_term": '"Project Coordinator" OR "Asistente de Proyectos" OR "Junior PM" (Agile OR Scrum OR Jira)',
        "location": "Mexico",
        "country_indeed": "Mexico",
        "is_remote": True,
        "results_wanted": 15,
        "hours_old": 168,
        "distance": None
    },

    # =========================================================================
    # FRENTE 3: INFILTRACIÓN ESTRATÉGICA (CDMX - POLANCO/LOMAS)
    # Objetivo: Estar físicamente con los dueños del dinero para vender automatización.
    # =========================================================================
    {
        "name": "7_Polanco_Ops_Manager",
        "site_name": ["linkedin", "indeed"],
        "search_term": '"Office Manager" OR "Operations Coordinator" OR "Asistente de Dirección" (English OR Bilingüe)',
        "location": "Miguel Hidalgo, Ciudad de Mexico", # Zona Polanco/Lomas
        "country_indeed": "Mexico",
        "is_remote": False,
        "results_wanted": 20,
        "hours_old": 168,
        "distance": 5
    },
    {
        "name": "8_Polanco_IT_TrojanHorse",
        "site_name": ["indeed", "glassdoor"],
        "search_term": '"Soporte Técnico" OR "Sistemas" OR "Help Desk" (Corporativo OR VIP)',
        "location": "Miguel Hidalgo, Ciudad de Mexico",
        "country_indeed": "Mexico",
        "is_remote": False,
        "results_wanted": 15,
        "hours_old": 168,
        "distance": 5
    },
    {
        "name": "9_Legal_Finance_Admin",
        "site_name": ["linkedin", "indeed"],
        "search_term": '"Auxiliar Administrativo" OR "Asistente Legal" OR "Capturista" (Despacho OR Firma OR Consultoría)',
        "location": "Lomas de Chapultepec, Ciudad de Mexico", # Zona de dinero viejo
        "country_indeed": "Mexico",
        "is_remote": False,
        "results_wanted": 15,
        "hours_old": 168,
        "distance": 5
    },
    {
        "name": "10_Real_Estate_Assistant",
        "site_name": ["indeed", "linkedin"],
        "search_term": '"Asistente Inmobiliario" OR "Real Estate Assistant" OR "Coordinador de Ventas" (CRM OR Agenda)',
        "location": "Miguel Hidalgo, Ciudad de Mexico",
        "country_indeed": "Mexico",
        "is_remote": False,
        "results_wanted": 15,
        "hours_old": 168,
        "distance": 10
    },

    # =========================================================================
    # FRENTE 4: TU ZONA DE GENIO (SKILLS & NICHO)
    # Objetivo: Empleos que te pagan por aprender lo que usarás en tu agencia.
    # =========================================================================
    {
        "name": "11_NoCode_Automation_Specialist",
        "site_name": ["linkedin", "indeed"  ], #   es bueno para startups
        "search_term": '"Zapier" OR "Make" OR "Automation Specialist" OR "Operations Associate" OR "Notion"',
        "location": "United States",
        "country_indeed": "USA", # Buscar globalmente
        "is_remote": True,
        "results_wanted": 20,
        "hours_old": 168,
        "distance": None
    },
    {
        "name": "12_Python_Data_Junior",
        "site_name": ["linkedin", "indeed"],
        "search_term": '"Python Junior" OR "Data Analyst" OR "Business Intelligence" (Entry Level OR Trainee)',
        "location": "Mexico",
        "country_indeed": "Mexico",
        "is_remote": True,
        "results_wanted": 15,
        "hours_old": 72,
        "distance": None
    },
    {
        "name": "13_Ecommerce_Logistics_Ops",
        "site_name": ["indeed", "linkedin"],
        "search_term": '"E-commerce Assistant" OR "Coordinador E-commerce" OR "Logística" (Shopify OR MercadoLibre)',
        "location": "Ciudad de Mexico",
        "country_indeed": "Mexico",
        "is_remote": False, # Híbrido usualmente
        "results_wanted": 15,
        "hours_old": 168,
        "distance": 15
    },
    {
        "name": "14_Hospitality_Tech_Admin",
        "site_name": ["indeed", "glassdoor"],
        "search_term": '"Reservations Agent" OR "IT Hospitalidad" OR "Systems Coordinator" (Hotel OR Tourism)',
        "location": "Ciudad de Mexico",
        "country_indeed": "Mexico",
        "is_remote": False,
        "results_wanted": 10,
        "hours_old": 336, # Buscamos más antiguo porque es nicho
        "distance": 20
    },
    {
        "name": "15_Web3_AI_Interest",
        "site_name": ["linkedin", "indeed"  ],
        "search_term": '"Web3" OR "Blockchain" OR "AI Trainer" OR "Prompt Engineer" (Junior OR Entry)',
        "location": "Remote",
        "country_indeed": "USA",
        "is_remote": True,
        "results_wanted": 15,
        "hours_old": 168,
        "distance": None
    },
    # =========================================================================
    # FRENTE 3.5: INFILTRACIÓN ESTRATÉGICA (REFORMA / ROMA / CONDESA)
    # Objetivo: Startups, agencias y negocios creativos con dueños accesibles.
    # =========================================================================
    {
        "name": "16_Reforma_Roma_Condesa_Ops_Creative",
        "site_name": ["linkedin", "indeed"],
        "search_term": '"Operations Coordinator" OR "Office Manager" OR "Asistente de Dirección" OR "Operations Assistant" (Startup OR Agencia OR Marketing OR Creativo OR Digital)',
        "location": "Cuauhtémoc, Ciudad de Mexico", 
        "country_indeed": "Mexico",
        "is_remote": False,
        "results_wanted": 25,
        "hours_old": 168,
        "distance": 5
    },
    {
        "name": "17_Reforma_Roma_Condesa_IT_Growth",
        "site_name": ["indeed", "glassdoor"],
        "search_term": '"Soporte Técnico" OR "IT Support" OR "Sistemas" OR "Help Desk" (Startup OR Agencia OR Coworking)',
        "location": "Cuauhtémoc, Ciudad de Mexico",
        "country_indeed": "Mexico",
        "is_remote": False,
        "results_wanted": 20,
        "hours_old": 168,
        "distance": 5
    },
    {
        "name": "18_Reforma_Roma_Condesa_Admin_Sales",
        "site_name": ["linkedin", "indeed"],
        "search_term": '"Asistente Administrativo" OR "Sales Assistant" OR "Customer Operations" (CRM OR HubSpot OR Notion OR Airtable)',
        "location": "Cuauhtémoc, Ciudad de Mexico",
        "country_indeed": "Mexico",
        "is_remote": False,
        "results_wanted": 20,
        "hours_old": 168,
        "distance": 5
    }

]
state: Dict[str, Any] = {
    "last_run": None,
    "jobs": [],
}

app = FastAPI(title="Local Job Scraper", version="0.1.0")

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.on_event("startup")
async def startup_event():
    """Ejecuta scraping automáticamente al iniciar el servidor"""
    logger.info("=" * 60)
    logger.info("INICIANDO SCRAPING AUTOMÁTICO AL STARTUP")
    logger.info("=" * 60)
    try:
        jobs = _run_scrapes()
        logger.info("=" * 60)
        logger.info(f"✓ SCRAPING COMPLETADO: {len(jobs)} trabajos encontrados")
        logger.info("=" * 60)
        logger.info("Servidor listo en http://0.0.0.0:8000")
        logger.info("=" * 60)
    except Exception as e:
        logger.error("=" * 60)
        logger.error(f"✗ ERROR EN SCRAPING INICIAL: {e}", exc_info=True)
        logger.error("=" * 60)


def _safe_filename(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", name.strip())
    return slug or "jobs"


def rank_opportunities(jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Calcula ranking estratégico con desglose de componentes."""

    def _parse_date(raw: Any) -> Optional[datetime]:
        if not raw:
            return None
        if isinstance(raw, datetime):
            return raw
        if isinstance(raw, (int, float)):
            if isinstance(raw, float) and (math.isnan(raw) or math.isinf(raw)):
                return None
            return datetime.fromtimestamp(raw, tz=timezone.utc)
        try:
            text = str(raw).replace("Z", "+00:00")
            if text.lower() in {"nan", "none"}:
                return None
            return datetime.fromisoformat(text)
        except Exception:
            return None

    def _estimate_annual_salary(job: Dict[str, Any]) -> Tuple[float, str]:
        min_val = job.get("salary_min") or job.get("min_amount")
        max_val = job.get("salary_max") or job.get("max_amount")
        currency_raw = job.get("currency")
        interval_raw = job.get("interval")

        if isinstance(currency_raw, str):
            currency = currency_raw.lower()
        else:
            currency = ""

        if isinstance(interval_raw, str):
            interval = interval_raw.lower()
        else:
            interval = "yearly"

        raw = None
        if min_val and max_val:
            raw = (float(min_val) + float(max_val)) / 2
        elif max_val:
            raw = float(max_val)
        elif min_val:
            raw = float(min_val)

        if raw is None:
            return 0.0, currency

        multiplier = {
            "yearly": 1,
            "annual": 1,
            "monthly": 12,
            "month": 12,
            "weekly": 52,
            "week": 52,
            "daily": 260,
            "day": 260,
            "hourly": 2080,
            "hour": 2080,
        }.get(interval, 1)

        return raw * multiplier, currency

    weights = {
        "usd_salary": 25,
        "remoto": 15,
        "zona_polanco": 15,
        "pain_points": 15,
        "tech_skills": 10,
        "seniority_fit": 10,  # Puede ser negativo
        "red_flags": -25,
        "freshness": 8,
        "currency_match": 5,
    }

    keywords = {
        "polanco": [
            r"polanco",
            r"lomas de chapultepec",
            r"miguel hidalgo",
            r"plaza carso",
            r"miyana",
            r"virreyes",
        ],
        "pain_points": [
            r"excel manual",
            r"captura de datos",
            r"reportes manuales",
            r"whatsapp",
            r"agenda",
            r"inventarios",
            r"conciliac",
        ],
        "tech": [
            r"python",
            r"sql",
            r"zapier",
            r"make",
            r"n8n",
            r"airtable",
            r"notion",
            r"power bi",
            r"automation",
        ],
        "remote": [r"remote", r"remoto", r"home office", r"híbrido", r"hibrido", r"hybrid"],
        "senior": [r"senior", r"sr", r"manager", r"lead"],
        "junior": [r"junior", r"jr", r"entry level", r"trainee"],
        "red_flags": [
            r"rolar turnos",
            r"turnos",
            r"bajo presión",
            r"fines de semana",
            r"disponibilidad total",
            r"commission only",
            r"solo comisi",
        ],
    }

    ranked_jobs: List[Dict[str, Any]] = []

    for job in jobs:
        score_components = {k: 0 for k in weights}
        detected_categories: List[str] = []

        text = " ".join(
            [
                str(job.get("title", "")),
                str(job.get("description", "")),
                str(job.get("location", "")),
            ]
        ).lower()

        annual_salary, currency = _estimate_annual_salary(job)

        # Salario en USD o MXN alto
        if (currency == "usd" and annual_salary > 0) or (
            currency in {"mxn", "mx$", "mx", "mxp"} and annual_salary >= 600000
        ):
            score_components["usd_salary"] = weights["usd_salary"]
            detected_categories.append("💰 USD o MXN alto")

        # Moneda alineada (USD)
        if currency == "usd":
            score_components["currency_match"] = weights["currency_match"]

        # Remoto / híbrido
        if job.get("is_remote") or any(re.search(kw, text, re.IGNORECASE) for kw in keywords["remote"]):
            score_components["remoto"] = weights["remoto"]
            detected_categories.append("🏠 Remoto/Híbrido")

        # Zona Polanco / Lomas / CDMX objetivo
        if any(re.search(kw, text, re.IGNORECASE) for kw in keywords["polanco"]):
            score_components["zona_polanco"] = weights["zona_polanco"]
            detected_categories.append("📍 Polanco/Lomas")

        # Pain points automatizables
        if any(re.search(kw, text, re.IGNORECASE) for kw in keywords["pain_points"]):
            score_components["pain_points"] = weights["pain_points"]
            detected_categories.append("🎯 Automatizable")

        # Tech / no-code / data skills
        if any(re.search(kw, text, re.IGNORECASE) for kw in keywords["tech"]):
            score_components["tech_skills"] = weights["tech_skills"]
            detected_categories.append("💻 Tech/Data")

        # Seniority fit (+/-)
        senior_hit = any(re.search(kw, text, re.IGNORECASE) for kw in keywords["senior"])
        junior_hit = any(re.search(kw, text, re.IGNORECASE) for kw in keywords["junior"])
        if senior_hit and not junior_hit:
            score_components["seniority_fit"] = -weights["seniority_fit"]
        elif junior_hit:
            score_components["seniority_fit"] = weights["seniority_fit"]

        # Red flags
        if any(re.search(kw, text, re.IGNORECASE) for kw in keywords["red_flags"]):
            score_components["red_flags"] = weights["red_flags"]
            detected_categories.append("⚠️ Red flag")

        # Frescura
        posted_at = _parse_date(job.get("date_posted"))
        if posted_at:
            age_hours = (datetime.now(timezone.utc) - posted_at.astimezone(timezone.utc)).total_seconds() / 3600
            if age_hours <= 72:
                score_components["freshness"] = weights["freshness"]
            elif age_hours <= 24 * 14:
                score_components["freshness"] = weights["freshness"] // 2

        ranking_score = sum(score_components.values())
        ranking_score = max(0, min(100, int(round(ranking_score))))

        if ranking_score >= 70:
            strategy_label = "🔥 PRIORIDAD MÁXIMA"
            strategy_rationale = "Top cashflow/fit. Aplícala ya y prepara outreach personalizado."
        elif ranking_score >= 55:
            strategy_label = "⭐ ALTA PRIORIDAD"
            strategy_rationale = "Muy alineada; vale invertir tiempo en un CV/TL a medida."
        elif ranking_score >= 35:
            strategy_label = "✅ CONSIDERAR"
            strategy_rationale = "Buenas señales, pero compárala contra opciones superiores."
        elif ranking_score > 0:
            strategy_label = "⚪ NEUTRAL"
            strategy_rationale = "No destaca; usar solo si necesitas volumen." 
        else:
            strategy_label = "❌ EVITAR"
            strategy_rationale = "Baja paga, red flags o desalineada con la estrategia."

        ranked_job = job.copy()
        ranked_job["ranking_score"] = ranking_score
        ranked_job["score_components"] = score_components
        ranked_job["strategy_label"] = strategy_label
        ranked_job["strategy_rationale"] = strategy_rationale
        ranked_job["detected_categories"] = detected_categories
        ranked_job["_date_obj"] = posted_at

        ranked_jobs.append(ranked_job)

    ranked_jobs.sort(
        key=lambda x: (
            x.get("ranking_score") or 0,
            (x.get("_date_obj") or datetime.fromtimestamp(0, tz=timezone.utc)).timestamp(),
        ),
        reverse=True,
    )

    for job in ranked_jobs:
        job.pop("_date_obj", None)

    return ranked_jobs


def _run_scrapes() -> List[Dict[str, Any]]:
    aggregated: List[Dict[str, Any]] = []
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    for idx, profile in enumerate(SEARCH_PROFILES, 1):
        logger.info("-" * 60)
        logger.info(f"[{idx}/{len(SEARCH_PROFILES)}] Iniciando: {profile['name']}")
        logger.info(f"    Sitio: {', '.join(profile['site_name'])}")
        logger.info(f"    Término: {profile['search_term']}")
        logger.info(f"    Ubicación: {profile['location']}")
        logger.info("-" * 60)
        
        params = {k: v for k, v in profile.items() if k != "name"}
        try:
            df = scrape_jobs(**params)
            logger.info(f"✓ {profile['name']}: {len(df)} trabajos encontrados")
            logger.debug(f"   Columnas disponibles: {list(df.columns)}")
            if not df.empty:
                logger.debug(f"   Primer registro: {df.iloc[0].to_dict()}")
        except Exception as exc:
            logger.error(f"✗ Error en {profile['name']}: {exc}", exc_info=True)
            continue

        if df.empty:
            logger.warning(f"⚠ Sin resultados para {profile['name']}")
            continue

        df = df.copy()
        df["search_name"] = profile["name"]

        profile_filename = OUTPUT_DIR / f"{_safe_filename(profile['name'])}_{timestamp}.csv"
        df.to_csv(profile_filename, quoting=csv.QUOTE_NONNUMERIC, escapechar="\\", index=False)
        logger.info(f"💾 CSV guardado: {profile_filename.name}")

        aggregated.extend(df.to_dict(orient="records"))

    if not aggregated:
        logger.warning("⚠ No se agregaron trabajos de ningún perfil")
        state["last_run"] = datetime.now(timezone.utc).isoformat()
        state["jobs"] = []
        return []

    all_jobs_df = pd.DataFrame(aggregated)
    all_filename = OUTPUT_DIR / f"all_jobs_{timestamp}.csv"
    all_jobs_df.to_csv(all_filename, quoting=csv.QUOTE_NONNUMERIC, escapechar="\\", index=False)
    logger.info(f"💾 CSV consolidado guardado: {all_filename.name}")

    state["last_run"] = datetime.now(timezone.utc).isoformat()
    state["jobs"] = aggregated
    logger.info(f"📊 Total de trabajos agregados: {len(aggregated)}")
    return aggregated


@app.get("/", include_in_schema=False)
async def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/ranking", include_in_schema=False)
async def serve_ranking() -> FileResponse:
    return FileResponse(STATIC_DIR / "ranking.html")


@app.get("/api/profiles")
async def list_profiles() -> Dict[str, Any]:
    return {"profiles": SEARCH_PROFILES}


@app.get("/api/jobs")
async def get_jobs() -> Dict[str, Any]:
    return {"last_run": state["last_run"], "count": len(state["jobs"]), "jobs": state["jobs"]}


@app.get("/api/debug")
async def debug_jobs() -> Dict[str, Any]:
    """Endpoint de debug para ver la estructura de los datos"""
    sample = state["jobs"][:3] if state["jobs"] else []
    return {
        "count": len(state["jobs"]),
        "sample": sample,
        "columns": list(sample[0].keys()) if sample else []
    }


@app.get("/api/jobs/ranked")
async def get_ranked_jobs() -> Dict[str, Any]:
    """Devuelve trabajos ordenados por ranking estratégico"""
    if not state["jobs"]:
        return {"last_run": state["last_run"], "count": 0, "jobs": []}
    
    ranked = rank_opportunities(state["jobs"])
    return {
        "last_run": state["last_run"],
        "count": len(ranked),
        "jobs": ranked
    }


@app.post("/api/run")
async def run_jobs() -> Dict[str, Any]:
    jobs = await run_in_threadpool(_run_scrapes)
    return {"last_run": state["last_run"], "count": len(jobs), "jobs": jobs}
