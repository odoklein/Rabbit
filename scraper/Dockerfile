# Scrapyd + Scrapy + Playwright, containerized for the Dokploy stack.
# The Playwright base image already ships Chromium and its OS dependencies at a
# version matching playwright==1.49.1.
FROM mcr.microsoft.com/playwright/python:v1.49.1-noble

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Scrapyd reads /etc/scrapyd/scrapyd.conf (container paths, bind 0.0.0.0).
RUN mkdir -p /etc/scrapyd /app/.scrapyd/eggs /app/.scrapyd/dbs /app/.scrapyd/logs \
    && cp scrapyd.docker.conf /etc/scrapyd/scrapyd.conf \
    && chmod +x docker-entrypoint.sh

EXPOSE 6800

CMD ["bash", "docker-entrypoint.sh"]
