"""
Red Team Agent — FastAPI injector service.

Exposes:
  GET  /healthz                   — liveness check
  POST /trigger/{scenario}        — inject a named scenario
  POST /redteam/inject            — inject a RANDOM scenario (T6.3 one-click judge trigger)
  POST /investigate/{scenario}    — inject + immediately start investigation (convenience)

Scenarios: brute_force, insider, phishing
"""
import logging
import random
import sys

from fastapi import BackgroundTasks
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import redteam_agent.scenarios.brute_force_lateral_movement as brute_force_scenario
import redteam_agent.scenarios.insider_exfiltration as insider_scenario
import redteam_agent.scenarios.phishing_to_malware as phishing_scenario

logging.basicConfig(
    level=logging.INFO,
    format=(
        '{"time": "%(asctime)s", "level": "%(levelname)s", '
        '"message": "%(message)s"}'
    ),
    stream=sys.stdout,
)
logger = logging.getLogger("redteam_agent")

app = FastAPI(title="SENTINEL Red Team Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registry of all available scenarios
SCENARIOS = {
    "brute_force": {
        "name": "Brute Force → Lateral Movement",
        "description": "20 failed SSH logins, auth success, sudo escalation, lateral movement to second host.",
        "graph": "brute_force_lateral_movement",
        "module": brute_force_scenario,
    },
    "insider": {
        "name": "Insider Data Exfiltration",
        "description": "Sensitive file access, archive staging, large outbound transfer to external IP.",
        "graph": "insider_exfiltration",
        "module": insider_scenario,
    },
    "phishing": {
        "name": "Phishing → Malware Persistence",
        "description": "Phishing email delivered, malicious attachment executed, registry persistence added.",
        "graph": "phishing_to_malware",
        "module": phishing_scenario,
    },
}


@app.get("/healthz")
async def healthz():
    logger.info("Health check endpoint called on redteam agent")
    return {"status": "ok", "scenarios": list(SCENARIOS.keys())}


@app.get("/scenarios")
async def list_scenarios():
    """List all available attack scenarios."""
    return {
        "scenarios": [
            {
                "id": sid,
                "name": s["name"],
                "description": s["description"],
                "graph": s["graph"],
            }
            for sid, s in SCENARIOS.items()
        ]
    }


@app.post("/trigger/{scenario}")
async def trigger_scenario(scenario: str, background_tasks: BackgroundTasks):
    """
    Inject a named scenario into Elasticsearch.
    Valid: brute_force, insider, phishing
    """
    if scenario not in SCENARIOS:
        return {"error": f"Unknown scenario '{scenario}'. Valid: {list(SCENARIOS.keys())}"}

    s = SCENARIOS[scenario]
    background_tasks.add_task(s["module"].inject)
    logger.info(f"Triggered scenario: {scenario}")
    return {
        "status": "injecting",
        "scenario": scenario,
        "name": s["name"],
        "graph": s["graph"],
        "description": s["description"],
    }


@app.post("/redteam/inject")
async def random_inject(background_tasks: BackgroundTasks):
    """
    T6.3 — One-click judge trigger.
    Picks a RANDOM scenario (not team-selected) and injects it.
    Returns which scenario was chosen so the investigation API can use the right graph.
    """
    scenario_id = random.choice(list(SCENARIOS.keys()))
    s = SCENARIOS[scenario_id]
    background_tasks.add_task(s["module"].inject)
    logger.info(f"Random inject triggered — chose: {scenario_id}")
    return {
        "status": "injecting",
        "scenario": scenario_id,
        "name": s["name"],
        "graph": s["graph"],
        "description": s["description"],
        "message": f"Randomly selected '{s['name']}' — investigation will start shortly.",
    }


class InjectAndInvestigateRequest(BaseModel):
    scenario: str = "random"


@app.post("/redteam/inject_and_investigate")
async def inject_and_investigate(
    req: InjectAndInvestigateRequest,
    background_tasks: BackgroundTasks,
):
    """
    Convenience endpoint: inject scenario synchronously, then return
    the scenario details so the frontend can immediately POST /investigate.
    """
    if req.scenario == "random":
        scenario_id = random.choice(list(SCENARIOS.keys()))
    elif req.scenario in SCENARIOS:
        scenario_id = req.scenario
    else:
        return {"error": f"Unknown scenario '{req.scenario}'."}

    s = SCENARIOS[scenario_id]
    # Run injection in background so it completes before investigation starts
    background_tasks.add_task(s["module"].inject)

    return {
        "status": "injecting",
        "scenario": scenario_id,
        "name": s["name"],
        "graph": s["graph"],
        "description": s["description"],
        "investigate_query": f"Investigate this incident: {s['description']}",
    }
