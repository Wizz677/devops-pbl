import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

try:
    from .models import (
        TelemetryPayload,
        AlertPayload,
        NodeHeartbeatPayload,
        DashboardSummary,
    )
    from .database import (
        init_db,
        insert_telemetry,
        insert_alert,
        record_node_heartbeat,
        get_latest_telemetry,
        get_alerts,
        get_nodes,
        get_summary,
        log_activity,
    )
except (ImportError, ValueError):
    from models import (
        TelemetryPayload,
        AlertPayload,
        NodeHeartbeatPayload,
        DashboardSummary,
    )
    from database import (
        init_db,
        insert_telemetry,
        insert_alert,
        record_node_heartbeat,
        get_latest_telemetry,
        get_alerts,
        get_nodes,
        get_summary,
        log_activity,
    )

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("edgepulse.cloud_api")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing EdgePulse Database...")
    init_db()
    log_activity("SYSTEM_STARTUP", "EdgePulse Cloud API Service started successfully")
    yield
    logger.info("Shutting down EdgePulse Cloud API...")

app = FastAPI(
    title="EdgePulse Cloud API",
    description="Centralized cloud ingestion & analytics for EdgePulse IoT Edge Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/v1/health")
async def health_check():
    return {
        "status": "HEALTHY",
        "service": "EdgePulse Cloud API",
        "version": "1.0.0",
        "environment": os.getenv("ENVIRONMENT", "production"),
    }

@app.post("/api/v1/telemetry", status_code=status.HTTP_201_CREATED)
async def ingest_telemetry(payload: TelemetryPayload):
    try:
        inserted = insert_telemetry(payload.model_dump())
        if not inserted:
            return {"status": "DUPLICATE_IGNORED", "event_id": payload.event_id}
        return {"status": "SUCCESS", "event_id": payload.event_id}
    except Exception as e:
        logger.error(f"Error ingesting telemetry: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/telemetry/latest")
async def fetch_latest_telemetry(limit: int = 50):
    return get_latest_telemetry(limit=limit)

@app.post("/api/v1/alerts", status_code=status.HTTP_201_CREATED)
async def ingest_alert(payload: AlertPayload):
    try:
        inserted = insert_alert(payload.model_dump())
        return {"status": "SUCCESS" if inserted else "DUPLICATE_IGNORED", "alert_id": payload.alert_id}
    except Exception as e:
        logger.error(f"Error ingesting alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/alerts")
async def fetch_alerts(limit: int = 50):
    return get_alerts(limit=limit)

@app.post("/api/v1/nodes/heartbeat", status_code=status.HTTP_200_OK)
async def receive_node_heartbeat(payload: NodeHeartbeatPayload):
    try:
        record_node_heartbeat(payload.model_dump())
        return {"status": "RECORDED", "node_name": payload.node_name}
    except Exception as e:
        logger.error(f"Error recording heartbeat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/nodes")
async def fetch_nodes():
    return get_nodes()

@app.get("/api/v1/summary", response_model=DashboardSummary)
async def fetch_summary():
    try:
        summary_data = get_summary()
        return summary_data
    except Exception as e:
        logger.error(f"Error generating summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Mount static directory for the Web Dashboard
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.api_route("/", methods=["GET", "HEAD"])
    async def serve_dashboard():
        return FileResponse(os.path.join(static_dir, "index.html"))
