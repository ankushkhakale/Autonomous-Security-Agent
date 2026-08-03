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

**SENTINEL** is an autonomous, privacy-focused SOC threat investigation engine. Powered by Google's on-device **Gemma 3** AI model and the **Model Context Protocol (MCP)**, SENTINEL automatically triages alerts, queries SIEM log telemetry, evaluates evidence against MITRE ATT&CK graphs, and generates comprehensive SOC incident reports and executive briefings—100% locally.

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

- **100% Local & Private AI:** Powered by **Gemma 3 (4B)** via Ollama. Zero data exfiltration—security logs remain strictly on-device.
- **Autonomous Multi-Agent Architecture:** Google Antigravity-based Root, Investigation, Enrichment, and Reporting Agents orchestrating graph-driven investigations.
- **Model Context Protocol (MCP):** Standardized MCP server exposing secure `search_logs` tools to AI agents for SIEM telemetry retrieval.
- **MITRE ATT&CK Graph Engine:** YAML-driven attack graph execution (`Brute Force`, `Insider Exfiltration`, `Phishing to Malware`).
- **Automated Dual Reporting:** Generates detailed technical SOC reports with inline `[T-code]` MITRE tags and concise 2-3 sentence executive summaries.
- **Red Team Simulator & "Judge Mode":** Integrated attack injector featuring a one-click random scenario trigger (`POST /redteam/inject`).

---

## 🏗️ Architecture & Services

```mermaid
flowchart TB
    UI[Frontend Dashboard :8081] -->|POST /investigate| API[FastAPI Orchestrator :8000]
    API --> Root[Root Agent]
    Root --> Inv[Investigation Agent]
    Root --> Rep[Reporting Agent]
    Inv -->|REST /tools/search_logs| MCP[MCP Server :8100]
    MCP --> ES[(Elasticsearch :9200)]
    Inv -->|Local Inference| LLM[Ollama Gemma 3:4b]
    RedTeam[Red Team Agent :8200] -->|Inject Scenarios| ES
```

| Service | Port | Description |
|---|---|---|
| **Frontend Console** | `8081` | Nginx SPA Dashboard |
| **API Orchestrator** | `8000` | FastAPI Backend & AGY Root Agent |
| **MCP Server** | `8100` | Model Context Protocol Server |
| **Red Team Agent** | `8200` | Attack Simulation & Scenario Injector |
| **Ollama** | `11434` | On-device Gemma 3 (4B) LLM Server |
| **Elasticsearch** | `9200` | SIEM Log Telemetry Database |

---

## 🚀 Quickstart & Deployment

### 1. Clone & Start
```bash
git clone https://github.com/ankushkhakale/Autonomous-Security-Agent.git
cd Autonomous-Security-Agent/sentinel
docker compose up -d --build
```

### 2. Access the Console
Open **http://localhost:8081** in your browser.

### 3. Run a Demonstration
- **One-Click Demo ("Judge Mode"):** Click **`⚡ Judge Mode`** in the top nav to randomly inject an attack scenario and launch an immediate AI investigation.
- **Manual Demo:** Click **"🧪 Inject Scenario"** $\rightarrow$ select an attack path $\rightarrow$ click **"▶ Investigate"**.

---

## 📡 Core API Endpoints

- `POST /investigate` — Start a new AI threat investigation.
- `GET /session/{id}` — Fetch session state, metrics, and evidence graph.
- `GET /session/{id}/report` — Retrieve technical SOC report and executive summary.
- `GET /session/{id}/timeline` — Fetch chronological evidence timeline.
- `GET /session/{id}/suggestions` — Get AI-generated hardening recommendations.
- `POST /redteam/inject` — Randomly inject an attack scenario (Judge Mode).
- `POST /trigger/{scenario}` — Inject a specific attack scenario (`brute_force`, `insider`, `phishing`).

---

<div align="center">
  <sub>Built for autonomous, privacy-preserving security operations.</sub>
</div>
