FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Create a non-root user
RUN groupadd -r sentinel && useradd -r -g sentinel sentinel

# Install system dependencies
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Copy pyproject.toml
COPY mcp_server/pyproject.toml ./

# Install dependencies
RUN pip install --no-cache-dir fastapi uvicorn pydantic mcp "elasticsearch[async]<9.0.0" sse-starlette httpx starlette aiohttp

# Copy the MCP Server code and shared libraries
COPY mcp_server/ ./mcp_server/
COPY models/ ./models/
COPY services/ ./services/

# Change ownership
RUN chown -R sentinel:sentinel /app

# Switch to non-root user
USER sentinel

# Expose port
EXPOSE 8100

# Run the application
CMD ["uvicorn", "mcp_server.server:app", "--host", "0.0.0.0", "--port", "8100"]
