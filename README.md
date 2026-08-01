# SENTINEL

Autonomous Security Agent built with ADK, MCP, Ollama and Elasticsearch.

## Quick Start

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

2. Start the services:
   ```bash
   docker compose up -d
   ```

3. Check health:
   - API: `curl http://localhost:8000/healthz`
   - MCP Server: `curl http://localhost:8100/healthz`
   - Redteam Agent: `curl http://localhost:8200/healthz`
