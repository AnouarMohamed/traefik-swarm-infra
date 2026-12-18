FROM ghcr.io/astral-sh/uv:0.13.12@sha256:9a080616fc96583cc7014041433121eec66b0e00d255a25b4d9ba81397716fbb AS uv
FROM python:3.11-slim-trixie@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34 AS base
FROM base AS packages
COPY --from=uv /uv /usr/local/bin/uv
COPY requirements.txt /tmp/requirements.txt
RUN uv venv /opt/venv --python /usr/local/bin/python \
    && uv pip sync --python /opt/venv/bin/python --require-hashes /tmp/requirements.txt

FROM base
# Refresh affected Debian runtime libraries without copying compilers into the final image.
RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade \
        libc-bin libc6 libssl3t64 libzstd1 login.defs openssl openssl-provider-legacy passwd \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall -y setuptools wheel \
    && groupadd --gid 1000 superset \
    && useradd --uid 1000 --gid superset --no-create-home --home-dir /app/superset_home superset \
    && install -d -m 0700 -o superset -g superset /app/superset_home
COPY --from=packages /opt/venv /opt/venv
WORKDIR /app
ENV PATH="/opt/venv/bin:$PATH" SUPERSET_HOME=/app/superset_home FLASK_APP=superset \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY config.py /app/superset_config.py
COPY --chmod=0555 start.sh /app/start-infra.sh
ENV SUPERSET_CONFIG_PATH=/app/superset_config.py
USER superset
HEALTHCHECK --interval=15s --timeout=5s --start-period=180s --retries=4 \
  CMD ["python", "-c", "from urllib.request import urlopen; assert urlopen('http://127.0.0.1:8088/health', timeout=3).status == 200"]
CMD ["/app/start-infra.sh"]
