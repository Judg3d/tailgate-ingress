# HAProxy configuration

This directory contains the HAProxy configuration example for Tailgate Ingress.

In this stack, HAProxy is the internal load balancer behind Traefik:

- Traefik handles the public edge: HTTP/HTTPS entrypoints, TLS, ACME certificates, HTTP/3, Docker labels, and dynamic routing.
- HAProxy receives selected traffic from Traefik over local ports because it shares Traefik's network namespace.
- HAProxy health-checks backend services reachable over Tailscale, another mesh VPN, a VPN, or private routing.
- HAProxy sends traffic to the primary backend while it is healthy and falls back to backup backends when health checks fail.
- HAProxy can also expose a stats endpoint for monitoring backend state.

The included `haproxy.cfg` is only an example. Replace all placeholder backend names, addresses, ports, health checks, and frontend bindings with values for your own environment before deployment.

Documentation for writing HAProxy configurations:

https://www.haproxy.com/blog/the-four-essential-sections-of-an-haproxy-configuration
