FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Create a non-root user
RUN groupadd -r sentinel && useradd -r -g sentinel sentinel

# Install system dependencies
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Copy pyproject.toml
COPY redteam_agent/pyproject.toml ./

# Install dependencies
RUN pip install --no-cache-dir fastapi uvicorn pydantic

# Copy the Redteam Agent code and shared libraries
COPY redteam_agent/ ./redteam_agent/
COPY models/ ./models/
COPY services/ ./services/

# Change ownership
RUN chown -R sentinel:sentinel /app

# Switch to non-root user
USER sentinel

# Expose port
EXPOSE 8200

# Run the application
CMD ["uvicorn", "redteam_agent.injector:app", "--host", "0.0.0.0", "--port", "8200"]
