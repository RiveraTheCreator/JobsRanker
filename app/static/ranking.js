const rankedListEl = document.getElementById("rankedList");
const emptyEl = document.getElementById("empty");
const strategyFilter = document.getElementById("strategyFilter");
const minScoreInput = document.getElementById("minScore");
const categoryFilter = document.getElementById("categoryFilter");
const clearRankingFiltersBtn = document.getElementById("clearRankingFilters");
const refreshRankingBtn = document.getElementById("refreshRanking");

const componentLabels = {
  usd_salary: "💰 USD / MXN alto",
  currency_match: "💵 Moneda alineada",
  remoto: "🏠 Remoto / Híbrido",
  zona_polanco: "📍 Polanco/Lomas",
  pain_points: "🎯 Pain points",
  tech_skills: "💻 Tech / Data",
  seniority_fit: "🧭 Seniority fit",
  red_flags: "⚠️ Red flags",
  freshness: "🕒 Frescura",
};

// Dashboard counters
const priorityCountEl = document.getElementById("priorityCount");
const highCountEl = document.getElementById("highCount");
const mediumCountEl = document.getElementById("mediumCount");
const lowCountEl = document.getElementById("lowCount");

let rankedJobsCache = [];

const formatDate = (iso) => {
  if (!iso) return "—";
  const date = new Date(iso);
  const now = new Date();
  const diffMs = now - date;
  const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
  const diffDays = Math.floor(diffHours / 24);
  
  if (diffHours < 1) return "Hace menos de 1 hora";
  if (diffHours < 24) return `Hace ${diffHours}h`;
  if (diffDays < 7) return `Hace ${diffDays}d`;
  return date.toLocaleDateString("es-MX");
};

const getPriorityClass = (label) => {
  if (label.includes("MÁXIMA")) return "priority-max";
  if (label.includes("ALTA")) return "priority-high";
  if (label.includes("CONSIDERAR")) return "priority-medium";
  return "priority-low";
};

const updateDashboard = (jobs) => {
  const counts = {
    priority: 0,
    high: 0,
    medium: 0,
    low: 0
  };
  
  jobs.forEach(job => {
    const label = job.strategy_label || "";
    if (label.includes("MÁXIMA")) counts.priority++;
    else if (label.includes("ALTA")) counts.high++;
    else if (label.includes("CONSIDERAR")) counts.medium++;
    else counts.low++;
  });
  
  priorityCountEl.textContent = counts.priority;
  highCountEl.textContent = counts.high;
  mediumCountEl.textContent = counts.medium;
  lowCountEl.textContent = counts.low;
};

