# Frontend build
FROM node:20-slim AS frontend
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend .
RUN npm run build

# Python build
FROM python:3.12-slim AS builder
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Production
FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 && rm -rf /var/lib/apt/lists/*
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH
COPY . .
COPY --from=frontend /app/static/family /app/app/static/family
RUN mkdir -p /app/instance/uploads
ENV PYTHONUNBUFFERED=1
ENV FLASK_ENV=production
EXPOSE 8080
CMD gunicorn render_entry:app --bind 0.0.0.0:${PORT:-8080} --workers 1 --timeout 120
