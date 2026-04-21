import io
import logging
import os
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from minio import Minio
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel
from sqlalchemy import DateTime, String, create_engine, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from starlette.responses import Response


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("ai-ready-cloud-homelab")
log_dir = "/var/log/homelab"
os.makedirs(log_dir, exist_ok=True)
file_handler = logging.FileHandler(os.path.join(log_dir, "app.log"))
file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s"))
logger.addHandler(file_handler)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://homelab:homelab@db:5432/homelab")
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "minio:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minioadmin")
MINIO_BUCKET = os.getenv("MINIO_BUCKET", "homelab-files")

REQUEST_COUNT = Counter("homelab_api_requests_total", "Total API requests", ["endpoint"])
FILES_CREATED = Counter("homelab_files_created_total", "Files created in the homelab")
REQUEST_LATENCY = Histogram("homelab_request_latency_seconds", "Latency of core requests", ["endpoint"])
DB_HEALTH = Gauge("homelab_database_healthy", "Database connectivity state")
MINIO_HEALTH = Gauge("homelab_minio_healthy", "MinIO connectivity state")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)


class Base(DeclarativeBase):
    pass


class StoredFile(Base):
    __tablename__ = "stored_files"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class FilePayload(BaseModel):
    name: str
    content: str


def build_minio_client() -> Minio:
    return Minio(
        MINIO_ENDPOINT,
        access_key=MINIO_ACCESS_KEY,
        secret_key=MINIO_SECRET_KEY,
        secure=False,
    )


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Starting AI-ready cloud homelab app")
    Base.metadata.create_all(engine)
    client = build_minio_client()
    if not client.bucket_exists(MINIO_BUCKET):
        client.make_bucket(MINIO_BUCKET)
        logger.info("Created MinIO bucket %s", MINIO_BUCKET)
    yield
    logger.info("Shutting down AI-ready cloud homelab app")


app = FastAPI(title="AI-Ready Cloud Homelab", version="1.0.0", lifespan=lifespan)


@app.get("/")
def root():
    REQUEST_COUNT.labels(endpoint="/").inc()
    return {
        "project": "ai-ready-cloud-homelab",
        "message": "Local AI/cloud platform demo is running.",
    }


@app.get("/health")
def health():
    start = time.perf_counter()
    REQUEST_COUNT.labels(endpoint="/health").inc()

    db_ok = False
    minio_ok = False

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        db_ok = True
        DB_HEALTH.set(1)
    except Exception:
        DB_HEALTH.set(0)
        logger.exception("Database health check failed")

    try:
        client = build_minio_client()
        minio_ok = client.bucket_exists(MINIO_BUCKET)
        MINIO_HEALTH.set(1 if minio_ok else 0)
    except Exception:
        MINIO_HEALTH.set(0)
        logger.exception("MinIO health check failed")

    REQUEST_LATENCY.labels(endpoint="/health").observe(time.perf_counter() - start)
    status = "healthy" if db_ok and minio_ok else "degraded"
    return {
        "status": status,
        "database": db_ok,
        "object_storage": minio_ok,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/v1/status")
def api_status():
    REQUEST_COUNT.labels(endpoint="/api/v1/status").inc()
    with Session(engine) as session:
        file_count = len(session.scalars(select(StoredFile)).all())
    return {
        "environment": os.getenv("APP_ENV", "development"),
        "tracked_files": file_count,
        "time_utc": datetime.now(timezone.utc).isoformat(),
        "components": ["api", "postgres", "minio", "prometheus", "grafana", "loki"],
    }


@app.get("/api/v1/files")
def list_files():
    REQUEST_COUNT.labels(endpoint="/api/v1/files").inc()
    with Session(engine) as session:
        files = session.scalars(select(StoredFile).order_by(StoredFile.created_at.desc())).all()
    return [
        {"id": item.id, "name": item.name, "created_at": item.created_at.isoformat()}
        for item in files
    ]


@app.post("/api/v1/files", status_code=201)
def create_file(payload: FilePayload):
    start = time.perf_counter()
    REQUEST_COUNT.labels(endpoint="/api/v1/files:post").inc()

    with Session(engine) as session:
        existing = session.scalar(select(StoredFile).where(StoredFile.name == payload.name))
        if existing:
            raise HTTPException(status_code=409, detail="A file with this name already exists.")

        record = StoredFile(name=payload.name, created_at=datetime.now(timezone.utc))
        session.add(record)
        session.commit()
        session.refresh(record)

    file_bytes = payload.content.encode("utf-8")
    client = build_minio_client()
    client.put_object(
        MINIO_BUCKET,
        payload.name,
        data=io.BytesIO(file_bytes),
        length=len(file_bytes),
        content_type="text/plain",
    )

    FILES_CREATED.inc()
    REQUEST_LATENCY.labels(endpoint="/api/v1/files:post").observe(time.perf_counter() - start)
    logger.info("Stored file '%s' in PostgreSQL and MinIO", payload.name)
    return {"id": record.id, "name": record.name, "stored": True}
