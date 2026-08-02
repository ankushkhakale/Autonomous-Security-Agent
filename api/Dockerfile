FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Create a non-root user
RUN groupadd -r sentinel && useradd -r -g sentinel sentinel

# Install system dependencies
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Copy pyproject.toml
COPY api/pyproject.toml ./

# Install dependencies
RUN pip install --no-cache-dir fastapi uvicorn pydantic httpx google-antigravity google-genai mcp elasticsearch PyYAML

# Copy the API code and shared libraries
COPY api/ ./api/
COPY models/ ./models/
COPY services/ ./services/
COPY agents/ ./agents/

# Change ownership
RUN chown -R sentinel:sentinel /app

# Switch to non-root user
USER sentinel

# Expose port
EXPOSE 8000

# Run the application
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
