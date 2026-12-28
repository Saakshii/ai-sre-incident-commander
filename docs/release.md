# Release Preparation

## Fresh install

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
cd frontend
npm install
npm run build
```

## Backend smoke check

```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Verify `http://localhost:8000/api/health` and `http://localhost:8000/docs`.

## Docker check

```powershell
docker compose config
docker compose up --build
```

Stop the stack with `docker compose down`.

## Release review

Before release:

- Run all backend tests.
- Run the frontend production build.
- Verify demo data is labeled synthetic.
- Verify optional integration settings remain unconfigured by default.
- Review `.env` and repository status for secrets.
- Do not commit or push without explicit review.
