<div align="center">
  <h1>⬡ SENTINEL</h1>
  <p><b>Autonomous AI Threat Investigation Engine</b></p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.11+-blue.svg" alt="Python">
    <img src="https://img.shields.io/badge/FastAPI-0.103+-009688.svg" alt="FastAPI">
    <img src="https://img.shields.io/badge/Docker-Enabled-2496ED.svg" alt="Docker">
    <img src="https://img.shields.io/badge/AI-Gemma_3-orange.svg" alt="Gemma 3">
    <img src="https://img.shields.io/badge/MCP-Integrated-8A2BE2.svg" alt="MCP">
  </p>
</div>

<br>

**SENTINEL** is a next-generation, fully autonomous Security Operations Center (SOC) investigation engine. It leverages on-device Large Language Models (LLMs) and the **Model Context Protocol (MCP)** to autonomously triage alerts, query SIEM data, evaluate evidence against MITRE ATT&CK graphs, and generate actionable incident reports—all without exposing sensitive log data to external APIs.

---

## 📸 Dashboard Preview

| Investigation Dashboard | Executive Summary |
| :---: | :---: |
| <img src="assets/dashboard.png" width="400" alt="Dashboard"> | <img src="assets/exec_summary.png" width="400" alt="Executive Summary"> |
| **Log Viewer** | **AI-Generated SOC Report** |
| <img src="assets/log_viewer.png" width="400" alt="Log Viewer"> | <img src="assets/soc_report.png" width="400" alt="SOC Report"> |

---

## ✨ Key Features

- **100% Local AI Execution:** Powered by Google's **Gemma 3** (via Ollama), ensuring zero data exfiltration. Your logs never leave your infrastructure.
- **Autonomous Agentic Workflows:** Navigates complex attack graphs autonomously, deciding which logs to query and evaluating evidence step-by-step.
- **Model Context Protocol (MCP):** Utilizes a standardized MCP server to dynamically equip the AI agents with tools (like querying Elasticsearch), making the architecture highly extensible.
- **Real-Time Interactive Dashboard:** A sleek, single-page operator console visualizing the investigation graph, attack timeline, and key performance indicators in real-time.
- **Automated Reporting:** Generates comprehensive technical SOC incident reports, executive summaries, and AI-driven prevention recommendations based on confirmed attack paths.
- **Red-Team Simulator:** Built-in simulation agent to inject realistic attack patterns (e.g., Insider Threat & Exfiltration) for testing and demonstrations.

## 🏗️ Architecture

The system is fully containerized and consists of several microservices working in tandem:

1. **API (FastAPI):** The central orchestrator. Manages investigation sessions, orchestrates the Root Agent, and serves the REST API for the frontend.
2. **MCP Server:** A standalone server implementing the Model Context Protocol. It exposes the `search_logs` tool to the agents, bridging the AI with Elasticsearch.
3. **Ollama:** Runs the `gemma3:4b` model locally for high-speed, private inference.
4. **Elasticsearch:** The SIEM backend storing all system, network, and application logs.
5. **Red-Team Agent:** A utility service for injecting realistic, multi-stage attack logs into Elasticsearch.
6. **Frontend:** A modern, vanilla JS/CSS Single Page Application (SPA) providing the SOC dashboard.

## 🚀 Getting Started

### Prerequisites
- Docker and Docker Compose
- Sufficient system resources to run Ollama and Elasticsearch (minimum 8GB RAM recommended)

### Installation & Deployment

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-org/sentinel.git
   cd sentinel
   ```

2. **Start the environment:**
   Bring up the entire stack using Docker Compose:
   ```bash
   docker compose up -d --build
   ```

3. **Verify Health:**
   Ensure all containers are healthy. The API will be available at `http://localhost:8000`.
   ```bash
   docker compose ps
   ```

4. **Serve the Frontend:**
   The frontend is a static SPA. You can serve it using Python's built-in HTTP server:
   ```bash
   python3 -m http.server 8081 --directory frontend/
   ```

### Running an Investigation

1. Open the dashboard at `http://localhost:8081`.
2. Click **"⚡ Inject Red-Team Logs"** to simulate an attack (Insider Exfiltration).
3. Click **"▶ Investigate"** to unleash the AI agents.
4. Watch the attack graph build in real-time, inspect individual nodes for LLM reasoning, and review the final generated SOC reports and prevention strategies.

## 📁 Repository Structure

```text
sentinel/
├── agents/             # AI agent logic (Root, Investigation, Enrichment)
├── api/                # FastAPI backend routes and application entrypoint
├── frontend/           # Single Page Application (HTML/CSS/JS)
├── mcp_server/         # Model Context Protocol server and tools
├── models/             # Pydantic schemas for data validation
├── redteam_agent/      # Attack simulation log injector
├── services/           # Core services (LLM wrapper, graph utilities)
├── docker-compose.yml  # Multi-container orchestration
└── README.md           # This documentation
```

## 🛡️ Built With

- [FastAPI](https://fastapi.tiangolo.com/) - High-performance web framework.
- [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) - Open standard for connecting AI models to data sources.
- [Ollama](https://ollama.com/) - Local LLM runner.
- [Elasticsearch](https://www.elastic.co/elasticsearch) - Distributed search and analytics engine.

---
<div align="center">
  <i>Built for the future of autonomous security operations.</i>
</div>
