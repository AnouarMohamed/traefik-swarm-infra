package main_test

import rego.v1
import data.main.deny

pinned := "example/app@sha256:0000000000000000000000000000000000000000000000000000000000000000"

check(service) := errors if {
    base := {"image": pinned, "deploy": {"resources": {"limits": {"cpus": "1", "memory": "512M"}}}}
    spec := object.union(base, service)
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
    "app: refuse unrestricted administrator network" in check({"deploy": {"labels": labels, "resources": {"limits": {"cpus": "1", "memory": "512M"}}}})
}

test_admin_route_without_auth if {
    labels := {"traefik.http.routers.jenkins.rule": "Host(`ci.example.invalid`)"}
    errors := check({"deploy": {"labels": labels, "resources": {"limits": {"cpus": "1", "memory": "512M"}}}})
    "jenkins: missing authinfra middleware" in errors
    "app: traefik.http.routers.jenkins requires websecure and TLS" in errors
}

test_public_metrics_alias if {
    labels := {"traefik.http.routers.debug.service": "prometheus@internal"}
    "app: metrics must stay on the restricted telemetry entry point" in check({"deploy": {"labels": labels, "resources": {"limits": {"cpus": "1", "memory": "512M"}}}})
}

test_alternate_secret_names if {
    every key in ["DB_PASS", "MYSQL_PWD", "API_KEY"] {
        sprintf("app: use a secret file for %s", [key]) in check({"environment": {key: "fixture"}})
    }
}

test_missing_resources if {
    errors := deny with input as {"services": {"app": {"image": pinned}}}
    "app: set positive CPU and memory limits" in errors
}

test_renamed_jenkins_route if {
    labels := {"traefik.http.routers.jenkins-ci.rule": "Host(`ci.example.invalid`)",
               "traefik.http.routers.jenkins-ci.entrypoints": "websecure",
               "traefik.http.routers.jenkins-ci.tls": "true",
               "traefik.http.routers.jenkins-ci.tls.certresolver": "leresolver",
               "traefik.http.routers.jenkins-ci.middlewares": "infra-ratelimit"}
    service := {"image": replace(pinned, "example/app", "jenkins/jenkins"), "deploy": {"labels": labels}}
    "app: administrative route requires authinfra" in check(service)
}

test_edge_ingress_rejected if {
    errors := deny with input as {"services": {"RP": {"image": pinned, "ports": [{"mode": "ingress"}]}}}
    "RP: publish edge ports in host mode" in errors
}
