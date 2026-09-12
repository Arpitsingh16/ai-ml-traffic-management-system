# Backend image for the AI Traffic Management System.
#
# Two stages: dependencies are installed once into a virtualenv that the runtime
# stage copies wholesale, so no compiler ends up in the shipped image.
#
# Build:  docker build -t traffic-backend ./backend
# Local run: docker run -p 8000:8000 traffic-backend

# ---------------------------------------------------------------- builder ---
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install --no-install-recommends -y \
        build-essential \
    && rm -rf /var/lib/apt/lists/*

# A virtualenv keeps our dependencies separate from the system Python.
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /build
COPY requirements.txt .

# Install CPU-only PyTorch to keep the Render image smaller.
# If the CPU wheel index is unavailable, fall back to the default index.
ARG TORCH_INDEX_URL=https://download.pytorch.org/whl/cpu

RUN pip install --upgrade pip \
    && if [ -n "$TORCH_INDEX_URL" ]; then \
         pip install --index-url "$TORCH_INDEX_URL" torch torchvision \
         || echo "CPU wheel index unreachable; falling back to the default index"; \
       fi \
    && pip install -r requirements.txt

# ---------------------------------------------------------------- runtime ---
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    ENVIRONMENT=production

# OpenCV runtime libraries and curl for the container health check.
RUN apt-get update && apt-get install --no-install-recommends -y \
        libgl1 \
        libglib2.0-0 \
        curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

COPY --from=builder /opt/venv /opt/venv

# Run the application as an unprivileged user.
RUN groupadd --system traffic && \
    useradd --system --gid traffic --home /app traffic

WORKDIR /app

RUN mkdir -p \
        /app/models \
        /app/uploads \
        /app/output_images \
        /app/logs \
        /app/data \
    && chown -R traffic:traffic /app

COPY --chown=traffic:traffic ./app ./app

USER traffic

# Render supplies PORT at runtime.
# 10000 is the fallback when PORT is not supplied.
EXPOSE 10000

# Health check must use the same port as the application.
HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=3 \
    CMD sh -c 'curl -fsS http://localhost:${PORT:-10000}/health || exit 1'

# One Uvicorn worker by default.
# The signal controller holds per-process state.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]