
# Use official Python image
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Set env vars
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install system dependencies (if needed, e.g. for potential gcc builds)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for caching
COPY requirements.txt .

# Install CPU-Version of PyTorch first (massively reduces image size from ~5GB to ~500MB)
RUN pip install --no-cache-dir torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

# Install other requirements (ignoring dependencies for torch related stuff if they conflict, but usually pip handles it by seeing torch is already installed)
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port (Cloud Run sets $PORT env var, normally 8080)
EXPOSE 8080

# Run command
# Use shell form/sh to variable expansion if needed, or just standard exec
# Cloud Run expects the app to listen on $PORT
CMD exec uvicorn ai_orchestrator_core.api.main:app --host 0.0.0.0 --port ${PORT:-8080}
