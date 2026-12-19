package main

import rego.v1

# Input is normalized by docker stack config (long syntax, interpolated values).
deny contains "expected a rendered Docker Swarm stack" if {
    not is_object(input.services)
}

deny contains sprintf("%s: use an immutable image digest", [name]) if {
    some name, service in input.services
    not regex.match(`^[^@]+@sha256:[0-9a-f]{64}$`, object.get(service, "image", ""))
}

edge_port(name, service, port) if {
    name == "RP"
    service.read_only
    "ALL" in service.cap_drop
    service.deploy.labels["traefik.http.routers.traefik.service"] == "api@internal"
    port.target == {80: 8080, 443: 8443}[port.published]
    port.protocol == "tcp"
}

deny contains sprintf("%s: publishing port %v outside the edge is forbidden", [name, port.target]) if {
    some name, service in input.services
    some port in service.ports
    not edge_port(name, service, port)
}

socket_allowed(name, service, mount) if {
    name == "docker-api"
    startswith(service.image, "haproxy:")
    mount.target == "/var/run/docker.sock"
    "ALL" in service.cap_drop
    mount.read_only
    service.read_only
    object.keys(service.networks) == {"discovery"}
    input.networks.discovery.internal
    input.networks.discovery.driver_opts.encrypted == "true"
    "node.role == manager" in service.deploy.placement.constraints
}

socket_allowed(name, service, mount) if {
    name == "agent"
    startswith(service.image, "portainer/agent:")
    mount.target == "/var/run/docker.sock"
    object.keys(service.networks) == {"agent_network"}
    input.networks.agent_network.internal
    input.networks.agent_network.driver_opts.encrypted == "true"
    "node.platform.os == linux" in service.deploy.placement.constraints
    "node.labels.portainer_agent == true" in service.deploy.placement.constraints
}

deny contains sprintf("%s: unauthorized Docker socket mount", [name]) if {
    some name, service in input.services
    some mount in service.volumes
    endswith(mount.source, "/docker.sock")
    not socket_allowed(name, service, mount)
}

deny contains sprintf("%s: use a secret file for %s", [name, key]) if {
    some name, service in input.services
    some key, _ in service.environment
    regex.match(`(?i)(PASSWORD|PASS|PWD|SECRET|SECRET_KEY|TOKEN|API_KEY|PRIVATE_KEY)$`, key)
}

deny contains sprintf("%s: database cannot join the edge network", [name]) if {
    some name, service in input.services
    regex.match(`(^|/)(mysql|mongo|mariadb)[:@]`, service.image)
    some network in object.keys(service.networks)
    edge_network(network)
}

valid_router(labels, prefix) if {
    labels[concat("", [prefix, ".entrypoints"])] == "websecure"
    labels[concat("", [prefix, ".tls"])] == "true"
    labels[concat("", [prefix, ".tls.certresolver"])] == "leresolver"
}

valid_router(labels, prefix) if {
    prefix == "traefik.http.routers.http-catchall"
    labels["traefik.http.routers.http-catchall.entrypoints"] == "web"
    labels["traefik.http.routers.http-catchall.middlewares"] == "redirect-to-https"
    labels["traefik.http.routers.http-catchall.service"] == "noop@internal"
    labels["traefik.http.middlewares.redirect-to-https.redirectscheme.scheme"] == "https"
}

valid_router(labels, prefix) if {
    prefix == "traefik.http.routers.metrics"
    labels["traefik.http.routers.metrics.service"] == "prometheus@internal"
    metrics_only(labels, "traefik.http.routers.metrics.service")
}

deny contains sprintf("%s: %s requires websecure and TLS", [name, prefix]) if {
    some name, service in input.services
    labels := service.deploy.labels
    some k, _ in labels
    startswith(k, "traefik.http.routers.")
    endswith(k, ".rule")
    prefix := trim_suffix(k, ".rule")
    not valid_router(labels, prefix)
}

