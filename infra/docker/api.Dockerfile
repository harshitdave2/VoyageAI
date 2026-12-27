# =============================================================================
# FastAPI Backend — Development Dockerfile
# =============================================================================
# Used by Docker Compose for local development.
# Source code is bind-mounted as a volume so changes are reflected
# immediately without rebuilding the image (uvicorn --reload handles this).
#
# For production: add a multi-stage build with a `builder` stage that
# compiles dependencies, then a minimal `runtime` stage without build tools.
# =============================================================================

FROM python:3.12-slim

WORKDIR /app

# Install system libraries required by asyncpg (C extension).
# --no-install-recommends keeps the image small.
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies.
# Copy only requirements.txt first to maximise Docker layer caching —
# this layer is only rebuilt when requirements change, not when source changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code.
# In development, this layer is overridden by the bind mount in docker-compose.yml.
COPY . .

EXPOSE 8000

# --reload: Uvicorn restarts on file changes (development only).
# --host 0.0.0.0: Accept connections from outside the container.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
