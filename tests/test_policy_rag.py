import json
from pathlib import Path
import sys
BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from services.policy_rag import retrieve_policies, simulate_ward_policy, simulate_all_wards

def test_three_policy_collections_retrieve_separately():
    assert retrieve_policies("grap", "construction dust")["collection"] == "grap"
    assert retrieve_policies("pgrap", "forecast early warning")["collection"] == "pgrap"
    assert retrieve_policies("international", "local action plan")["collection"] == "international"

def test_invalid_collection_rejected():
    try:
        retrieve_policies("all", "air quality")
        assert False
    except ValueError:
        pass

def test_predictive_thresholds_start_fifty_below_existing():
    assert simulate_ward_policy("Ward A", {"forecast_p90": 49})["stage"] == 0
    assert simulate_ward_policy("Ward A", {"forecast_p90": 50})["stage"] == 1
    assert simulate_ward_policy("Ward A", {"forecast_p90": 150})["stage"] == 2
    assert simulate_ward_policy("Ward A", {"forecast_p90": 250})["stage"] == 3
    assert simulate_ward_policy("Ward A", {"forecast_p90": 350})["stage"] == 4

def test_missing_forecast_is_not_replaced_with_current_aqi():
    result = simulate_ward_policy("Ward A", {"aqi_current": 420})
    assert result["available"] is False

def test_simulation_never_claims_legal_authority_or_actuates():
    result = simulate_ward_policy("Ward A", {"forecast_p90": 360})
    assert result["binding_law"] is False
    assert result["requires_human_authority"] is True
    assert "does not execute" in result["notice"]

def test_policy_library_has_three_collections():
    data = json.loads((BASE / "policy" / "air_quality_policy_library.json").read_text())
    assert set(data["collections"]) == {"grap", "pgrap", "international"}
