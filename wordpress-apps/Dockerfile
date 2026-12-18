FROM wordpress:7.2.0-php8.4-apache@sha256:00612fa4596cd40e43a7f193c72286bb78019f175f37c00d7ed41be40c0454f3

COPY custom.ini $PHP_INI_DIR/conf.d/
# Remove compiler headers and their dependent development tools from the PHP runtime.
RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade login.defs passwd \
    && apt-get purge -y --auto-remove linux-libc-dev \
    && rm -rf /var/lib/apt/lists/* \
    && sed -i -e 's/^Listen 80$/Listen 8080/' /etc/apache2/ports.conf \
    && sed -i -e 's/:80>/:8080>/' /etc/apache2/sites-available/000-default.conf
USER www-data
HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=4 \
  CMD ["php", "-r", "exit(@fsockopen('127.0.0.1',8080) ? 0 : 1);"]
