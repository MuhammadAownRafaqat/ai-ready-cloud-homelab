# AI-Ready Cloud Homelab

`ai-ready-cloud-homelab` is a free, local-first demo platform that simulates a small cloud environment with observability, storage, and reliability tooling. It is designed as a portfolio project for roles related to cloud, DevOps, infrastructure, backend engineering, and AI platform operations.

## What It Does

- Runs a sample API service with health, metrics, and log output
- Stores application data in PostgreSQL
- Exposes S3-compatible object storage with MinIO
- Collects metrics with Prometheus
- Visualizes health and usage in Grafana
- Aggregates container logs with Loki and Promtail
- Includes backup and restore scripts for PostgreSQL

## Stack

- FastAPI
- PostgreSQL
- MinIO
- Prometheus
- Grafana
- Loki
- Promtail
- Docker Compose

## Architecture

```text
Client -> FastAPI -> PostgreSQL
              |
              +-> Prometheus metrics endpoint

Docker logs -> Promtail -> Loki -> Grafana
Prometheus ----------------------> Grafana
FastAPI -------------------------> MinIO
```

## Quick Start

1. Clone the repository and enter the project folder:

   ```powershell
   git clone <your-repo-url>
   cd ai-ready-cloud-homelab
   ```

2. Copy the sample environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Start the stack:

   ```powershell
   docker compose up --build -d
   ```

4. Open the services:

- API docs: [http://localhost:8000/docs](http://localhost:8000/docs)
- Grafana: [http://localhost:3000](http://localhost:3000)
- Prometheus: [http://localhost:9090](http://localhost:9090)
- MinIO Console: [http://localhost:9001](http://localhost:9001)

## Default Credentials

These come from `.env` and can be changed before startup.

- Grafana: `admin` / `admin`
- MinIO: `minioadmin` / `minioadmin`
- PostgreSQL:
  - user: `homelab`
  - password: `homelab`
  - database: `homelab`

## Useful Commands

Start:

```powershell
docker compose up --build -d
```

Stop:

```powershell
docker compose down
```

View logs:

```powershell
docker compose logs -f app
```

Run a database backup:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\backup.ps1
```

Restore the latest backup:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\restore.ps1
```

## Demo API Endpoints

- `GET /health`
- `GET /metrics`
- `GET /api/v1/status`
- `GET /api/v1/files`
- `POST /api/v1/files`

Use `/api/v1/files` with JSON like:

```json
{
  "name": "gpu-capacity-plan.txt",
  "content": "Initial AI platform sizing notes."
}
```

## Why This Project Is Strong For Hiring

- Shows platform thinking, not just app coding
- Demonstrates observability and operations maturity
- Uses free, widely adopted infrastructure tooling
- Gives you concrete dashboards, logs, and recovery workflows to discuss in interviews

## GitHub Notes

- No personal machine paths are required
- All runtime configuration is controlled through `.env`
- Persistent data stays in Docker volumes, not the repository
- Anyone with Docker Desktop and Git can clone and run the project locally

## Next Improvements

- Add Keycloak for SSO
- Add alerting rules with Alertmanager
- Add Terraform/OpenTofu to provision external infrastructure
- Add a local AI service such as Ollama
- Add CI with GitHub Actions
