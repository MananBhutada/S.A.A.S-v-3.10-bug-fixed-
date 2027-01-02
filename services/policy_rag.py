"""Retrieval-first policy library and ward-scoped simulation recommendations.

This module is deliberately deterministic and dependency-free. It does not invoke
LLMs, change the existing P-GRAP engine, or execute enforcement/device actions.
"""
from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
POLICY_PATH = BASE_DIR / "policy" / "air_quality_policy_library.json"
COLLECTIONS = {"grap", "pgrap", "international"}

def load_policy_library() -> dict[str, Any]:
    with POLICY_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)

def _tokens(value: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", value.lower()) if len(t) > 2}

def retrieve_policies(collection: str, query: str, ward: str | None = None,
                      top_k: int = 5) -> dict[str, Any]:
    collection = collection.lower().strip()
    if collection not in COLLECTIONS:
        raise ValueError("collection must be one of: grap, pgrap, international")
    library = load_policy_library()
    bucket = library["collections"][collection]
    q = _tokens(query)
    docs = bucket.get("documents", [])
    if collection == "pgrap":
        docs = [{
            "id": f"PGRAP-STAGE-{stage['stage']}",
            "title": f"Proposed P-GRAP {stage['name']} (Stage {stage['stage']})",
            "type": "non_binding_simulation_policy",
            "jurisdiction": bucket.get("jurisdiction"),
            "status": bucket.get("status"),
            "topics": ["predictive AQI", "forecast P90", "ward action", "early warning"],
            "summary": stage["description"] + " Threshold: " +
                       str(stage.get("forecast_p90_gte", "below 50")) + " AQI.",
            "actions": bucket.get("rules", []),
            "threshold": stage.get("forecast_p90_gte")
        } for stage in bucket.get("stages", [])]
    ranked = []
    for doc in docs:
        text = " ".join([doc.get("title", ""), doc.get("summary", ""),
                         " ".join(doc.get("topics", [])),
                         " ".join(doc.get("actions", doc.get("transferable_practices", [])))])
        tokens = _tokens(text)
        score = len(q & tokens) / max(1, len(q)) if q else 0.0
        if score > 0:
            ranked.append((score, doc))
    ranked.sort(key=lambda item: (-item[0], item[1].get("id", "")))
    result = [{"score": round(score, 4), **doc} for score, doc in ranked[:max(1, min(top_k, 20))]]
    return {"collection": collection, "label": bucket.get("label"),
            "jurisdiction": bucket.get("jurisdiction"), "ward": ward,
            "query": query, "count": len(result), "results": result,
            "notice": library.get("notice")}

def simulate_ward_policy(ward_id: str, ward_data: dict[str, Any]) -> dict[str, Any]:
    """Apply proposed P-GRAP thresholds to one ward; recommendation only."""
    thresholds = [50, 150, 250, 350]
    forecast = ward_data.get("forecast_p90")
    current = ward_data.get("aqi_current")
    if forecast is None:
        return {"ward_id": ward_id, "available": False,
                "reason": "forecast_p90 unavailable; no current-value substitution",
                "current_aqi": current, "policy": "pgrap"}
    try:
        value = float(forecast)
    except (TypeError, ValueError):
        return {"ward_id": ward_id, "available": False,
                "reason": "forecast_p90 is not numeric", "policy": "pgrap"}
    stage = sum(value >= threshold for threshold in thresholds)
    stage_names = ["Baseline", "Early Watch", "Preventive Action",
                   "High Risk", "Critical Preparedness"]
    recommendations = {
        0: ["Continue ward monitoring and validate data freshness."],
        1: ["Validate sensor completeness and trend.", "Prepare a ward-level public advisory draft.", "Inspect reported dust and open-burning hotspots."],
        2: ["Prioritise road/construction dust hotspots for authorised inspection.", "Schedule targeted dust suppression where locally suitable.", "Review waste-burning reports with municipal teams."],
        3: ["Coordinate multi-source inspections with competent authorities.", "Prepare health advisory drafts for sensitive locations.", "Assess transport and industrial source interventions for human review."],
        4: ["Initiate incident coordination and emergency readiness review.", "Escalate evidence to authorised municipal and pollution-control officials.", "Present restrictive measures only as proposals requiring legal authority approval."]
    }
    return {"ward_id": ward_id, "available": True, "policy": "pgrap_simulation",
            "binding_law": False, "stage": stage, "stage_name": stage_names[stage],
            "forecast_p90": value, "current_aqi": current,
            "thresholds": thresholds, "recommendations": recommendations[stage],
            "requires_human_authority": stage >= 2,
            "source_context": {"intent": ward_data.get("intent"),
                               "pm25": ward_data.get("pm25"),
                               "pm10": ward_data.get("pm10"),
                               "data_complete": ward_data.get("data_complete"),
                               "last_evaluated": ward_data.get("last_evaluated")},
            "notice": "Experimental simulation policy; not statutory GRAP and does not execute actions."}

def simulate_all_wards(wards: dict[str, dict[str, Any]]) -> dict[str, Any]:
    results = [simulate_ward_policy(name, data) for name, data in wards.items()]
    results.sort(key=lambda item: (not item.get("available", False),
                                   -item.get("stage", -1), item["ward_id"]))
    return {"count": len(results), "wards": results,
            "policy": "pgrap_simulation", "binding_law": False}
