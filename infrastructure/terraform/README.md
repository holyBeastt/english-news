# Optional Terraform Infrastructure

Terraform is intentionally minimal until the production VPS or container host provider is selected (see `docs/decisions/0002-open-decisions-log.md`).

Any provider module added here should enforce:
- Public ingress only on ports `80` (HTTP redirect), `443` (HTTPS via Caddy), and restricted SSH (`22`).
- No public exposure for PostgreSQL (`5432`), Redis (`6379`), or internal API/worker containers.
