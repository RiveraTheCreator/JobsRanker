const cardsEl = document.getElementById("cards");
const searchInput = document.getElementById("searchInput");
const profileFilter = document.getElementById("profileFilter");
const jobTypeFilter = document.getElementById("jobTypeFilter");
const siteFilter = document.getElementById("siteFilter");
const clearFiltersBtn = document.getElementById("clearFilters");
const emptyEl = document.getElementById("empty");

// Dashboard elements
const totalJobsEl = document.getElementById("totalJobs");
const profileCountEl = document.getElementById("profileCount");
const lastUpdateEl = document.getElementById("lastUpdate");
const visibleJobsEl = document.getElementById("visibleJobs");

let jobsCache = [];
let profilesCache = [];

const formatDate = (iso) => {
  if (!iso) return "—";
  const date = new Date(iso);
  return date.toLocaleString("es-MX", { 
    day: "2-digit", 
    month: "short", 
    hour: "2-digit", 
    minute: "2-digit" 
  });
};

const formatDateShort = (iso) => {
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

const updateDashboard = (jobs, visibleCount) => {
  totalJobsEl.textContent = jobs.length;
  profileCountEl.textContent = profilesCache.length;
  visibleJobsEl.textContent = visibleCount;
};

const populateFilters = () => {
  // Poblar filtro de perfiles
  const uniqueProfiles = [...new Set(jobsCache.map(j => j.search_name))];
  profileFilter.innerHTML = '<option value="">Todos los perfiles</option>' +
    uniqueProfiles.map(p => `<option value="${p}">${p}</option>`).join("");
  
  // Poblar filtro de sitios
  const uniqueSites = [...new Set(jobsCache.map(j => j.site).filter(Boolean))];
  siteFilter.innerHTML = '<option value="">Todos los sitios</option>' +
    uniqueSites.map(s => `<option value="${s}">${s}</option>`).join("");
};

const renderJobs = (list) => {
  cardsEl.innerHTML = list
    .map((job) => {
      const location = job.location || "Ubicación no listada";
      
      const minAmount = job.min_amount || "";
      const maxAmount = job.max_amount || "";
      const interval = job.interval || "";
      const currency = job.currency || "";
      
      let salary = "Sin sueldo";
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
      
      const jobType = job.job_type || "";
      const jobTypeLabel = {
        "fulltime": "Tiempo Completo",
        "parttime": "Medio Tiempo",
        "contract": "Contrato",
        "internship": "Prácticas"
      }[jobType] || jobType;
      
      const datePosted = job.date_posted ? formatDateShort(job.date_posted) : "";
      
      return `
        <article class="card">
          <h3>${job.title || "Sin título"}</h3>
          <p class="subtitle">${job.company || "Empresa no especificada"}</p>
          
          <div class="meta-row">
            <div class="tag">${job.search_name || "N/A"}</div>
            ${jobType ? `<div class="job-type">${jobTypeLabel}</div>` : ""}
          </div>
          
          <div class="badge">📍 ${location}</div>
          <p class="subtitle">💰 ${salary}</p>
          ${datePosted ? `<p class="date-posted">🕒 ${datePosted}</p>` : ""}
          
          <footer>
            <span>${job.site || ""}</span>
            <a href="${job.job_url || "#"}" target="_blank" rel="noreferrer">Ver Oferta →</a>
          </footer>
        </article>
      `;
    })
    .join("");

  visibleJobsEl.textContent = list.length;
  emptyEl.classList.toggle("hidden", list.length > 0);
};

const applyFilters = () => {
  const searchTerm = searchInput.value.toLowerCase().trim();
  const selectedProfile = profileFilter.value;
  const selectedJobType = jobTypeFilter.value;
  const selectedSite = siteFilter.value;

  const filtered = jobsCache.filter((job) => {
    // Filtro de búsqueda por texto
    if (searchTerm) {
      const haystack = [job.title, job.company, job.location, job.description]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      if (!haystack.includes(searchTerm)) return false;
    }
    
    // Filtro por perfil
    if (selectedProfile && job.search_name !== selectedProfile) return false;
    
    // Filtro por tipo de trabajo
    if (selectedJobType && job.job_type !== selectedJobType) return false;
    
    // Filtro por sitio
    if (selectedSite && job.site !== selectedSite) return false;
    
    return true;
  });
  
  renderJobs(filtered);
};

const clearFilters = () => {
  searchInput.value = "";
  profileFilter.value = "";
  jobTypeFilter.value = "";
  siteFilter.value = "";
  applyFilters();
};

// Event listeners
searchInput.addEventListener("input", applyFilters);
profileFilter.addEventListener("change", applyFilters);
jobTypeFilter.addEventListener("change", applyFilters);
siteFilter.addEventListener("change", applyFilters);
clearFiltersBtn.addEventListener("click", clearFilters);

const setBusy = (isBusy) => {
  const runBtn = document.getElementById("runBtn");
  runBtn.disabled = isBusy;
  runBtn.textContent = isBusy ? "🔄 Buscando..." : "🔍 Buscar ahora";
};

const fetchJobs = async (endpoint = "/api/jobs", method = "GET") => {
  setBusy(method === "POST");
  try {
    const res = await fetch(endpoint, { method });
    const data = await res.json();
    jobsCache = data.jobs || [];
    populateFilters();
    renderJobs(jobsCache);
    updateDashboard(jobsCache, jobsCache.length);
    lastUpdateEl.textContent = formatDate(data.last_run);
  } catch (err) {
    console.error("Error fetching jobs:", err);
  } finally {
    setBusy(false);
  }
};

const fetchProfiles = async () => {
  try {
    const res = await fetch("/api/profiles");
    const data = await res.json();
    profilesCache = data.profiles || [];
    profileCountEl.textContent = profilesCache.length;
  } catch (err) {
    console.error("Error fetching profiles:", err);
  }
};

document.getElementById("runBtn").addEventListener("click", () => fetchJobs("/api/run", "POST"));
document.getElementById("reloadBtn").addEventListener("click", () => fetchJobs());

// Inicializar
fetchProfiles();
fetchJobs();
