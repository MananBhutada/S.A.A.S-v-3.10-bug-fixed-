"""
api/main.py — FastAPI REST Backend for S.A.A.S.
================================================
Endpoints:
  GET  /                        — Welcome + API info
  GET  /health                  — System health check
  GET  /api/state               — Live bridge state (for dashboard)
  GET  /api/wards               — All wards with current readings
  GET  /api/wards/{ward_id}     — Single ward detail...(for further processing)
  GET  /api/alerts              — Recent alerts (paginated)
  GET  /api/pgrap               — P-GRAP status all wards
  GET  /api/history/{ward_id}   — Historical readings from DB
  GET  /api/analytics/summary   — Aggregated analytics
  POST /api/refresh             — Trigger manual data refresh

Run: uvicorn api.main:app --reload --port 8000
"""
from __future__ import annotations
import json
import logging
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "04_Bridge"))

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from state_manager import load_state
from monitoring.logger import get_logger

log = get_logger("API")

app = FastAPI(
    title="S.A.A.S. API",
    description="Smart Air Quality Agent System — Delhi Ward-Level AQI API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── helpers ───────────────────────────────────────────────────────────────────

def _load_json_safe(path: Path) -> list | dict:
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return []

def _aqi_category(aqi: float | None) -> str:
    if aqi is None: return "Unknown"
    if aqi <= 50:   return "Good"
    if aqi <= 100:  return "Satisfactory"
    if aqi <= 200:  return "Moderate"
    if aqi <= 300:  return "Poor"
    if aqi <= 400:  return "Very Poor"
    return "Severe"

def _stage_name(s: int) -> str:
    return ["Normal","Advisory","Action","Emergency","Lockdown"][s] if 0<=s<=4 else "?"

# ── root ──────────────────────────────────────────────────────────────────────
@app.get("/", include_in_schema=False)
def root():
    """Serve the unified S.A.A.S. home/dashboard UI."""
    return FileResponse(BASE_DIR / "dashboard" / "index.html", media_type="text/html")

# ── health ────────────────────────────────────────────────────────────────────
@app.get("/dashboard", include_in_schema=False)
@app.get("/dashboard/", include_in_schema=False)
def dashboard():
    """Serve the S.A.A.S. dashboard UI."""
    return FileResponse(BASE_DIR / "dashboard" / "index.html", media_type="text/html")


@app.get("/api/comms", include_in_schema=False)
def get_comms():
    """Agent message bus log for the dashboard."""
    data = _load_json_safe(BASE_DIR / "04_Bridge" / "agent_comms_log.json")
    return data if isinstance(data, list) else []


@app.get("/api/audit", include_in_schema=False)
def get_audit():
    """P-GRAP audit trail for the dashboard."""
    data = _load_json_safe(BASE_DIR / "04_Bridge" / "pgrap_audit_trail.json")
    return data if isinstance(data, list) else []


@app.get("/health")
def health():
    state      = load_state()
    wards      = state.get("wards", {})
    last_cycle = state.get("city", {}).get("last_full_cycle_utc")
    comms_path = BASE_DIR / "04_Bridge" / "agent_comms_log.json"
    audit_path = BASE_DIR / "04_Bridge" / "pgrap_audit_trail.json"

    # Check DB
    try:
        from db.session import check_db_health
        db_health = check_db_health()
    except Exception as e:
        db_health = {"status": "unavailable", "error": str(e)}

    # Data age
    age_secs = None
    if last_cycle:
        try:
            lc = datetime.fromisoformat(last_cycle.replace("Z", "+00:00"))
            age_secs = (datetime.now(timezone.utc) - lc).total_seconds()
        except Exception:
            pass

    triggered = [k for k, v in wards.items() if (v.get("pgrap_stage") or 0) >= 2]
    scrubbers  = [k for k, v in wards.items() if v.get("scrubber_active")]

    return {
        "status":              "healthy",
        "timestamp":           datetime.now(timezone.utc).isoformat(),
        "last_cycle_utc":      last_cycle,
        "data_age_seconds":    round(age_secs, 0) if age_secs else None,
        "wards_loaded":        len(wards),
        "pgrap_triggered":     triggered,
        "scrubbers_active":    scrubbers,
        "comms_messages":      len(_load_json_safe(comms_path)),
        "audit_events":        len(_load_json_safe(audit_path)),
        "database":            db_health,
        "api_keys": {
            "openweather": bool(os.getenv("OPENWEATHER_API_KEY") or os.getenv("OWM_API_KEY")),
            "groq":        bool(os.getenv("GROQ_API_KEY")),
        },
    }

# ── live state ────────────────────────────────────────────────────────────────
@app.get("/digital-twin", include_in_schema=False)
def digital_twin():
    """Serve the interactive 3D city twin."""
    return FileResponse(BASE_DIR / "dashboard" / "digital-twin.html")

@app.get("/api/state")
def get_state():
    """Full bridge state — used by dashboard fetch()."""
    return load_state()

# ── wards ─────────────────────────────────────────────────────────────────────
@app.get("/api/wards")
def get_wards(triggered_only: bool = Query(False)):
    state = load_state()
    wards = state.get("wards", {})
    result = []
    for name, w in wards.items():
        aqi   = w.get("aqi_current")
        stage = w.get("pgrap_stage", 0)
        if triggered_only and stage < 2:
            continue
        result.append({
            "ward_id":           name,
            "lat":               w.get("lat"),
            "lon":               w.get("lon"),
            "aqi":               aqi,
            "aqi_category":      _aqi_category(aqi),
            "effective_aqi":     w.get("effective_aqi"),
            "pm25":              w.get("pm25"),
            "pm10":              w.get("pm10"),
            "no2":               w.get("no2_ppb"),
            "co":                w.get("co_ppb"),
            "wind_speed_kmh":    w.get("wind_speed_kmh"),
            "wind_speed_ms":     w.get("wind_speed_ms"),
            "wind_bearing_deg":  w.get("wind_bearing_deg"),
            "pgrap_stage":       stage,
            "stage_name":        _stage_name(stage),
            "intent":            w.get("intent"),
            "vsn_mode":          w.get("vsn_mode"),
            "scrubber_active":   w.get("scrubber_active", False),
            "droplet_um":        w.get("droplet_um"),
            "credit_score":      w.get("credit_score"),
            "forecast_p10":      w.get("forecast_p10"),
            "forecast_p50":      w.get("forecast_p50"),
            "forecast_p90":      w.get("forecast_p90"),
            "pre_alert":         w.get("pre_alert", False),
            "source_ward":       w.get("source_ward"),
            "data_complete":     w.get("data_complete", False),
            "last_evaluated":    w.get("last_evaluated"),
        })
    result.sort(key=lambda x: (x.get("aqi") or 0), reverse=True)
    return {"count": len(result), "wards": result, "state_last_cycle_utc": state.get("city", {}).get("last_full_cycle_utc")}

@app.get("/api/wards/{ward_id}")
def get_ward(ward_id: str):
    state = load_state()
    w = state.get("wards", {}).get(ward_id)
    if not w:
        raise HTTPException(404, f"Ward '{ward_id}' not found in bridge state")
    return {"ward_id": ward_id, **w}

# ── alerts ────────────────────────────────────────────────────────────────────
@app.get("/api/alerts")
def get_alerts(limit: int = Query(50, le=200), severity: Optional[str] = None):
    audit_path = BASE_DIR / "04_Bridge" / "pgrap_audit_trail.json"
    events = _load_json_safe(audit_path)
    if not isinstance(events, list):
        events = []
    # Sort newest first
    events = sorted(events, key=lambda e: e.get("timestamp",""), reverse=True)
    if severity:
        stage_map = {"critical":4,"warning":3,"info":1}
        min_stage = stage_map.get(severity, 0)
        events = [e for e in events if (e.get("stage") or 0) >= min_stage]
    return {
        "count":  len(events[:limit]),
        "total":  len(events),
        "alerts": events[:limit],
    }

# ── pgrap ─────────────────────────────────────────────────────────────────────
@app.get("/api/pgrap")
def get_pgrap():
    state  = load_state()
    wards  = state.get("wards", {})
    stages = {0:[], 1:[], 2:[], 3:[], 4:[]}
    for name, w in wards.items():
        s = w.get("pgrap_stage", 0)
        stages[s].append({
            "ward": name, "aqi": w.get("aqi_current"),
            "intent": w.get("intent"), "scrubber": w.get("scrubber_active"),
        })
    return {
        "summary": {s: len(v) for s, v in stages.items()},
        "by_stage": stages,
        "highest_stage": max((w.get("pgrap_stage",0) for w in wards.values()), default=0),
        "scrubbers_active": sum(1 for w in wards.values() if w.get("scrubber_active")),
    }

# ── analytics ─────────────────────────────────────────────────────────────────
@app.get("/api/analytics/summary")
def analytics_summary():
    state = load_state()
    wards = list(state.get("wards", {}).values())
    audit = _load_json_safe(BASE_DIR / "04_Bridge" / "pgrap_audit_trail.json")
    if not isinstance(audit, list): audit = []

    aqis  = [w.get("aqi_current") for w in wards if w.get("aqi_current")]
    p90s  = [w.get("forecast_p90") for w in wards if w.get("forecast_p90")]

    try:
        from db.session import check_db_health, get_session
        from db.models import WardReading, Alert
        from sqlalchemy import func
        db_ok = check_db_health()["status"] == "healthy"
        if db_ok:
            with get_session() as s:
                total_readings = s.query(func.count(WardReading.id)).scalar()
                total_alerts   = s.query(func.count(Alert.id)).scalar()
                avg_aqi_db     = s.query(func.avg(WardReading.aqi)).scalar()
        else:
            total_readings = total_alerts = avg_aqi_db = None
    except Exception:
        total_readings = total_alerts = avg_aqi_db = None

    return {
        "live": {
            "ward_count":      len(wards),
            "city_peak_aqi":   max(aqis) if aqis else None,
            "city_avg_aqi":    round(sum(aqis)/len(aqis),1) if aqis else None,
            "max_p90_forecast":max(p90s) if p90s else None,
            "pgrap_triggered": sum(1 for w in wards if (w.get("pgrap_stage",0))>=2),
            "scrubbers_active":sum(1 for w in wards if w.get("scrubber_active")),
            "audit_events":    len(audit),
        },
        "historical_db": {
            "total_readings": total_readings,
            "total_alerts":   total_alerts,
            "avg_aqi":        round(avg_aqi_db, 1) if avg_aqi_db else None,
        },
    }

# ── policy RAG (separate from existing governance engine) ─────────────────────
@app.get("/api/policies/collections")
def get_policy_collections():
    from services.policy_rag import load_policy_library
    library = load_policy_library()
    return {"collections": [
        {"id": key, "label": value.get("label"),
         "jurisdiction": value.get("jurisdiction"),
         "status": value.get("status", "curated_reference")}
        for key, value in library["collections"].items()
    ], "notice": library.get("notice")}


@app.get("/api/policies/retrieve")
def retrieve_policy_documents(collection: str = Query(...),
                              q: str = Query("air quality"),
                              ward: Optional[str] = None,
                              top_k: int = Query(5, ge=1, le=20)):
    from services.policy_rag import retrieve_policies
    try:
        index_path = BASE_DIR / "data" / "policy_rag_index.sqlite3"
        if collection not in {"grap", "pgrap", "international"}:
            raise ValueError("collection must be one of: grap, pgrap, international")
        if index_path.exists():
            from services.policy_vector_index import search_chunks
            result = search_chunks(q, collection, index_path, top_k=top_k)
            if not result.get("results"):
                # Keep the curated starter corpus searchable until verified source files are ingested.
                result = retrieve_policies(collection, q, ward=ward, top_k=top_k)
                result["retrieval_mode"] = "curated_lexical_fallback"
            result.update({"collection": collection, "ward": ward,
                           "query": q,
                           "notice": "Retrieved source chunks are evidence, not legal advice. Confirm jurisdiction, effective dates and current official text."})
            if ward:
                from services.policy_history_eval import evaluate_ward_history
                result["ward_context"] = evaluate_ward_history(ward, days=30)
            return result
        return retrieve_policies(collection, q, ward=ward, top_k=top_k)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception:
        log.exception("Policy retrieval failed")
        raise HTTPException(503, "Policy retrieval index is unavailable")


@app.get("/api/policies/pgrap/simulate")
def simulate_predictive_pgrap():
    from services.policy_rag import simulate_all_wards
    state = load_state()
    return simulate_all_wards(state.get("wards", {}))


@app.get("/api/policies/pgrap/simulate/{ward_id}")
def simulate_predictive_pgrap_ward(ward_id: str):
    from services.policy_rag import simulate_ward_policy
    state = load_state()
    ward = state.get("wards", {}).get(ward_id)
    if ward is None:
        raise HTTPException(404, f"Ward '{ward_id}' not found in bridge state")
    return simulate_ward_policy(ward_id, ward)


# ── versioned semantic policy retrieval and historical evidence ──────────────
@app.get("/api/policies/history/{ward_id}")
def get_policy_ward_history(ward_id: str, days: int = Query(30, ge=1, le=365)):
    from services.policy_history_eval import evaluate_ward_history
    try:
        return evaluate_ward_history(ward_id, days=days)
    except Exception as exc:
        log.exception("Policy historical evidence query failed")
        raise HTTPException(503, "Historical database evidence is unavailable")


@app.get("/api/policies/index/status")
def get_policy_index_status():
    from services.policy_vector_index import connect
    index_path = BASE_DIR / "data" / "policy_rag_index.sqlite3"
    if not index_path.exists():
        return {"available": False, "documents": 0, "chunks": 0,
                "message": "Run python -m services.policy_ingestion after adding verified sources."}
    try:
        with connect(index_path) as db:
            docs = db.execute("SELECT COUNT(*) FROM documents WHERE active=1").fetchone()[0]
            chunks = db.execute("SELECT COUNT(*) FROM policy_chunks c JOIN documents d USING(version_id) WHERE d.active=1").fetchone()[0]
            embedded = db.execute("SELECT COUNT(*) FROM policy_chunks c JOIN documents d USING(version_id) WHERE d.active=1 AND c.embedding_json IS NOT NULL").fetchone()[0]
        return {"available": True, "documents": docs, "chunks": chunks,
                "embedded_chunks": embedded, "lexical_chunks": chunks - embedded}
    except Exception:
        log.exception("Policy index status failed")
        raise HTTPException(503, "Policy index is unreadable")


# ── manual refresh ────────────────────────────────────────────────────────────
@app.post("/api/refresh")
def trigger_refresh():
    """Reload bridge state from disk (useful for testing)."""
    state = load_state()
    return {
        "status":    "refreshed",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "wards":     list(state.get("wards", {}).keys()),
    }
