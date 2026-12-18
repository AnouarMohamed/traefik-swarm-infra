package main_test

import rego.v1
import data.main.deny

pinned := "example/app@sha256:0000000000000000000000000000000000000000000000000000000000000000"

check(service) := errors if {
    spec := object.union({"image": pinned}, service)
    errors := deny with input as {"services": {"app": spec}}
}

test_private_service if {
    count(check({})) == 0
}

test_floating_tag if {
    "app: use an immutable image digest" in check({"image": "example/app:latest"})
}

test_socket_if_read_only if {
    volume := {"source": "/var/run/docker.sock", "read_only": true}
    "app: unauthorized Docker socket mount" in check({"volumes": [volume]})
}

test_host_directory if {
    volume := {"type": "bind", "source": "/var/run/", "target": "/host"}
    "app: dangerous host directory bind" in check({"volumes": [volume]})
}

test_direct_publication if {
    "app: publishing port 8080 outside the edge is forbidden" in check({"ports": [{"target": 8080, "published": 443}]})
}

test_database_in_a_mirror if {
    service := {"image": replace(pinned, "example/app", "mirror.local/library/mysql"), "networks": {"traefik-net": null}}
    "app: database cannot join the edge network" in check(service)
}

test_plaintext_environment if {
    "app: use a secret file for DB_PASSWORD" in check({"environment": {"DB_PASSWORD": "sample"}})
}

test_missing_secret if {
    "app: DB_PASSWORD_FILE must reference a mounted Swarm secret" in check({"environment": {"DB_PASSWORD_FILE": "/run/secrets/db"}})
}

test_versioned_secret if {
    service := {"environment": {"DB_PASSWORD_FILE": "/run/secrets/db"}, "secrets": [{"source": "db-v2", "target": "db"}]}
    count(check(service)) == 0
}

test_wildcard_allowlist if {
    labels := {"traefik.http.middlewares.m.ipallowlist.sourcerange": "192.0.2.4/32, ::/0"}
    "app: refuse unrestricted administrator network" in check({"deploy": {"labels": labels}})
}

test_admin_route_without_auth if {
    labels := {"traefik.http.routers.jenkins.rule": "Host(`ci.example.invalid`)"}
    errors := check({"deploy": {"labels": labels}})
    "jenkins: missing authinfra middleware" in errors
    "app: traefik.http.routers.jenkins requires websecure and TLS" in errors
}

test_public_metrics_alias if {
    labels := {"traefik.http.routers.debug.service": "prometheus@internal"}
    "app: metrics must stay on the restricted telemetry entry point" in check({"deploy": {"labels": labels}})
}
