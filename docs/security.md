# Security and Safety

## Local-first boundaries

The application uses synthetic demo data and SQLite by default. External services are optional and are only contacted after explicit environment configuration.

## Secrets

Never commit API keys, webhook URLs or Kubernetes bearer tokens. Configure them through environment variables and keep `.env` excluded from Git.

Integration status responses report configuration and reachability only. They do not expose configured URLs or bearer tokens.

## Investigation safety

- Investigation agents do not execute infrastructure operations.
- Recommendations require human approval.
- Deployment proximity is descriptive, not proof of causation.
- Historical matches are similarity clues, not confirmed root causes.
- Optional Ollama and external providers must not receive confidential data.

## Input and operational controls

- Pydantic validates API inputs and lifecycle transitions reject invalid jumps.
- Demo scenarios remain local and synthetic.
- Log and incident text is stored as application data, not executed.
- The application does not expose shell-command execution or arbitrary Kubernetes operations.
- Restrict backend CORS origins for production deployments.
