FROM python:3.11.11-slim-bookworm AS runtime

ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends docker.io ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*
RUN groupadd --gid 10001 safepost && useradd --uid 10001 --gid 10001 --create-home safepost
WORKDIR /opt/safepost
COPY pyproject.toml requirements-app.lock ./
RUN pip install --no-cache-dir --require-hashes -r requirements-app.lock
COPY app ./app
COPY src ./src
COPY evals ./evals
RUN pip install --no-cache-dir --no-deps .
RUN mkdir -p /data /task-workspaces && chown -R safepost:safepost /data /task-workspaces /opt/safepost
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=5 CMD ["curl","-fsS","http://127.0.0.1:8080/health"]
CMD ["uvicorn","app.api.main:app","--host","0.0.0.0","--port","8080","--workers","1"]

