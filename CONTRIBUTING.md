# Contributing

## Development principles

- Keep core functionality local and deterministic.
- Keep API business logic in services.
- Add Pydantic validation at trust boundaries.
- Add focused tests for changed behavior.
- Never place secrets in source control.
- Treat infrastructure actions as human-approved recommendations.

## Local validation

```powershell
cd backend
python -m pytest

cd ..\frontend
npm run build
```
