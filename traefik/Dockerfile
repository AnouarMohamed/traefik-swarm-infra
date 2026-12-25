FROM traefik:v3.8.3@sha256:1b619d8d1a5b81c0669c88bb131d09e8fbf578f5105e6d4bc516121ef7db0a09 AS upstream
# Copy only the static binary, CA bundle and volume directories.
RUN mkdir -p /out/etc/ssl/certs /out/letsencrypt /out/var/log/traefik \
    && cp "$(command -v traefik)" /out/traefik \
    && cp /etc/ssl/certs/ca-certificates.crt /out/etc/ssl/certs/ \
    && chown 65532:65532 /out/letsencrypt /out/var/log/traefik \
    && chmod 0700 /out/letsencrypt

FROM scratch
COPY LICENSE.traefik.md /licenses/traefik.md
COPY --from=upstream /out/ /
USER 65532:65532
HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=3 \
    CMD ["/traefik", "healthcheck", "--ping", "--ping.entrypoint=health", "--entrypoints.health.address=127.0.0.1:8082"]
ENTRYPOINT ["/traefik"]