required := {"invoice-plus-wp": "authinfra", "school-plus-wp": "authinfra",
             "traefik": "authinfra", "jenkins": "authinfra", "phpmyadmin": "authinfra",
             "phpmyadmin-dev": "authinfra", "portainer": "portainer-admin", "mongo-express": "mongo-admin"}

deny contains sprintf("%s: missing %s middleware", [router, control]) if {
    some _, service in input.services
    labels := service.deploy.labels
    some router, control in required
    prefix := sprintf("traefik.http.routers.%s", [router])
    labels[concat("", [prefix, ".rule"])]
    chain := split(object.get(labels, concat("", [prefix, ".middlewares"]), ""), ",")
    not control in chain
}

deny contains sprintf("%s: refuse unrestricted administrator network", [name]) if {
    some name, service in input.services
    some label, ranges in service.deploy.labels
    endswith(lower(label), ".ipallowlist.sourcerange")
    some cidr in split(ranges, ",")
    endswith(trim_space(cidr), "/0")
}

secret_mounted(service, file) if {
    some secret in service.secrets
    target := object.get(secret, "target", secret.source)
    file == concat("", ["/run/secrets/", target])
}

deny contains sprintf("%s: %s must reference a mounted Swarm secret", [name, key]) if {
    some name, service in input.services
    some key, value in service.environment
    endswith(key, "_FILE")
    startswith(value, "/run/secrets/")
    not secret_mounted(service, value)
}

deny contains sprintf("%s: dangerous host directory bind", [name]) if {
    some name, service in input.services
    some mount in service.volumes
    mount.type == "bind"
    trim_right(mount.source, "/") in {"", "/run", "/var/run", "/var/lib/docker", "/etc", "/proc", "/sys"}
}

deny contains sprintf("%s: metrics must stay on the restricted telemetry entry point", [name]) if {
    some name, service in input.services
    labels := service.deploy.labels
    some key, value in labels
    endswith(key, ".service")
    value == "prometheus@internal"
    not metrics_only(labels, key)
}

metrics_only(labels, key) if {
    key == "traefik.http.routers.metrics.service"
    labels["traefik.http.routers.metrics.entrypoints"] == "metrics"
    labels["traefik.http.routers.metrics.middlewares"] == "scrapers"
    labels["traefik.http.middlewares.scrapers.ipallowlist.sourcerange"] == "172.30.254.0/24"
}

# Apply controls to exposed services independently of the router's chosen name.
deny contains sprintf("%s: exposed router %s requires rate limiting", [name, prefix]) if {
    some name, service in input.services
    labels := service.deploy.labels
    some key, _ in labels
    startswith(key, "traefik.http.routers.")
    endswith(key, ".rule")
    prefix := trim_suffix(key, ".rule")
    labels[concat("", [prefix, ".entrypoints"])] == "websecure"
    chain := split(object.get(labels, concat("", [prefix, ".middlewares"]), ""), ",")
    not "infra-ratelimit" in chain
}

deny contains sprintf("%s: administrative route requires authinfra", [name]) if {
    some name, service in input.services
    regex.match(`(^|/)(jenkins|phpmyadmin)(/|:|@)`, service.image)
    labels := service.deploy.labels
    some key, _ in labels
    startswith(key, "traefik.http.routers.")
    endswith(key, ".rule")
    prefix := trim_suffix(key, ".rule")
    chain := split(object.get(labels, concat("", [prefix, ".middlewares"]), ""), ",")
    not "authinfra" in chain
}

deny contains sprintf("%s: set positive CPU and memory limits", [name]) if {
    some name, service in input.services
    not bounded(service)
}

bounded(service) if {
    to_number(service.deploy.resources.limits.cpus) > 0
    value := service.deploy.resources.limits.memory
    regex.match(`^[1-9][0-9]*([kKmMgG][bB]?)?$`, sprintf("%v", [value]))
}

deny contains "RP: publish edge ports in host mode" if {
    some port in input.services.RP.ports
    object.get(port, "mode", "ingress") != "host"
}

edge_network(name) if { name == "traefik-net" }
edge_network(name) if { startswith(name, "edge-") }
