FROM node:20-slim AS web-builder

ENV NEXT_TELEMETRY_DISABLED=1

WORKDIR /build/web

COPY web/package.json web/package-lock.json /build/web/
RUN npm ci

COPY web /build/web
RUN npm run build


FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /build

# Install API server dependencies first (smaller and caches well).
COPY server/requirements.txt /build/server-requirements.txt
RUN pip install --no-cache-dir -r /build/server-requirements.txt

# Install TradingAgents from vendored source.
COPY vendor/TradingAgents /build/TradingAgents
RUN pip install --no-cache-dir /build/TradingAgents

# Copy server code.
COPY server /build/server


FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN useradd --create-home appuser
USER appuser
WORKDIR /home/appuser/app

COPY --from=builder --chown=appuser:appuser /build/server /home/appuser/app/server
COPY --from=web-builder --chown=appuser:appuser /build/web/out /home/appuser/app/web/out

EXPOSE 18080

CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "18080"]
