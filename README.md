# Jobspy Scraper Local

Portal local con FastAPI, Jobspy y frontend estático. Permite lanzar búsquedas preconfiguradas, ver los resultados en tarjetas y guardar los CSV en `output/`.

## Requisitos
- Docker y Docker Compose
- Python 3.11+ solo si deseas ejecutar sin contenedor

## Cómo correr con Docker
```bash
docker compose up --build
```
Luego abre http://localhost:8000 para ver el portal. Los CSV se guardan en `output/` y se montan como volumen.

## Perfiles de búsqueda
Se definen en `app/main.py` en la lista `SEARCH_PROFILES`. Puedes añadir o ajustar parámetros soportados por Jobspy (sitios, término, ubicación, horas_old, etc.).

## Endpoints
- `GET /` portal web
- `GET /api/jobs` devuelve caché en memoria
- `POST /api/run` ejecuta scraping de todos los perfiles y refresca caché + CSV
- `GET /api/profiles` muestra la configuración cargada

## Ejecutar sin Docker
```bash
python -m venv .venv
. .venv/Scripts/activate  # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Notas
- Jobspy requiere Python >= 3.10. El contenedor usa Python 3.11 slim.
- Los CSV se nombran con el perfil y un timestamp UTC.
- El frontend permite filtrar en vivo por título, empresa o ubicación.
