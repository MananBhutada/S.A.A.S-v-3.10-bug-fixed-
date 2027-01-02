"""Descriptive, ward-scoped historical evidence; not causal impact estimation."""
from __future__ import annotations
from datetime import datetime,timedelta,timezone
from typing import Any

def evaluate_ward_history(ward_id:str,days:int=30)->dict[str,Any]:
    from db.session import get_session
    from db.models import WardReading,PGRAPAction,Alert
    cutoff=datetime.now(timezone.utc)-timedelta(days=days)
    with get_session() as session:
        rows=session.query(WardReading).filter(WardReading.ward_id==ward_id,
             WardReading.timestamp>=cutoff).order_by(WardReading.timestamp.asc()).limit(1000).all()
        actions=session.query(PGRAPAction).filter(PGRAPAction.ward_id==ward_id,
             PGRAPAction.timestamp>=cutoff).order_by(PGRAPAction.timestamp.asc()).all()
        alerts=session.query(Alert).filter(Alert.ward_id==ward_id,
             Alert.timestamp>=cutoff).count()
    def mean(values):
        values=[float(v) for v in values if v is not None]
        return round(sum(values)/len(values),2) if values else None
    readings=[{"timestamp":r.timestamp.isoformat() if r.timestamp else None,"aqi":r.aqi,
               "pm25":r.pm25,"pm10":r.pm10,"stage":r.pgrap_stage,
               "forecast_p90":r.forecast_p90,"intent":r.intent,"source":r.data_source}
              for r in rows]
    by_stage={}
    for r in rows:
        key=str(r.pgrap_stage if r.pgrap_stage is not None else "unknown")
        by_stage.setdefault(key,[]).append(r.aqi)
    stage_summary={k:{"readings":len(v),"mean_aqi":mean(v)} for k,v in by_stage.items()}
    action_outcomes=[]
    for action in actions:
        action_outcomes.append({"timestamp":action.timestamp.isoformat() if action.timestamp else None,
          "stage":action.pgrap_stage,"action":action.action_desc,"aqi_at_entry":action.aqi_at_entry,
          "aqi_at_exit":action.aqi_at_exit,"duration_hours":action.duration_hours,
          "observed_delta":round(action.aqi_at_exit-action.aqi_at_entry,2)
             if action.aqi_at_exit is not None and action.aqi_at_entry is not None else None,
          "policy_vetoed":action.policy_vetoed,"veto_reason":action.veto_reason})
    return {"ward_id":ward_id,"window_days":days,"reading_count":len(rows),
      "action_count":len(actions),"alert_count":alerts,"mean_aqi":mean(r.aqi for r in rows),
      "mean_pm25":mean(r.pm25 for r in rows),"mean_pm10":mean(r.pm10 for r in rows),
      "stage_summary":stage_summary,"action_outcomes":action_outcomes,"readings":readings,
      "evidence_status":"available" if rows else "no_historical_rows",
      "interpretation":"Descriptive observations only. Entry/exit AQI differences are not causal effects; weather, seasonality, source mix, missingness and concurrent actions are not controlled."}
