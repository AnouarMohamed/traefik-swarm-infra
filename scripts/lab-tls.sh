#!/usr/bin/env bash
# Build a one-run CA and issue a loopback certificate, entirely inside the lab.
set -euo pipefail
[[ ${RUNNER_ENVIRONMENT:-} == github-hosted && ${GITHUB_ACTIONS:-} == true ]]
cd "$RUNNER_TEMP"
umask 077
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -noenc -days 1 \
    -subj '/CN=Disposable Swarm lab CA' -addext basicConstraints=critical,CA:TRUE \
    -keyout lab-ca.key -out lab-ca.crt
openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:P-256 -noenc \
    -subj '/CN=edge.swarm.test' -keyout edge.key -out edge.csr
cat > lab.ext <<'EXT'
subjectAltName=IP:127.0.0.1,DNS:*.swarm.test
extendedKeyUsage=serverAuth
basicConstraints=critical,CA:FALSE
EXT
openssl x509 -req -in edge.csr -CA lab-ca.crt -CAkey lab-ca.key -CAcreateserial \
    -out edge.crt -days 1 -extfile lab.ext
docker secret create lab-edge-key edge.key >/dev/null
cat > tls.yml <<'YAML'
tls:
  stores:
    default:
      defaultCertificate:
        certFile: /edge.crt
        keyFile: /run/secrets/lab-edge-key
YAML
cat > tls-stack.yml <<'YAML'
version: "3.8"
services:
  RP:
    configs:
      - source: tls-file
        target: /tls.yml
      - source: tls-cert
        target: /edge.crt
    secrets:
      - source: lab-edge-key
        uid: "65532"
        mode: 0400
configs:
  tls-file:
    file: ./tls.yml
  tls-cert:
    file: ./edge.crt
secrets:
  lab-edge-key:
    external: true
YAML
sed -i '/--log.level=INFO/a\      - --providers.file.filename=/tls.yml' edge.yml

openssl verify -CAfile lab-ca.crt -verify_ip 127.0.0.1 edge.crt
openssl verify -CAfile lab-ca.crt -verify_hostname wordpress.swarm.test edge.crt
openssl x509 -in edge.crt -noout -issuer -dates -fingerprint -sha256
openssl x509 -in edge.crt -noout -pubkey | openssl pkey -pubin -outform der \
    | openssl dgst -sha256 -binary | openssl base64 -A > edge.spki
