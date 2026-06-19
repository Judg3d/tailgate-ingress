# Security notes

- Do not commit `.env`, ACME `certs/`, Tailscale state, or provider credentials.
- Use least-privilege DNS API tokens that can edit only the zone needed for ACME DNS-01.
- Treat `/var/run/docker.sock` as root-equivalent. Traefik needs read access for Docker provider labels; mount it read-only.
- Do not publish HAProxy stats directly to the Internet without authentication.
- Review every dynamic route before deployment. This template intentionally uses placeholder hostnames and addresses.
- If using `insecureSkipVerify`, understand that Traefik will not validate backend TLS certificates for that service.
- Prefer SSO/forwardAuth or network ACLs for administrative interfaces.