const renderRankedJobs = (jobs) => {
  if (!jobs || jobs.length === 0) {
    emptyEl.classList.remove("hidden");
    rankedListEl.innerHTML = "";
    return;
  }
  
  emptyEl.classList.add("hidden");
  
  rankedListEl.innerHTML = jobs.map((job, index) => {
    const priorityClass = getPriorityClass(job.strategy_label || "");
    const location = job.location || "Ubicación no listada";
    const company = job.company || "Empresa no especificada";
    const title = job.title || "Sin título";
    const score = job.ranking_score || 0;
    const strategyLabel = job.strategy_label || "⚪ NEUTRAL";
    const strategyRationale = job.strategy_rationale || "Sin análisis disponible";
    const categories = job.detected_categories || [];
    const jobType = job.job_type || "";
    const site = job.site || "";
    const datePosted = job.date_posted ? formatDate(job.date_posted) : "";
    const jobUrl = job.job_url || "#";
    
    const minAmount = job.min_amount || "";
    const maxAmount = job.max_amount || "";
    const currency = job.currency || "";
    const interval = job.interval || "";
    const components = job.score_components || {};
    
    let salary = "No especificado";
    if (minAmount || maxAmount) {
      const parts = [];
      if (currency) parts.push(currency);
      if (minAmount) parts.push(minAmount);
      if (minAmount && maxAmount) parts.push("-");
      if (maxAmount && !minAmount) parts.push(maxAmount);
      else if (maxAmount) parts.push(maxAmount);
      if (interval) parts.push(`/ ${interval}`);
      salary = parts.join(" ");
    }

    const breakdown = Object.entries(componentLabels)
      .map(([key, label]) => {
        const value = components[key] ?? 0;
        const tone = value < 0 ? "negative" : value > 0 ? "positive" : "neutral";
        return `<div class="component-row ${tone}"><span>${label}</span><span>${value}</span></div>`;
      })
      .join("");
    
    return `
      <article class="ranked-item ${priorityClass}">
        <div class="ranked-header">
          <div class="ranked-title-group">
            <h3>${index + 1}. ${title}</h3>
            <p class="company">${company}</p>
          </div>
          <div class="ranked-score-badge">
            ${score}
            <span class="score-label">PUNTOS</span>
          </div>
        </div>
        
        <div class="strategy-section">
          <span class="strategy-label">${strategyLabel}</span>
          <p class="strategy-rationale">${strategyRationale}</p>
        </div>
        
        ${categories.length > 0 ? `
          <div class="categories-detected">
            ${categories.map(cat => {
              const isNegative = cat.includes("Red Flags");
              return `<span class="category-badge ${isNegative ? 'negative' : ''}">${cat}</span>`;
            }).join("")}
          </div>
        ` : ""}
        
        <div class="job-details">
          <div class="detail-item">
            <span>📍</span>
            <span>${location}</span>
          </div>
          <div class="detail-item">
            <span>💰</span>
            <span>${salary}</span>
          </div>
          ${jobType ? `
            <div class="detail-item">
              <span>💼</span>
              <span>${jobType}</span>
            </div>
          ` : ""}
          ${datePosted ? `
            <div class="detail-item">
              <span>🕒</span>
              <span>${datePosted}</span>
            </div>
          ` : ""}
        </div>
        <details class="score-breakdown">
          <summary>Ver ponderación</summary>
          <div class="components-grid">${breakdown}</div>
        </details>
        
        <div class="ranked-footer">
          <div class="meta-tags">
            ${site ? `<span class="meta-tag">${site}</span>` : ""}
            ${job.search_name ? `<span class="meta-tag">${job.search_name}</span>` : ""}
          </div>
          <a href="${jobUrl}" target="_blank" rel="noreferrer" class="action-link">
            Ver Oferta Completa →
          </a>
        </div>
      </article>
    `;
  }).join("");
};

const applyFilters = () => {
  const selectedStrategy = strategyFilter.value;
  const minScore = minScoreInput.value ? parseFloat(minScoreInput.value) : null;
  const selectedCategory = categoryFilter.value;
  
  const filtered = rankedJobsCache.filter(job => {
    // Filtro por estrategia
    if (selectedStrategy && job.strategy_label !== selectedStrategy) {
      return false;
    }
    
    // Filtro por score mínimo
    if (minScore !== null && (job.ranking_score || 0) < minScore) {
      return false;
    }
    
    // Filtro por categoría
    if (selectedCategory) {
      const categories = (job.detected_categories || []).join(" ");
      if (!categories.includes(selectedCategory)) {
        return false;
      }
    }
    
    return true;
  });
  
  renderRankedJobs(filtered);
};

const clearFilters = () => {
  strategyFilter.value = "";
  minScoreInput.value = "";
  categoryFilter.value = "";
  applyFilters();
};

const fetchRankedJobs = async () => {
  refreshRankingBtn.disabled = true;
  refreshRankingBtn.textContent = "🔄 Cargando...";
  
  try {
    const response = await fetch("/api/jobs/ranked");
    const data = await response.json();
    
    rankedJobsCache = data.jobs || [];
    updateDashboard(rankedJobsCache);
    renderRankedJobs(rankedJobsCache);
  } catch (error) {
    console.error("Error fetching ranked jobs:", error);
    emptyEl.classList.remove("hidden");
    rankedListEl.innerHTML = "";
  } finally {
    refreshRankingBtn.disabled = false;
    refreshRankingBtn.textContent = "🔄 Actualizar Ranking";
  }
};

// Event listeners
strategyFilter.addEventListener("change", applyFilters);
minScoreInput.addEventListener("input", applyFilters);
categoryFilter.addEventListener("change", applyFilters);
clearRankingFiltersBtn.addEventListener("click", clearFilters);
refreshRankingBtn.addEventListener("click", fetchRankedJobs);

// Inicializar
fetchRankedJobs();
