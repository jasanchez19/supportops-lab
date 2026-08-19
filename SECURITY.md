# Security policy

Report suspected vulnerabilities privately through GitHub Security Advisories. Do not open a public
issue containing credentials, exploit details, personal data, customer records, or infrastructure
information.

This repository runs offline and needs no API key. Never add real support tickets, chat transcripts,
employee or customer records, private asset names, internal addresses, authentication data, recovery
codes, production logs, or confidential employer procedures.

Diagnostic playbooks are demonstrations. They do not authorize a technician to change production
systems, reset an identity, delete files, or bypass an organization's approval process.

Before publishing a change, run:

```bash
uv run python scripts/audit_public.py
gitleaks detect --source . --no-banner --redact
```
