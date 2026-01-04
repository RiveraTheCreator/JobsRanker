import csv
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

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
        "location": "Remote",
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
    """
    Asigna un ranking_score, strategy_label y strategy_rationale a cada trabajo
    basándose en palabras clave estratégicas.
    """
    # Pesos estratégicos
    weights = {
        "USD_SALARY": 30,
        "POLANCO_ZONE": 20,
        "PAIN_POINTS": 25,
        "LOW_STRESS": 15,
        "TECH_SKILLS": 10,
        "REMOTE": 15,
        "TOXIC_FLAGS": -30
    }
    
    # Palabras clave por categoría
    keywords = {
        "usd_salary": [r'usd', r'dollares', r'dólares', r'\$2[0-9]k', r'\$3[0-9]k', r'remuneración en moneda extranjera'],
        "polanco_zone": [r'polanco', r'lomas de chapultepec', r'miguel hidalgo', r'plaza carso', r'miyana', r'virreyes'],
        "pain_points": [r'excel manual', r'captura de datos', r'bases de datos en excel', r'reportes manuales', 
                        r'whatsapp business', r'gestión de agenda', r'inventarios físicos', r'conciliaciones'],
        "low_stress": [r'recepcionista', r'asistente', r'atención a clientes', r'soporte técnico nivel 1', 
                       r'entry level', r'sin experiencia'],
        "tech_skills": [r'python', r'automation', r'scripting', r'sql', r'data analysis', r'power bi', r'crm'],
        "remote": [r'remoto', r'remote', r'home office', r'teletrabajo'],
        "toxic_flags": [r'rolar turnos', r'trabajo bajo presión', r'disponibilidad total', r'fines de semana', 
                        r'presencial obligatorio']
    }
    
    ranked_jobs = []
    
    for job in jobs:
        score = 0
        detected_categories = []
        
        # Preparar texto para búsqueda
        text_to_search = f"{job.get('title', '')} {job.get('description', '')} {job.get('location', '')}".lower()
        
        # USD Salary
        if any(re.search(kw, text_to_search, re.IGNORECASE) for kw in keywords["usd_salary"]):
            score += weights["USD_SALARY"]
            detected_categories.append("💰 Salario en USD")
        
        # Polanco Zone
        if any(re.search(kw, text_to_search, re.IGNORECASE) for kw in keywords["polanco_zone"]):
            score += weights["POLANCO_ZONE"]
            detected_categories.append("📍 Zona Premium Polanco")
        
        # Pain Points (Oportunidad de venta)
        if any(re.search(kw, text_to_search, re.IGNORECASE) for kw in keywords["pain_points"]):
            score += weights["PAIN_POINTS"]
            detected_categories.append("🎯 Oportunidad de Automatización")
        
        # Low Stress
        if any(re.search(kw, text_to_search, re.IGNORECASE) for kw in keywords["low_stress"]):
            score += weights["LOW_STRESS"]
            detected_categories.append("😌 Bajo Estrés")
        
        # Tech Skills
        if any(re.search(kw, text_to_search, re.IGNORECASE) for kw in keywords["tech_skills"]):
            score += weights["TECH_SKILLS"]
            detected_categories.append("💻 Habilidades Técnicas")
        
        # Remote
        if any(re.search(kw, text_to_search, re.IGNORECASE) for kw in keywords["remote"]):
            score += weights["REMOTE"]
            detected_categories.append("🏠 Remoto")
        
        # Toxic Flags (penalización)
        if any(re.search(kw, text_to_search, re.IGNORECASE) for kw in keywords["toxic_flags"]):
            score += weights["TOXIC_FLAGS"]
            detected_categories.append("⚠️ Red Flags Detectadas")
        
        # Determinar estrategia
        if score >= 60:
            strategy_label = "🔥 PRIORIDAD MÁXIMA"
            strategy_rationale = "Alto potencial de cash flow y networking. APLICAR YA."
        elif score >= 40:
            strategy_label = "⭐ ALTA PRIORIDAD"
            strategy_rationale = "Buena oportunidad estratégica. Revisar a detalle."
        elif score >= 20:
            strategy_label = "✅ CONSIDERAR"
            strategy_rationale = "Cumple algunos criterios. Evaluar pros/contras."
        elif score > 0:
            strategy_label = "⚪ NEUTRAL"
            strategy_rationale = "Backup. Aplicar si no hay mejores opciones."
        else:
            strategy_label = "❌ EVITAR"
            strategy_rationale = "Posibles red flags o no alineado con estrategia."
        
        # Crear copia del trabajo con datos de ranking
        ranked_job = job.copy()
        ranked_job["ranking_score"] = score
        ranked_job["strategy_label"] = strategy_label
        ranked_job["strategy_rationale"] = strategy_rationale
        ranked_job["detected_categories"] = detected_categories
        
        ranked_jobs.append(ranked_job)
    
    # Ordenar por score descendente
    ranked_jobs.sort(key=lambda x: x["ranking_score"], reverse=True)
    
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
