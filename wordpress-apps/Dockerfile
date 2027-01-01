FROM wordpress:7.2.0-php8.4-apache@sha256:0e2cddfaa14243973d6954a01d82f73e6c493cb350b4458a1a9230694118b311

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
