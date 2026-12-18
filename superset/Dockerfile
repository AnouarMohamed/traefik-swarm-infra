FROM apache/superset:6.1.0@sha256:16b50bbef6648912a79e3293d418fefa743ce555d36c5af6b85d859119ed7f88

COPY --chown=superset:superset config.py /app/superset_config.py
COPY --chown=superset:superset --chmod=0555 start.sh /app/start-infra.sh
ENV SUPERSET_CONFIG_PATH=/app/superset_config.py
USER superset
HEALTHCHECK --interval=15s --timeout=5s --start-period=180s --retries=4 \
  CMD ["python", "-c", "from urllib.request import urlopen; assert urlopen('http://127.0.0.1:8088/health', timeout=3).status == 200"]
CMD ["/app/start-infra.sh"]
