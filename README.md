<div align="center">
  <h1>⬡ SENTINEL</h1>
  <p><b>Autonomous AI Threat Investigation Engine</b></p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.11+-3776AB.svg?style=flat-square&logo=python&logoColor=white" alt="Python">
    <img src="https://img.shields.io/badge/FastAPI-0.103+-009688.svg?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI">
    <img src="https://img.shields.io/badge/Docker-Multi--Container-2496ED.svg?style=flat-square&logo=docker&logoColor=white" alt="Docker">
    <img src="https://img.shields.io/badge/AI-Gemma_3_4B-4285F4.svg?style=flat-square&logo=google&logoColor=white" alt="Gemma 3">
    <img src="https://img.shields.io/badge/MCP-Integrated-8A2BE2.svg?style=flat-square" alt="MCP">
    <img src="https://img.shields.io/badge/Elasticsearch-8.10-005571.svg?style=flat-square&logo=elasticsearch&logoColor=white" alt="Elasticsearch">
  </p>
</div>

---

**SENTINEL** is a local security investigation tool. It uses **Gemma 3** through Ollama to analyze Elasticsearch logs, follow MITRE ATT&CK investigation graphs, and produce technical and executive reports. The services run locally in Docker Compose.

---

## 📸 Interface Preview

| **KPI Dashboard & Monitor** | **Real-Time Evidence Graph** |
| :---: | :---: |
| <img src="assets/dashboard.png" width="450" alt="SENTINEL Dashboard"> | <img src="assets/investigation_canvas.png" width="450" alt="Investigation Canvas"> |

| **Technical SOC Incident Report** | **CISO Executive Summary** |
| :---: | :---: |
| <img src="assets/soc_report.png" width="450" alt="Technical SOC Report"> | <img src="assets/exec_summary.png" width="450" alt="Executive Summary"> |

| **SIEM Log Telemetry Viewer** |
| :---: |
| <img src="assets/log_viewer.png" width="900" alt="Log Viewer"> |

---

## ✨ Key Features

- **Local AI:** Uses Gemma 3 (4B) served by Ollama.
- **Guided investigations:** Root, investigation, enrichment, and reporting agents work through YAML-defined MITRE ATT&CK graphs.
- **Log search:** An MCP server provides tools for querying Elasticsearch telemetry.
- **Incident reports:** Produces technical SOC findings and an executive summary.
- **Scenario simulator:** Injects brute-force, insider, or phishing test logs; it can also choose a random scenario.

---

## 🏗️ Architecture & Services

```mermaid
flowchart TB
    UI[Frontend Dashboard :8081] -->|POST /investigate| API[FastAPI Orchestrator :8000]
    API --> Root[Root Agent]
    Root --> Inv[Investigation Agent]
    Root --> Rep[Reporting Agent]
    Inv -->|Search logs| MCP[MCP Server :8100]
    MCP --> ES[(Elasticsearch :9200)]
    Inv -->|Inference| LLM[Ollama Gemma 3:4b]
    RedTeam[Red Team Agent :8200] -->|Test logs| ES
```

| Service | Port | Purpose |
|---|---:|---|
| Frontend | `8081` | Web dashboard |
| API | `8000` | Starts investigations and serves results |
| MCP server | `8100` | Searches Elasticsearch logs for the agents |
| Red team agent | `8200` | Injects test scenarios |
| LiteLLM | `4000` | Model proxy |
| Ollama | `11434` | Runs Gemma 3 (internal to Docker) |
| Elasticsearch | `9200` | Stores log telemetry (internal to Docker) |

---

## 🚀 Quickstart & Deployment

### 1. Start the services

Run these commands from the repository root. Docker Compose expects a `.env` file; the defaults work with an empty file.

```bash
git clone https://github.com/ankushkhakale/Autonomous-Security-Agent.git
cd Autonomous-Security-Agent
touch .env
docker compose up -d --build
```

The first start downloads the Gemma model and may take a while. Once the services are ready, open **http://localhost:8081**.

To stop the services without deleting saved data, run `docker compose down`.

---

## 📡 Core API Endpoints

- `POST http://localhost:8000/investigate` — Start an investigation.
- `GET http://localhost:8000/session/{id}` — Get session status and metrics.
- `GET http://localhost:8000/session/{id}/graph` — Get investigation evidence.
- `GET http://localhost:8000/session/{id}/report` — Get the SOC report and executive summary.
- `GET http://localhost:8000/session/{id}/timeline` — Get the evidence timeline.
- `GET http://localhost:8000/session/{id}/suggestions` — Get prevention suggestions.
- `GET http://localhost:8000/logs` — Get recent logs.
- `POST http://localhost:8200/redteam/inject` — Inject a random test scenario.
- `POST http://localhost:8200/trigger/{scenario}` — Inject `brute_force`, `insider`, or `phishing`.

---

<div align="center">
  <sub>Built for autonomous, privacy-preserving security operations.</sub>
</div>
